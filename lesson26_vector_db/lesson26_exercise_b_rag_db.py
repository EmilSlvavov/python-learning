from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson21_exercise_a_costs import cost_usd, format_usd
from lesson23_exercise_b_search import EMBED_MODEL, QUERY_PREFIX, embed_texts
from lesson24_exercise_b_doc_search import DOCS_DIR, ENV_FILE
from lesson25_exercise_a_prompt import (
    NO_ANSWER,
    build_prompt,
    filter_results,
    unique_sources,
)
from lesson25_exercise_b_rag import MIN_SCORE, MODEL, RULES, Answer, K, load_all_chunks
from lesson26_exercise_a_store import ChunkStore
from openai import OpenAI

DB_DIR = Path(__file__).parent / "chroma_db"
COLLECTION = f"docs-{EMBED_MODEL}"


def sync(client: OpenAI, store: ChunkStore, folder: Path) -> tuple[int, int]:
    all_chunks = load_all_chunks(folder)
    missing_chunks = store.missing(all_chunks)
    embedded = embed_texts(client, [chunk.text for chunk in missing_chunks])
    store.add(missing_chunks, embedded[0])
    return (len(embedded[0]), embedded[1])


def ask(client: OpenAI, store: ChunkStore, question: str) -> Answer:
    """Answer question from stored chunks, call model only if good matches left."""
    question_embed = embed_texts(client, [question], QUERY_PREFIX)
    result = store.search(question_embed[0][0], K)
    filtered = filter_results(result, MIN_SCORE)
    if not filtered:
        return Answer(text=NO_ANSWER, sources=[], cost=0.0)
    response = client.responses.create(
        model=MODEL,
        instructions=RULES,
        input=build_prompt(question, filtered),
        temperature=0,
        max_output_tokens=300)
    text = response.output_text.strip()
    sources = [] if text == NO_ANSWER else unique_sources(filtered)
    cost = 0.0
    usage = response.usage
    if usage is not None:
        cost = cost_usd(response.model, usage.input_tokens, usage.output_tokens)
    return Answer(text=text, sources=sources, cost=cost)



def main() -> None:
    print("=== Ask your documents (type 'quit' to exit) ===")
    store = ChunkStore(DB_DIR, COLLECTION)
    try:
        _ = load_dotenv(ENV_FILE)
        client = OpenAI(timeout=30)
        added, tokens = sync(client, store, DOCS_DIR)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    else:

        print(f"Sorted: {store.count()} chunks {added} new ({tokens} tokens).")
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
