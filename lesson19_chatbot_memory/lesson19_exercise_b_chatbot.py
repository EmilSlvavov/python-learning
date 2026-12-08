from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson19_exercise_a_memory import ChatMemory  # pyright: ignore[reportImplicitRelativeImport]
from openai import OpenAI
from openai.types.responses import Response

MODEL = "gpt-4.1-mini"
ENV_FILE = Path(__file__).parent.parent / ".env"
INSTRUCTIONS = "You are a friendly Python tutor for a Java developer. Answer in at most 3 sentences."
HISTORY_FILE = Path(__file__).parent / "chat_history.json"
MAX_MESSAGES = 10

def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)  # pyright: ignore[reportUnusedCallResult]
    return OpenAI(timeout=30)

def ask(client : OpenAI, memory: ChatMemory, text: str) -> Response:
    memory.add("user", text)
    response = client.responses.create(
        model=MODEL, 
        instructions=INSTRUCTIONS, 
        input=memory.to_input(), 
        max_output_tokens=300)
    memory.add("assistant", response.output_text)
    return response

def format_turn_info(response: Response, memory: ChatMemory) -> str:
    if response.usage is None:
        return f"[usage unknown | {len(memory)} in memory]"
    return f"[{response.usage.input_tokens} in + {response.usage.output_tokens} | {len(memory)} in memory]"

def main() -> None:
    print("=== Python tutor with memory ===")
    print("Commands: /history, /reset, quit")
    try:
        client = make_client(ENV_FILE)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        memory = ChatMemory(MAX_MESSAGES)
        memory.load(HISTORY_FILE)
        if len(memory):
            print(f"Loaded {len(memory)} from chat_history.json")
        while True:
            text = input("You: ").strip()
            match text.lower():
                case "":
                    continue
                case "quit":
                    break
                case "/history":
                    print(memory.format_history())
                case "/reset":
                    memory.clear()
                    print("Memory cleared.")
                case _:
                    try:
                        response = ask(client, memory, text)
                    except openai.AuthenticationError as e:
                        memory.remove_last()
                        print(f"Error: {e}")
                        break
                    except openai.OpenAIError as e:
                        memory.remove_last()
                        print(f"Error: {e}")
                        continue
                    else:
                        print(f"Bot: {response.output_text}")
                        print(format_turn_info(response, memory))
        memory.save(HISTORY_FILE)
        print(f"Saved {len(memory)} messages to chat_history.json. Bye!")


if __name__ == "__main__":
    main()
