from pathlib import Path

import openai
from dotenv import load_dotenv
from lesson23_exercise_b_search import QUERY_PREFIX, embed_texts
from lesson24_exercise_b_doc_search import ENV_FILE, MAX_CHARS
from lesson25_exercise_a_prompt import unique_sources
from lesson25_exercise_b_rag import K
from lesson26_exercise_a_store import ChunkStore
from lesson26_exercise_b_rag_db import ask
from lesson27_exercise_a_loading import load_folder, make_doc_chunks
from lesson27_exercise_b_rag_files import (
    COLLECTION,
    DB_DIR,
    DOCS_DIR,
    remove_stale,
    sync,
)
from lesson28_exercise_a_scoring import (
    CaseResult,
    TestCase,
    answer_ok,
    load_cases,
    result_line,
    retrieval_hit,
    summary,
)
from openai import OpenAI

TEST_FILE = Path(__file__).parent / "test_set.json"


def run_case(client: OpenAI, store: ChunkStore, case: TestCase) -> CaseResult:
    """Run one test question, check both search and answer."""
    vectors, _tokens = embed_texts(client, [case.question], QUERY_PREFIX)
    found = store.search(vectors[0], K)
    hit = retrieval_hit(case, unique_sources(found))
    answer = ask(client, store, case.question)
    ok = answer_ok(case, answer.text)
    return CaseResult(question=case.question, hit=hit, ok=ok, answer=answer.text)


def main() -> None:
    """Sync DB, run all test questions, print results and summary."""
    print("=== RAG test run ===")
    _ = load_dotenv(ENV_FILE)
    cases = load_cases(TEST_FILE)
    sections = load_folder(DOCS_DIR)
    chunks = make_doc_chunks(sections, MAX_CHARS)
    store = ChunkStore(DB_DIR, COLLECTION)
    _ = remove_stale(store, chunks)
    try:
        client = OpenAI(timeout=30)
        _ = sync(client, store, chunks, sections)
        results: list[CaseResult] = []
        for case in cases:
            result = run_case(client, store, case)
            print(result_line(result))
            if not result.ok:
                print(f"      got: {result.answer}")
            results.append(result)
    except openai.OpenAIError as e:
        print(f"Error: {e}")
        return
    print(summary(results))


if __name__ == "__main__":
    main()
