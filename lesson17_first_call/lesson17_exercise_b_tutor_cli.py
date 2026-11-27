import openai
from lesson17_exercise_a_first_call import (  # pyright: ignore[reportImplicitRelativeImport]
    ENV_FILE,
    TUTOR,
    ask,
    format_usage,
    make_client,
)

MAX_LENGTH = 300


def main() -> None:
    print("=== Python tutor (type 'quit' to exit) ===")
    try:
        client = make_client(ENV_FILE)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        questions = 0
        tokens = 0
        while True:
            question = input("You: ").strip()
            if not question:
                continue
            if question.lower() == "quit":
                break
            if len(question) > MAX_LENGTH:
                print(f"Question too long ({len(question)} characters, max 300).")
                continue
            try:
                response = ask(client, question, TUTOR)
            except openai.AuthenticationError:
                print("Error: invalid API key (401). Check OPENAI_API_KEY in .env.")
                break
            except openai.RateLimitError:
                print("Error: rate limit hit or out of credits (429). Try again in a moment.")
                continue
            except openai.APIConnectionError:
                print("Error: could not reach OpenAI. Try again.")
                continue
            else:
                print(f"Tutor: {response.output_text}")
                print(format_usage(response))
                questions += 1
                if response.usage is not None:
                    tokens += response.usage.total_tokens
        print(f"Session: {questions} question(s), {tokens} tokens total.")


if __name__ == "__main__":
    main()
