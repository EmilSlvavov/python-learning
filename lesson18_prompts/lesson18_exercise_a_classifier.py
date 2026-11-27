from collections import Counter
from pathlib import Path
from textwrap import dedent

import openai
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import ResponseInputParam

MODEL = "gpt-4.1-mini"
ENV_FILE = Path(__file__).parent.parent / ".env"
LABELS = ("bug", "feature", "question", "other")

INSTRUCTIONS = dedent("""\
    You classify support tickets for a software product.
    Answer with exactly one label from this list: bug, feature, question, other.
    Write the label in lowercase and nothing else.
    """)

EXAMPLES: list[tuple[str, str]] = [
    ("The app crashes when I click Save.", "bug"),
    ("Please add a dark mode.", "feature"),
    ("How do I export my data to CSV?", "question"),
]

TICKETS = [
    "Login button does nothing on Firefox.",
    "Could you support exporting to PDF?",
    "Where can I change my password?",
    "Error 500 when uploading a photo bigger than 5 MB.",
    "Thanks, the new version is great!",
    "The export to CSV is slow,"
]


def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)  # pyright: ignore[reportUnusedCallResult]
    return OpenAI(timeout=30)


def build_input(examples: list[tuple[str, str]], text: str) -> ResponseInputParam:
    messages: ResponseInputParam = []
    for (example_text, label) in examples:
        messages.append({"role": "user", "content": example_text})
        messages.append({"role": "assistant", "content": label})
    messages.append({"role": "user", "content": text})
    return messages


def normalize_label(raw: str) -> str:
    if (r := raw.strip().strip(".").lower()) in LABELS:
        return r
    else:
        return "other"


def classify(client: OpenAI, text: str) -> str:
    response = client.responses.create(
        model=MODEL,
        instructions=INSTRUCTIONS,
        input=build_input(EXAMPLES, text),
        temperature=0,
        max_output_tokens=16)
    return normalize_label(response.output_text)


def format_summary(labels: list[str]) -> str:
    counted = Counter(labels)
    return ", ".join(f"{label}: {counted[label]}" for label in LABELS)


def main() -> None:
    print("=== Ticket classifier ===")
    try:
        client = make_client(ENV_FILE)
        classified: list[str] = []
        for ticket in TICKETS:
            label = classify(client, ticket)
            classified.append(label)
            print(f"{label:<8} | {ticket}")
        print()
        print(f"Summary: {format_summary(classified)}")
    except openai.AuthenticationError:
        print("Error: invalid API key (401). Check OPENAI_API_KEY in .env.")
    except openai.RateLimitError:
        print("Error: rate limit hit or out of credits (429). Check the Billing page.")
    except openai.APIConnectionError:
        print("Error: could not reach OpenAI. Check your internet connection.")
    except openai.APIStatusError as e:
        print(f"Error: {e.status_code}: {e.message}")
    except openai.OpenAIError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
