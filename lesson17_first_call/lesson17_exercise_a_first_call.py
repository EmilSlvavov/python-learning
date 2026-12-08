from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import Response

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"
TUTOR = "You are a patient Python tutor for a Java developer. Answer in at most two sentences."
PIRATE = "You are a grumpy pirate. Answer in one sentence."


def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)  # pyright: ignore[reportUnusedCallResult]
    return OpenAI(timeout=30)


def ask(client: OpenAI, question: str, instructions: str) -> Response:
    return client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=question,
        max_output_tokens=200)


def format_usage(response: Response) -> str:
    if response.usage is None:
        return f"[{response.model} | usage unknown]"
    return f"[{response.model} | {response.usage.input_tokens} in + {response.usage.output_tokens} out = {response.usage.total_tokens} tokens]"


def total_tokens(responses: list[Response]) -> int:
    all_tokens = 0
    for response in responses:
        if response.usage is None:
            continue
        if t := response.usage.total_tokens:
            all_tokens += t
    return all_tokens


def main() -> None:
    answers: list[Response] = []
    question = "What is the difference between a list and a tuple?"
    print(question)
    try:
        client = make_client(ENV_FILE)
        tutor = ask(client, question, TUTOR)
        pirate = ask(client, question, PIRATE)
        answers.append(tutor)
        answers.append(pirate)
    except openai.AuthenticationError:
        print("Error: invalid API key (401). Check OPENAI_API_KEY in .env.")
    except openai.RateLimitError:
        print("Error: rate limit hit or out of credits (429). Check the Billing page.")
    except openai.APIConnectionError:
        print("Error: could not reach OpenAI. Check your internet connection.")
    except openai.APIStatusError as e:
        print(f"Error {e.status_code}: {e.message}")
    else:
        for answer in answers:
            print(f"A: {answer.output_text}")
            print(format_usage(answer))
        print(total_tokens(answers))


if __name__ == "__main__":
    main()
