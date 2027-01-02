import hashlib
import json
import os
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from db.connection import get_connection

PROMPT_NAME = "weekly-chat-insights"
PROMPT_VERSION = 1
PROMPT_TEMPLATE = """Review this week's chat messages and return JSON only, with this shape:
{"insights":[{"category":"mood|stressors|coping|relationships|sleep|functioning|support|other","summary":"A concise, neutral observation, not a diagnosis.","evidence":[{"message_id":123,"quote":"An exact quote copied from that message."}]}]}

Use only the listed categories. Do not diagnose, infer facts not present, or alter quotes.
Every insight must have at least one evidence quote copied verbatim from its cited message.
Messages (JSON):
{messages}
"""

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
DEFAULT_MODEL = "google/gemma-4-26b-a4b-it:free"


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
    pass


class OpenRouterLLM:
    """OpenRouter chat-completions adapter; provider choice stays isolated here."""

    def __init__(self, api_key, model=DEFAULT_MODEL, endpoint=None):
        self.api_key = api_key
        self.model = model
        self.endpoint = endpoint or "https://openrouter.ai/api/v1/chat/completions"

    def generate(self, messages, prompt):
        prompt_text = prompt.replace(
            "{messages}",
            json.dumps(messages, ensure_ascii=False, separators=(",", ":")),
        )
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt_text}],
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
            if exc.code == 429 or 500 <= exc.code < 600:
                raise RetryableLLMError(
                    f"OpenRouter temporarily failed with HTTP {exc.code}"
                ) from exc
            raise RuntimeError(f"OpenRouter request failed with HTTP {exc.code}") from exc
        except URLError as exc:
            raise RetryableLLMError(f"Could not reach OpenRouter: {exc.reason}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("OpenRouter returned an invalid JSON response") from exc

        try:
            content = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("OpenRouter response did not contain message content") from exc
        if not isinstance(content, str):
            raise RuntimeError("OpenRouter returned non-text message content")
        return content


def get_llm():
    provider = os.getenv("MINDTRACE_LLM_PROVIDER", "fake").strip().lower()
    if provider == "fake":
        return FakeLLM()
    if provider == "openrouter":
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is required for the OpenRouter provider")
        return OpenRouterLLM(
            api_key=api_key,
            model=os.getenv("MINDTRACE_LLM_MODEL", DEFAULT_MODEL),
            endpoint=os.getenv(
                "OPENROUTER_API_URL",
                "https://openrouter.ai/api/v1/chat/completions",
            ),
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
    if not isinstance(response, dict) or not isinstance(response.get("insights"), list):
        raise ValueError("LLM response must contain an insights array")

    source_messages = {message["message_id"]: message["text"] for message in messages}
    validated = []
    for item in response["insights"]:
        if not isinstance(item, dict):
            raise ValueError("Each insight must be an object")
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
