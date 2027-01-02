"""Run the OpenRouter adapter on the Claude demo's synthetic messages."""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from worker.analyze import (
    PROMPT_TEMPLATE,
    RetryableLLMError,
    get_llm,
    validate_insights,
)
from worker.claude_adapter_demo import DEMO_MESSAGES


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "web" / "public" / "openrouter-demo.json"
MAX_REQUEST_ATTEMPTS = 3


def retry_delay(error, attempt):
    """Use a numeric Retry-After when available, otherwise short backoff."""
    try:
        delay = float(error.retry_after)
    except (TypeError, ValueError):
        delay = 2 ** (attempt - 1)
    return min(max(delay, 0), 30)


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Set OPENROUTER_API_KEY in the environment or repository .env file first.")

    # The selected model comes from MINDTRACE_LLM_MODEL, or the adapter default.
    os.environ["MINDTRACE_LLM_PROVIDER"] = "openrouter"
    llm = get_llm()

    print("INPUT MESSAGES")
    print(json.dumps(DEMO_MESSAGES, ensure_ascii=False, indent=2))
    for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
        try:
            raw_response = llm.generate(DEMO_MESSAGES, PROMPT_TEMPLATE)
            break
        except RetryableLLMError as exc:
            if attempt == MAX_REQUEST_ATTEMPTS:
                print(f"OpenRouter request failed after {attempt} attempts: {exc}", file=sys.stderr)
                raise SystemExit(1) from None
            delay = retry_delay(exc, attempt)
            print(
                f"OpenRouter temporarily unavailable (attempt {attempt}/{MAX_REQUEST_ATTEMPTS}); "
                f"retrying in {delay:g}s.",
                file=sys.stderr,
            )
            time.sleep(delay)
        except RuntimeError as exc:
            print(f"OpenRouter request failed: {exc}", file=sys.stderr)
            raise SystemExit(1) from None

    print("\nRAW RESPONSE")
    print(raw_response)
    try:
        validated_result = validate_insights(raw_response, DEMO_MESSAGES)
    except ValueError as exc:
        raise SystemExit(f"\nWORKER VALIDATION FAILED: {exc}") from None

    print("\nVALIDATED RESULT")
    print(json.dumps(validated_result, ensure_ascii=False, indent=2))

    demo_data = {
        "label": "demo data",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "messages": DEMO_MESSAGES,
        "insights": validated_result,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(demo_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"\nSaved validated demo data to {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
