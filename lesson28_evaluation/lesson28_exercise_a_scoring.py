from pathlib import Path

from lesson25_exercise_a_prompt import NO_ANSWER
from pydantic import BaseModel


class TestCase(BaseModel):
    question: str
    source: str | None
    must_contain: list[str]

class TestSet(BaseModel):
    cases: list[TestCase]

class CaseResult(BaseModel):
    question: str
    hit: bool | None
    ok: bool
    answer: str


def load_cases(path: Path) -> list[TestCase]:
    loaded = path.read_text(encoding="utf-8")
    test_set = TestSet.model_validate_json(loaded)
    return test_set.cases


def retrieval_hit(case: TestCase, sources: list[str]) -> bool | None:
    if case.source is None:
        return None
    return case.source in sources


def answer_ok(case: TestCase, answer: str) -> bool:
    if case.source is None:
        return answer == NO_ANSWER    
    else:
        if answer == NO_ANSWER:
            return False
    return all(word.lower() in answer.lower() for word in case.must_contain)


def result_line(result: CaseResult) -> str:
    status = "n/a" if result.hit is None else "hit" if result.hit else "miss"
    passed = "PASS" if result.ok else "FAIL"
    return f"{passed}  [{status}]  {result.question}"


def summary(results: list[CaseResult]) -> str:
    correct_sources = sum(result.hit is True for result in results)

    answerable = sum(result.hit is not None for result in results)

    correct_answers = sum(result.ok for result in results)

    return (
        f"Retrieval: {correct_sources}/{answerable} "
        f"answerable questions found the right source.\n"
        f"Answers: {correct_answers}/{len(results)} passed.")
