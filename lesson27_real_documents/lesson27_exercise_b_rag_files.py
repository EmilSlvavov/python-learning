from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson21_exercise_a_costs import format_usd
from lesson23_exercise_b_search import EMBED_MODEL, embed_texts
from lesson24_exercise_b_doc_search import ENV_FILE, MAX_CHARS, Chunk
from lesson26_exercise_a_store import ChunkStore, chunk_id
from lesson26_exercise_b_rag_db import ask
from lesson27_exercise_a_loading import (
    add_context,
    empty_pdfs,
    load_folder,
    make_doc_chunks,
)
from openai import OpenAI, OpenAIError

DOCS_DIR = Path(__file__).parent / "docs"
DB_DIR = Path(__file__).parent / "chroma_db"
COLLECTION = f"files-{EMBED_MODEL}-ctx"


def sync(client: OpenAI, store: ChunkStore, chunks: list[Chunk], sections:  list[tuple[str, str]]) -> tuple[int, int]:
    """Add context to new chunks, embed and store them, return (count, tokens)."""
    missing_chunks = add_context(store.missing(chunks), sections)
    embedded = embed_texts(client, [chunk.text for chunk in missing_chunks])
    store.add(missing_chunks, embedded[0])
    return (len(embedded[0]), embedded[1])


def remove_stale(store: ChunkStore, chunks: list[Chunk]) -> int:
    """Delete stored chunks no longer in files, return how many."""
    current = {chunk_id(chunk) for chunk in chunks}
    stored = store.collection.get(include=[])["ids"]
    stale = [stored_id for stored_id in stored if stored_id not in current]
    if not stale:
        return 0
    return store.collection.delete(stale)["deleted"]


def main() -> None:
    """Sync docs folder into DB, answer typed questions until 'quit'."""
    print("=== Ask your files (type 'quit' to exit) ===")
    _ = load_dotenv(ENV_FILE)
    sections = load_folder(DOCS_DIR)
    print(f"Loaded {len(sections)} sections.")
    for empty in empty_pdfs(DOCS_DIR):
        print(f"Warning: no text in {empty} (a scanned PDF needs OCR).")
    chunks = make_doc_chunks(sections, MAX_CHARS)
    store = ChunkStore(DB_DIR, COLLECTION)
    removed = remove_stale(store, chunks)
    try:
        client = OpenAI(timeout=30)
        synced = sync(client, store, chunks, sections)
    except OpenAIError as e:
        print(f"Error: {e}")
        return
    else:
        print(f"Stored: {store.count()} chunks ({synced[0]} new, {removed} removed, {synced[1]} tokens)")
        while True:
            question = input("Question: ").strip()
            if not question:
                continue
            if question.lower() == "quit":
                break
            try:
                answer = ask(client, store, question)
            except openai.OpenAIError as e:
                print(f"Error: {e}")
                continue
            else:
                print(answer.text)
                if answer.sources:
                    print(f"Sources: {', '.join(answer.sources)}")
                print(f"Cost: {format_usd(answer.cost)}")


if __name__ == "__main__":
    main()
