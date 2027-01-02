import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from anthropic import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Anthropic,
    RateLimitError,
)

from db.connection import get_connection

PROMPT_NAME = "weekly-chat-insights"
PROMPT_VERSION = 2
PROMPT_USER_MARKER = "--- BEGIN USER MESSAGE TEMPLATE ---"
PROMPT_TEMPLATE = (
    Path(__file__).resolve().parent
    .joinpath("prompts", "weekly-chat-insights-v2.txt")
    .read_text(encoding="utf-8")
)

ALLOWED_CATEGORIES = {
    "mood",
    "stressors",
    "coping",
    "relationships",
    "sleep",
    "functioning",
    "support",
    "other",
}
OPENROUTER_DEFAULT_MODEL = "google/gemma-4-26b-a4b-it:free"
CLAUDE_DEFAULT_MODEL = "claude-haiku-5-5"
CLAUDE_JSON_ATTEMPTS = 3


def split_prompt(prompt, messages):
    """Render trusted system instructions separately from untrusted chat data."""
    try:
        system_prompt, user_template = prompt.split(PROMPT_USER_MARKER, 1)
    except ValueError as exc:
        raise ValueError("Prompt is missing its user-message separator") from exc

    message_json = json.dumps(messages, ensure_ascii=False, separators=(",", ":"))
    user_prompt = user_template.replace("{messages}", message_json).strip()
    return system_prompt.strip(), user_prompt


class FakeLLM:
    """Small deterministic provider used by default for tests and local runs."""

    model = "fake"

    def generate(self, messages, prompt):
        del prompt
        source = next((message for message in messages if message["text"]), None)
        if source is None:
            return '{"insights":[]}'
        return json.dumps(
            {
                "insights": [
                    {
                        "category": "other",
                        "summary": "Fake insight for testing the analysis pipeline.",
                        "evidence": [
                            {
                                "message_id": source["message_id"],
                                "quote": source["text"],
                            }
                        ],
                    }
                ]
            }
        )


class RetryableLLMError(RuntimeError):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class OpenRouterLLM:
    """OpenRouter chat-completions adapter; provider choice stays isolated here."""

    def __init__(self, api_key, model=OPENROUTER_DEFAULT_MODEL, endpoint=None):
        self.api_key = api_key
        self.model = model
        self.endpoint = endpoint or "https://openrouter.ai/api/v1/chat/completions"

    def generate(self, messages, prompt):
        system_prompt, user_prompt = split_prompt(prompt, messages)
        body = json.dumps(
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0,
            }
        ).encode("utf-8")
        request = Request(
            self.endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://mindtrace.local",
                "X-Title": "MindTrace",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            response_body = exc.read().decode("utf-8", errors="replace")
            if self.api_key:
                response_body = response_body.replace(self.api_key, "[REDACTED]")
            response_body = re.sub(
                r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s\"',;}]+",
                r"\1[REDACTED]",
                response_body,
            )
            truncated = len(response_body) > 4000
            response_body = response_body[:4000]
            if truncated:
                response_body += " [truncated]"
            retry_after_header = (exc.headers or {}).get("Retry-After")
            retry_after = str(retry_after_header or "not provided")
            retry_after = retry_after.replace("\r", " ").replace("\n", " ")[:200]
            detail = (
                f"OpenRouter request failed with HTTP {exc.code}; "
                f"Retry-After: {retry_after}; "
                f"response body: {response_body or '<empty>'}"
            )
            if exc.code == 429 or 500 <= exc.code < 600:
                raise RetryableLLMError(detail, retry_after=retry_after_header) from None
            raise RuntimeError(detail) from None
        except URLError:
            raise RetryableLLMError("Could not reach OpenRouter") from None
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("OpenRouter returned an invalid JSON response") from exc

        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("OpenRouter response did not contain message content") from exc
        if not isinstance(content, str):
            raise RuntimeError("OpenRouter returned non-text message content")
        fenced_json = re.fullmatch(
            r"\s*```(?:json)?[ \t]*\r?\n(.*?)\r?\n?```\s*",
            content,
            flags=re.IGNORECASE | re.DOTALL,
        )
        return fenced_json.group(1).strip() if fenced_json else content


class ClaudeLLM:
    """Anthropic Messages API adapter with the same interface as FakeLLM."""

    def __init__(self, api_key, model=CLAUDE_DEFAULT_MODEL, client=None):
        self.model = model
        self.client = client or Anthropic(
            api_key=api_key,
            timeout=60.0,
            # The worker owns the bounded transient-error retry policy.
            max_retries=0,
        )

    def generate(self, messages, prompt):
        system_prompt, user_prompt = split_prompt(prompt, messages)
        for attempt in range(CLAUDE_JSON_ATTEMPTS):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_prompt}],
                )
            except APITimeoutError:
                raise RetryableLLMError("Claude request timed out") from None
            except APIConnectionError:
                raise RetryableLLMError("Could not connect to Claude") from None
            except RateLimitError:
                raise RetryableLLMError("Claude rate limit reached") from None
            except APIStatusError as exc:
                if exc.status_code in {408, 409, 429} or exc.status_code >= 500:
                    raise RetryableLLMError(
                        f"Claude temporarily failed with HTTP {exc.status_code}"
                    ) from None
                raise RuntimeError(
                    f"Claude request failed with HTTP {exc.status_code}"
                ) from None

            content = "".join(
                block.text
                for block in response.content
                if getattr(block, "type", None) == "text"
            )
            try:
                json.loads(content)
            except json.JSONDecodeError:
                if attempt + 1 == CLAUDE_JSON_ATTEMPTS:
                    raise ValueError(
                        f"Claude returned invalid JSON after {CLAUDE_JSON_ATTEMPTS} attempts"
                    ) from None
                user_prompt = (
                    f"{user_prompt}\n\nYour previous response was not valid JSON. "
                    "Return only the required JSON object."
                )
                continue
            return content

        raise AssertionError("Claude JSON retry loop exited unexpectedly")


