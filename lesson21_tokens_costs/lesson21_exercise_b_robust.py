import time
from pathlib import Path
from typing import Callable

import openai
from dotenv import load_dotenv
from lesson21_exercise_a_costs import UsageTracker, format_usd  # pyright: ignore[reportImplicitRelativeImport]
from openai import (
    APIConnectionError,
    InternalServerError,
    OpenAI,
    OpenAIError,
    RateLimitError,
)

MODEL = "gpt-4.1-mini"
ENV_FILE = Path(__file__).parent.parent / ".env"
INSTRUCTIONS = "You are a Python tutor. Answer in at most 2 sentences."
BUDGET_USD = 0.0002
MAX_INPUT_TOKENS = 200
QUESTIONS = [
    "What is a generator in Python?",
    "What does the walrus operator do?",
    "Explain this: " + "very " * 300 + "long question.",
    "What is a context manager?",
]


def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)  # pyright: ignore[reportUnusedCallResult]
    return OpenAI(timeout=30, max_retries=0)

def is_retryable(e: Exception) -> bool:
    return (isinstance(e, RateLimitError) and e.code != "insufficient_quota"
    ) or isinstance(e, (APIConnectionError, InternalServerError))


def call_with_retry[T](func: Callable[[], T], max_attempts: int = 3, base_delay: float = 1.0) -> T:
    for attempt in range(1, max_attempts + 1):
        try:
            return func()
        except openai.OpenAIError as e:
            if not is_retryable(e) or attempt == max_attempts:
                raise
            delay = base_delay * 2.0 ** (attempt - 1)
            print(f"Attempt {attempt} failed ({type(e).__name__}), retrying in {delay}s...")
            time.sleep(delay)
    raise AssertionError("unreachable")


def ask(client: OpenAI, tracker: UsageTracker, question: str) -> tuple[str, float]:
    count = call_with_retry( lambda: 
        client.responses.input_tokens.count(model=MODEL, instructions=INSTRUCTIONS, input=question))
    if (n:= count.input_tokens) > MAX_INPUT_TOKENS:
        raise ValueError(f"question too long ({n} tokens, max {MAX_INPUT_TOKENS})")
    response = call_with_retry(lambda: 
        client.responses.create(model=MODEL, instructions=INSTRUCTIONS, input=question, max_output_tokens=150))
    cost = 0
    if (usage:= response.usage )!= None:
        cost = tracker.record(response.model, usage.input_tokens, usage.output_tokens, usage.input_tokens_details.cached_tokens)
    return response.output_text, cost 


def main() -> None:
    print(f"=== Robust tutor {BUDGET_USD} ===")
    try:
        client = make_client(ENV_FILE)
        tracker = UsageTracker(BUDGET_USD)
    except OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        for question in QUESTIONS:
            if tracker.over_budget():
                print(f"Budget reached, skipping: {question[:40]}")
                continue
            else:
                print(f"Q: {question[:40]}")
                try:
                    awnser = ask(client, tracker, question)
                except ValueError as e:
                    print(f"Skipped: {e}")
                    continue
                except openai.OpenAIError as e:
                    print(f"Error: {e}")
                    break
                else:
                    print(f"A: {awnser[0]}, cost {format_usd(awnser[1])}")
        print()
        print(tracker.summary())


if __name__ == "__main__":
    main()




