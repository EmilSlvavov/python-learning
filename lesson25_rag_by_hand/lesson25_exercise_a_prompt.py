from lesson24_exercise_b_doc_search import Chunk

NO_ANSWER = "I don't know based on the documents."


def label(chunk: Chunk) -> str:
    """Short tag naming chunk's source and position."""
    return f"{chunk.source} #{chunk.index}"


def filter_results(results: list[tuple[float, Chunk]], min_score: float) -> list[tuple[float, Chunk]]:
    """Keep only results scoring at least min_score."""
    filtered: list[tuple[float, Chunk]] = []
    for result in results:
        if result[0] >= min_score:
            filtered.append(result)
    return filtered


def build_context(results: list[tuple[float, Chunk]]) -> str:
    """Join found chunks into one text, each under its label."""
    context: list[str] = []
    for result in results:
        context.append("[" + label(result[1]) + "]" + "\n" + result[1].text)
    return "\n\n".join(context)


def build_prompt(question: str, results: list[tuple[float, Chunk]]) -> str:
    """Wrap chunks in <context> and question in <question> for the model."""
    return f"""<context>
{build_context(results)}
</context>

<question>
{question}
</question>"""


def unique_sources(results: list[tuple[float, Chunk]]) -> list[str]:
    """List each result's source once, in order."""
    sources: list[str] = []
    for _score, chunk in results:
        if (source := chunk.source) not in sources:
            sources.append(source)
    return sources