def get_llm():
    provider = os.getenv("MINDTRACE_LLM_PROVIDER", "fake").strip().lower() or "fake"
    if provider == "fake":
        return FakeLLM()
    if provider == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is required for the OpenRouter provider")
        return OpenRouterLLM(
            api_key=api_key,
            model=os.getenv("MINDTRACE_LLM_MODEL") or OPENROUTER_DEFAULT_MODEL,
            endpoint=os.getenv("OPENROUTER_API_URL")
            or "https://openrouter.ai/api/v1/chat/completions",
        )
    if provider == "claude":
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for the Claude provider")
        return ClaudeLLM(
            api_key=api_key,
            model=os.getenv("CLAUDE_MODEL", CLAUDE_DEFAULT_MODEL),
        )
    raise ValueError(f"Unsupported MINDTRACE_LLM_PROVIDER: {provider}")


def input_hash(messages):
    canonical = json.dumps(
        messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_insights(response, messages):
    """Validate output and resolve each quote to an exact source-message span."""
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except json.JSONDecodeError as exc:
            raise ValueError("LLM response must be valid JSON") from exc
    if not isinstance(response, dict) or set(response) != {"insights"}:
        raise ValueError("LLM response must contain an insights array")
    if not isinstance(response["insights"], list):
        raise ValueError("LLM response must contain an insights array")

    source_messages = {message["message_id"]: message["text"] for message in messages}
    validated = []
    for item in response["insights"]:
        if not isinstance(item, dict):
            raise ValueError("Each insight must be an object")
        if set(item) != {"category", "summary", "evidence"}:
            raise ValueError("Insight contains unsupported fields, including diagnosis or severity data")
        category = item.get("category")
        summary = item.get("summary")
        evidence = item.get("evidence")
        if not isinstance(category, str) or category not in ALLOWED_CATEGORIES:
            raise ValueError(f"Unsupported insight category: {category!r}")
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Insight summary must be a non-empty string")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("Every insight must include at least one evidence quote")

        validated_evidence = []
        for citation in evidence:
            if not isinstance(citation, dict):
                raise ValueError("Each evidence citation must be an object")
            if set(citation) != {"message_id", "quote"}:
                raise ValueError("Evidence citation contains unsupported fields")
            message_id = citation.get("message_id")
            quote = citation.get("quote")
            if (
                not isinstance(message_id, int)
                or isinstance(message_id, bool)
                or message_id not in source_messages
            ):
                raise ValueError(f"Evidence references an unknown message: {message_id!r}")
            if not isinstance(quote, str) or not quote:
                raise ValueError("Evidence quote must be a non-empty string")
            start = source_messages[message_id].find(quote)
            if start < 0:
                raise ValueError(
                    f"Evidence quote does not exactly match message {message_id}"
                )
            validated_evidence.append(
                {
                    "message_id": message_id,
                    "quote": quote,
                    "char_start": start,
                    "char_end": start + len(quote),
                }
            )
        validated.append(
            {
                "category": category,
                "summary": summary.strip(),
                "evidence": validated_evidence,
            }
        )
    return validated


def _get_prompt_version(conn):
    row = conn.execute(
        "SELECT id, template FROM prompt_versions WHERE name = %s AND version = %s",
        (PROMPT_NAME, PROMPT_VERSION),
    ).fetchone()
    if row:
        if row[1] != PROMPT_TEMPLATE:
            raise RuntimeError(
                "Stored prompt version differs from the worker; increment PROMPT_VERSION"
            )
        return row[0]
    return conn.execute(
        """
        INSERT INTO prompt_versions (name, version, template)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (PROMPT_NAME, PROMPT_VERSION, PROMPT_TEMPLATE),
    ).fetchone()[0]


def _fetch_weekly_bundles(conn, upload_id=None):
    query = """
        SELECT c.id,
               date_trunc('week', m.sent_at AT TIME ZONE 'UTC')::date,
               u.patient_id,
               m.id,
               m.role,
               m.text,
               m.sent_at
        FROM messages m
        JOIN conversations c ON c.id = m.conversation_id
        JOIN uploads u ON u.id = c.upload_id
        WHERE m.sent_at IS NOT NULL
    """
    params = ()
    if upload_id is not None:
        query += " AND c.upload_id = %s"
        params = (upload_id,)
    query += (
        " ORDER BY c.id, date_trunc('week', m.sent_at AT TIME ZONE 'UTC'), "
        "m.sent_at, m.id"
    )
    rows = conn.execute(query, params).fetchall()
    bundles = {}
    for conversation_id, week_start, patient_id, message_id, role, text, sent_at in rows:
        key = (conversation_id, week_start)
        bundle = bundles.setdefault(
            key,
            {
                "patient_id": patient_id,
                "messages": [],
            },
        )
        bundle["messages"].append(
            {
                "message_id": message_id,
                "role": role,
                "text": text,
                "sent_at": sent_at.isoformat() if isinstance(sent_at, datetime) else str(sent_at),
            }
        )
    return bundles


def analyze_pending(
    upload_id=None,
    job_id=None,
    before_llm_request=None,
    on_bundle_complete=None,
):
    processed_count = 0
    skipped_count = 0
    with get_connection() as conn:
        llm = get_llm()
        prompt_version_id = _get_prompt_version(conn)
        conn.commit()
        bundles = _fetch_weekly_bundles(conn, upload_id=upload_id)
        conn.commit()
        completed_count = 0
        total_bundles = len(bundles)

        for (conversation_id, week_start), bundle in bundles.items():
            messages = bundle["messages"]
            digest = input_hash(messages)
            cached = conn.execute(
                """
                SELECT input_hash
                FROM analysis_bundles
                WHERE conversation_id = %s
                  AND period_start = %s
                  AND input_hash = %s
                  AND prompt_version_id = %s
                  AND model = %s
                """,
                (conversation_id, week_start, digest, prompt_version_id, llm.model),
            ).fetchone()
            conn.commit()
            if cached:
                skipped_count += 1
                completed_count += 1
                if on_bundle_complete is not None:
                    on_bundle_complete(completed_count, total_bundles)
                continue

            if before_llm_request is not None:
                before_llm_request(llm.model)
            raw_response = llm.generate(messages, PROMPT_TEMPLATE)
            insights = validate_insights(raw_response, messages)
            with conn.transaction():
                conn.execute(
                    """
                    INSERT INTO analysis_bundles (
                        conversation_id, period_start, input_hash, messages,
                        prompt_version_id, model
                    )
                    VALUES (%s, %s, %s, %s::jsonb, %s, %s)
                    ON CONFLICT (conversation_id, period_start) DO UPDATE
                        SET input_hash = EXCLUDED.input_hash,
                            messages = EXCLUDED.messages,
                            prompt_version_id = EXCLUDED.prompt_version_id,
                            model = EXCLUDED.model,
                            created_at = now()
                    """,
                    (
                        conversation_id,
                        week_start,
                        digest,
                        json.dumps(messages, ensure_ascii=False),
                        prompt_version_id,
                        llm.model,
                    ),
                )
                conn.execute(
                    """
                    DELETE FROM insights
                    WHERE conversation_id = %s
                      AND period_type = 'week'
                      AND period_start = %s
                    """,
                    (conversation_id, week_start),
                )
                for insight in insights:
                    insight_id = conn.execute(
                        """
                        INSERT INTO insights (
                            patient_id, conversation_id, prompt_version_id, job_id,
                            model, category, period_type, period_start, summary
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, 'week', %s, %s)
                        RETURNING id
                        """,
                        (
                            bundle["patient_id"],
                            conversation_id,
                            prompt_version_id,
                            job_id,
                            llm.model,
                            insight["category"],
                            week_start,
                            insight["summary"],
                        ),
                    ).fetchone()[0]
                    for citation in insight["evidence"]:
                        conn.execute(
                            """
                            INSERT INTO evidence (
                                insight_id, message_id, char_start, char_end, quote
                            )
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                insight_id,
                                citation["message_id"],
                                citation["char_start"],
                                citation["char_end"],
                                citation["quote"],
                            ),
                        )
            processed_count += 1
            completed_count += 1
            if on_bundle_complete is not None:
                on_bundle_complete(completed_count, total_bundles)

    print(
        f"Analysis complete. Processed {processed_count} weekly bundles; "
        f"skipped {skipped_count} unchanged."
    )
    return processed_count, skipped_count


def main():
    analyze_pending()


if __name__ == "__main__":
    main()
