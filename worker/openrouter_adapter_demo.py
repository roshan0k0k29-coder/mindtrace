"""Run the OpenRouter adapter on the Claude demo's synthetic messages."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

from worker.analyze import (
    OPENROUTER_DEFAULT_MODEL,
    PROMPT_TEMPLATE,
    get_llm,
    validate_insights,
)
from worker.claude_adapter_demo import DEMO_MESSAGES


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    if not os.getenv("OPENROUTER_API_KEY"):
        raise SystemExit("Set OPENROUTER_API_KEY in the environment or repository .env file first.")

    # This demo always exercises the requested OpenRouter model.
    os.environ["MINDTRACE_LLM_PROVIDER"] = "openrouter"
    os.environ["MINDTRACE_LLM_MODEL"] = OPENROUTER_DEFAULT_MODEL
    llm = get_llm()

    print("INPUT MESSAGES")
    print(json.dumps(DEMO_MESSAGES, ensure_ascii=False, indent=2))
    raw_response = llm.generate(DEMO_MESSAGES, PROMPT_TEMPLATE)

    print("\nRAW RESPONSE")
    print(raw_response)
    try:
        validated_result = validate_insights(raw_response, DEMO_MESSAGES)
    except ValueError as exc:
        raise SystemExit(f"\nWORKER VALIDATION FAILED: {exc}") from None

    print("\nVALIDATED RESULT")
    print(json.dumps(validated_result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
