from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI

ENV_FILE = Path(__file__).parent.parent / ".env"

def make_client(env_file: Path) -> OpenAI:
    load_dotenv(env_file)
    return OpenAI(timeout=20)

def list_model_ids(client: OpenAI) -> list[str]:
    return sorted(m.id for m in client.models.list()) 

def filter_models(ids: list[str], prefix: str) -> list[str]:
    return list(filter(lambda x: x.startswith(prefix), ids))

def main() -> None:
    print("=== OpenAI connection test ===")
    try:
        client = make_client(ENV_FILE)
        ids = list_model_ids(client)
    except openai.AuthenticationError:
        print("Error: invalid API key (401). Check OPENAI_API_KEY in .env.")
    except openai.PermissionDeniedError:
        print("Error: this key is not allowed to list models (403). Check the key's permissions.")
    except openai.APIConnectionError:
        print("Error: could not reach OpenAI. Check your internet connection.")
    except openai.OpenAIError as e:
        print(f"Error: {e}")
    else:
        print(f"Connected! Your key can see {len(ids)} models.")
        gpt = filter_models(ids, "gpt")
        print(f"{len(gpt)} (first 5):")
        for model in reversed(gpt[:5]):
            print(f"  - {model}")

if __name__ == "__main__":
    main()

