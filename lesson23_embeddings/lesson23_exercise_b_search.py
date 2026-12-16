from pathlib import Path

from dotenv import load_dotenv
import openai

from lesson23_exercise_a_vectors import Vector, top_k
from openai import OpenAI
from pydantic import BaseModel, ValidationError

ENV_FILE = Path(__file__).parent.parent / ".env"
INDEX_FILE = Path(__file__).parent / "index.json"
EMBED_MODEL = "nomic-embed-text"
EMBED_CLIENT = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "
DOCS: list[str] = [
    "Tuples are immutable: they cannot be changed after they are created.",
    "Lists are mutable: you can add, remove and replace items.",
    "A dictionary maps keys to values.",
    "The wifi password is on a note on the fridge.",
    "The router is in the hallway, behind the coat rack.",
    "Pasta with tomato sauce takes 20 minutes to cook.",
    "The pizza place on the corner is closed on Mondays.",
    "The invoice for March was paid twice by mistake.",
    "Rent is due on the first day of every month.",
    "The dentist appointment is on Friday at 10:00.",
]


class Entry(BaseModel):
    text: str
    vector: Vector


class IndexFile(BaseModel):
    model: str
    entries: list[Entry]


def embed_texts(_client: OpenAI, texts: list[str], prefix: str = DOC_PREFIX) -> tuple[list[Vector], int]:
    """Turn texts into vectors with local nomic, adding doc prefix for chunks or query prefix for questions."""
    if not texts:
        return ([], 0)
    embedded = EMBED_CLIENT.embeddings.create(model= EMBED_MODEL, input=[prefix + text for text in texts])
    embeddings: list[Vector] = [embedding.embedding for embedding in embedded.data]
    return (embeddings, embedded.usage.prompt_tokens)


class SemanticIndex:
    def __init__(self) -> None:
        self.entries: list[Entry] = []


    def has(self, text: str) -> bool:
        return text in [entry.text for entry in self.entries]


    def add_texts(self, client: OpenAI, texts: list[str]) -> tuple[int, int]:
        cleaned = [text.strip() for text in texts]
        stripped = [text
            for i,text in enumerate(cleaned)
            if (text and not self.has(text) and text not in cleaned[:i])]
        if stripped:
            embeddings = embed_texts(client, stripped)
            for value, vector in zip(stripped, embeddings[0]):
                entry = Entry(text=value, vector=vector)
                self.entries.append(entry)
            return (len(embeddings[0]), embeddings[1])
        return (0,0)


    def search(self, client: OpenAI, query: str, k: int = 3) -> list[tuple[float, str]]:
        if not self.entries:
            return []
        texts = [query]
        embedded = embed_texts(client, texts, QUERY_PREFIX)
        results = top_k(embedded[0][0], [entry.vector for entry in self.entries], k)
        return [(score, self.entries[index].text) for index, score in results]


    def save(self, path: Path) -> None:
        index_file = IndexFile(model=EMBED_MODEL, entries=self.entries)
        json_string = IndexFile.model_dump_json(index_file)
        _ = path.write_text(json_string, encoding="utf-8")


    def load(self, path: Path) -> None:
        if not path.exists():
            return
        text = path.read_text(encoding="utf-8")
        try:
            index_file = IndexFile.model_validate_json(text)
        except ValidationError:
            return
        else:
            if index_file.model != EMBED_MODEL:
                return
            else:
                self.entries = index_file.entries
        

def main() -> None:
    print("=== Semantic search (type 'quit' to exit) ===")
    try:
        load_dotenv(ENV_FILE)
        client = OpenAI(timeout=30)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        semantic_index = SemanticIndex()
        semantic_index.load(INDEX_FILE)
        print(f"Loaded {len(semantic_index.entries)} entries.")
        try:
            texts = semantic_index.add_texts(client, DOCS)
            print(f"Embedded {texts[0]} new texts ({texts[1]} tokens).")
        except openai.OpenAIError as e:
            print(f"Error: {e}")
            return
        else:
            while True:
                query = input("Query: ").strip()
                if not query:
                    continue
                if query == "quit":
                    print("Bye!")
                    break
                try:
                    results = semantic_index.search(client, query)
                except openai.OpenAIError as e:
                    print(f"Error: {e}")
                    continue
                else:
                    for score, query in results:
                        print(f"{score:.3f}  {query}")
            semantic_index.save(INDEX_FILE)
            print(f"Saved {len(semantic_index.entries)} entries.")


if __name__ == "__main__":
    main()
