from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI

from lesson21_exercise_b_robust import MODEL
from lesson24_exercise_b_doc_search import ENV_FILE
from lesson25_exercise_a_prompt import NO_ANSWER
from lesson25_exercise_b_rag import K
from lesson27_exercise_a_loading import empty_pdfs
from lesson27_exercise_b_rag_files import DOCS_DIR
from lesson28_exercise_a_scoring import (
    CaseResult,
    answer_ok,
    load_cases,
    result_line,
    summary,
)
from lesson28_exercise_b_run_tests import TEST_FILE


STORE_NAME = "lesson29-docs"
FS_RULES = f"Answer only from the files; if they don't contain the answer, replay exactly {NO_ANSWER}. At most three sentences."


def file_name(source: str) -> str:
    return source.split()[0]


def find_store(client: OpenAI, name: str) -> str | None:
    vectors_stores = client.vector_stores.list()
    for store in vectors_stores:
        if store.name == name:
            return store.id
    return None


def create_store(client: OpenAI, name: str, folder: Path) -> str:
    store = client.vector_stores.create(name=name)
    skip = empty_pdfs(folder)
    for path in sorted(folder.iterdir()):
        if path.name in skip:
            print(f"Skipped {path.name}")
            continue
        with path.open("rb") as file:
            stored = client.vector_stores.files.upload_and_poll(vector_store_id=store.id, file=file)
        if stored.status != "completed":
            error = stored.last_error.message if stored.last_error else "no details"
            print(f"Warning: {path.name} is {stored.status}: {error}")
    return store.id


def fs_ask(client: OpenAI, store_id: str, question: str) -> tuple[str, list[str]]:
    response = client.responses.create(
        model=MODEL,
        instructions=FS_RULES,
        input=question, 
        tools=[{"type": "file_search", "vector_store_ids": [store_id], "max_num_results":K}],
        temperature=0)
    cited: list[str] = []
    for item in response.output:
        if item.type == "message":
            for part in item.content:
                if part.type == "output_text":
                    for note in part.annotations:
                        if note.type == "file_citation" and note.filename not in cited:
                            cited.append(note.filename)
    return response.output_text.strip(), cited


def delete_store(client: OpenAI, store_id: str) -> int:
    deleted: int = 0
    for stored_file in client.vector_stores.files.list(vector_store_id=store_id):
        _ = client.files.delete(stored_file.id)
        deleted += 1
    _ = client.vector_stores.delete(store_id)
    return deleted


def main() -> None:
    print("=== File search test run ===")
    _ = load_dotenv(ENV_FILE)
    cases = load_cases(TEST_FILE)
    try:
        client = OpenAI(timeout=60)
        store_id = find_store(client, STORE_NAME)
        if store_id is None:
            store_id = create_store(client, STORE_NAME, DOCS_DIR)
            print(f"Created {STORE_NAME}.")
        else:
            print(f"Reusing {STORE_NAME}.")
        results: list[CaseResult] = []
        for case in cases:
            text, cited = fs_ask(client, store_id, case.question)
            hit = None if case.source is None else file_name(case.source) in cited
            result = CaseResult(
                question=case.question,
                hit=hit,
                ok=answer_ok(case, text),
                answer=text,
            )
            print(result_line(result))
            if not result.ok:
                print(f"      got: {result.answer}")
            results.append(result)
        print(summary(results))
        if input("Delete the vector store? (y/n): ").strip().lower() == "y":
            deleted = delete_store(client, store_id)
            print(f"Deleted the store and {deleted} files.")
    except openai.OpenAIError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
