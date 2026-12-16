from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson23_exercise_a_vectors import Vector, top_k
from lesson23_exercise_b_search import QUERY_PREFIX, embed_texts
from lesson24_exercise_a_chunking import chunk_text
from openai import OpenAI
from pydantic import BaseModel

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent / "docs"
MAX_CHARS = 300
OVERLAP_WORDS = 20


class Chunk(BaseModel):
    source: str
    index: int
    text: str


def load_documents(folder: Path) -> dict[str, str]:
    documents = sorted([doc for doc in folder.glob("*.txt")])
    return dict(zip((doc.name for doc in documents), (doc.read_text(encoding="utf-8") for doc in documents)))


def make_chunks(source: str, text: str, max_chars: int, overlap_words: int = 0) -> list[Chunk]:
    """Cut document into chunks that keep source and position."""
    chunked = chunk_text(text, max_chars, overlap_words)
    chunks: list[Chunk] = []
    for i,chunk in enumerate(chunked):
        chunks.append(Chunk(source=source, index=i, text=chunk))
    return chunks

def search(client: OpenAI, query: str, chunks: list[Chunk], vectors: list[Vector], k: int = 3) -> list[tuple[float, Chunk]]:
    if not chunks:
        return []
    texts = [query]
    embedded = embed_texts(client, texts, QUERY_PREFIX)
    results = top_k(embedded[0][0], vectors, k)
    return [(score, chunks[index]) for index, score in results]


def preview(text: str, width: int = 60) -> str:
    formatted = text.replace("\n", " ")
    if len(formatted) > width:
        return f"{formatted[0:width]}..."
    return formatted 


def main() -> None:
    print("=== Document search (type 'quit' to exit) ===")
    try:
        _ = load_dotenv(ENV_FILE)
        client = OpenAI(timeout=30)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        docs = load_documents(DOCS_DIR)
        if n:= len(docs):
            print(f"Loaded {n} documents.")
        all_chunks: list[Chunk]= []
        for name, text in docs.items():
            chunks = make_chunks(name, text, MAX_CHARS)
            all_chunks.extend(chunks)
        print(f"Split into {len(all_chunks)} chunks.")
        try:
            all_embeds = embed_texts(client, [chunk.text for chunk in all_chunks])
            print(f"Embedded {len(all_chunks)} chunks ({all_embeds[1]} tokens).")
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
                    results = search(client, query, all_chunks, all_embeds[0])
                except openai.OpenAIError as e:
                    print(f"Error: {e}")
                    continue
                else:
                    for result in results:
                        print(f"{result[0]:.3f}  [{result[1].source} #{result[1].index}]  {preview(result[1].text)}")


if __name__ == "__main__":
    main()
