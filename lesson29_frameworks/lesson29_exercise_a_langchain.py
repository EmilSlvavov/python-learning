import openai
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableSerializable
from langchain_openai import ChatOpenAI
from lesson23_exercise_b_search import QUERY_PREFIX, embed_texts
from lesson24_exercise_b_doc_search import ENV_FILE, MAX_CHARS
from lesson25_exercise_a_prompt import (
    NO_ANSWER,
    build_prompt,
    filter_results,
    unique_sources,
)
from lesson25_exercise_b_rag import MIN_SCORE, MODEL, RULES, Answer, K
from lesson26_exercise_a_store import ChunkStore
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
    answer_ok,
    load_cases,
    result_line,
    retrieval_hit,
    summary,
)
from lesson28_exercise_b_run_tests import TEST_FILE
from openai import OpenAI


def make_chain() -> RunnableSerializable[dict[str, str], str]:
    """Create LangChain chain"""
    prompt = ChatPromptTemplate.from_messages([
        ("system", RULES),
        ("human", "{prompt}"),
    ])
    llm = ChatOpenAI(model=MODEL, temperature=0)
    return prompt | llm | StrOutputParser()


def lc_ask(
        client: OpenAI, 
        chain: RunnableSerializable[dict[str, str], str], 
        store: ChunkStore, 
        question: str) -> tuple[str, list[str]]:
    """LangChain version of ask"""
    question_embed = embed_texts(client, [question], QUERY_PREFIX)
    result = store.search(question_embed[0][0], K)
    filtered = filter_results(result, MIN_SCORE)
    if not filtered:
        return (NO_ANSWER, [])
    text = chain.invoke({"prompt": build_prompt(question, filtered)}).strip()
    sources = [] if text == NO_ANSWER else unique_sources(filtered)
    return (text, sources)


def main() -> None:
    print("=== LangChain test run ===")
    _ = load_dotenv(ENV_FILE)
    cases = load_cases(TEST_FILE)
    sections = load_folder(DOCS_DIR)
    chunks = make_doc_chunks(sections, MAX_CHARS)
    store = ChunkStore(DB_DIR, COLLECTION)
    _ = remove_stale(store, chunks)
    try:
        client = OpenAI(timeout=30)
        _ = sync(client, store, chunks, sections)
        chain = make_chain()
        results: list[CaseResult] = []
        for case in cases:
            text, sources = lc_ask(client, chain, store, case.question)
            result = CaseResult(
                question=case.question,
                hit=retrieval_hit(case, sources),
                ok=answer_ok(case, text),
                answer=text,
            )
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

