from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson22_exercise_a_tasks import TOOLS, TaskStore, run_tool  # pyright: ignore[reportImplicitRelativeImport]
from openai import OpenAI, OpenAIError
from openai.types.responses import ResponseFunctionToolCall, ResponseInputParam

INSTRUCTIONS = (
    "You are a todo-list assistant. Use the tools to add, complete and list tasks. "
    + "Never invent task ids: call list_tasks first if you don't know the id. "
    + "Answer in one or two short sentences."
)
MODEL = "gpt-4.1-mini"
ENV_FILE = Path(__file__).parent.parent / ".env"


def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)  # pyright: ignore[reportUnusedCallResult]
    return OpenAI(timeout=30)

def chat_turn(client: OpenAI, store: TaskStore, messages: ResponseInputParam, text: str, max_round: int = 5) -> str:
    messages.append({"role": "user", "content": text})
    for _ in range(max_round):
        response = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=messages,
            tools=TOOLS,
            max_output_tokens=300)
        tool_calls = [i for i in response.output if isinstance(i, ResponseFunctionToolCall)]
        if not tool_calls:
            messages.append({"role": "assistant", "content": response.output_text})
            return response.output_text
        else:
            for call in tool_calls:
                output = run_tool(store, call.name, call.arguments)
                print(f"  [tool] {call.name}({call.arguments}) -> {output}")
                messages.append({"type": "function_call", "call_id": call.call_id,
                                "name": call.name, "arguments": call.arguments})
                messages.append({"type": "function_call_output", "call_id": call.call_id, "output": output})
    return "Error: too many tool rounds"


def main() -> None:
    print("=== Todo assistant (type 'quit' to exit) ===")
    try:
        client = make_client(ENV_FILE)
        store = TaskStore()
        messages: ResponseInputParam = []
    except OpenAIError as e:
        print(f"Error: {e}")
    else:
        while True:
            text = input("You: ").strip()
            if not text:
                continue
            if text.lower() == "quit":
                print("Bye!")
                break
            before = len(messages)
            try:
                reply = chat_turn(client, store, messages, text)
            except openai.OpenAIError as e:
                del messages[before:]
                print(f"Error: {e}")
                continue
            else:
                print(f"Bot: {reply}")
        print("Final list:")
        tasks = run_tool(store, "list_tasks", '{"only_open":false}')
        print(tasks)


if __name__ == "__main__":
    main()


