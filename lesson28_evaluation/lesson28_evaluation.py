# Lesson 28: Making RAG good - testing it with a list of questions
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 6 small REAL API calls (3 embedding, 3 chat): well under one cent.

from pathlib import Path

from dotenv import load_dotenv
from lesson23_exercise_b_search import embed_texts
from lesson24_exercise_b_doc_search import Chunk, search
from lesson25_exercise_a_prompt import NO_ANSWER, build_prompt, unique_sources
from lesson25_exercise_b_rag import RULES
from lesson27_exercise_a_loading import load_folder, make_doc_chunks
from openai import OpenAI
from pydantic import BaseModel, Field

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent.parent / "lesson27_real_documents" / "docs"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. "I tried three questions and it worked" is not testing
# ============================================================

# Every RAG program has knobs: chunk size, k, MIN_SCORE, the rules, the model.
# Turning one knob makes some answers better and, quietly, others worse.
# If you only try a few questions by hand, you notice the better ones and miss the broken ones.
#
# The fix is the same as in normal programming: write the tests down once, run them after every change.
# Java comparison: a JUnit test suite, where each test is "this question should give this kind of answer".


# ============================================================
# 2. A test set: questions plus what "good" looks like
# ============================================================

# test_set.json (next to this file) holds 10 questions about the Lesson 27 documents.
# Each case says three things:
#
#   question        what a user would ask
#   source          the page that contains the answer, or null if the documents don't have it
#   must_contain    words a correct answer has to include
#
#   {"question": "How much can a hotel in Paris cost per night?",
#    "source": "travel_policy.pdf (page 1)", "must_contain": ["160"]}
#
#   {"question": "What is the CEO's phone number?", "source": null, "must_contain": []}
#
# Two kinds of questions on purpose:
#   answerable      the program should find the page and answer
#   unanswerable    the program should say "I don't know". It must not invent an answer.
#
# Good test questions are written the way a person asks, not copied from the document:
# "Can I fly business class on a four hour flight?" and not "Business class is allowed only ...".


# ============================================================
# 3. Two separate checks (Lesson 25, section 11)
# ============================================================

# A wrong answer has one of two causes, and the fix is completely different:
#
#   Retrieval failed     the right page was not among the chunks found -> fix chunking, k, the store
#   Generation failed    the right page WAS there, the model still answered badly -> fix the rules/prompt
#
# So every test case gets two checks, one per half.

sections = load_folder(DOCS_DIR)                        # yours, Lesson 27 A
chunks: list[Chunk] = make_doc_chunks(sections, 300)    # yours, Lesson 27 A
vectors, _tokens = embed_texts(client, [chunk.text for chunk in chunks])       # yours, Lesson 23
print(len(chunks))                                      # 10


# ============================================================
# 4. Checking retrieval: did the right page come back?
# ============================================================

question = "How much can a hotel in Paris cost per night?"
expected_source = "travel_policy.pdf (page 1)"

results = search(client, question, chunks, vectors, 3)  # yours, Lesson 24
found_sources = unique_sources(results)                 # yours, Lesson 25 A
print(found_sources)                                    # ['travel_policy.pdf (page 1)', ...]
print(expected_source in found_sources)                 # True   -> a "hit"

# Count the hits over all answerable questions: "7 of 8 found the right page".
# You'll see this called RECALL AT K (recall@k): of the questions, how many had the right chunk
# somewhere in the top k results. "Recall" = how much of what you needed you got back.


# ============================================================
# 5. Checking the answer: required words
# ============================================================

response = client.responses.create(
    model=MODEL, instructions=RULES, input=build_prompt(question, results),
    temperature=0, max_output_tokens=200,
)
answer = response.output_text.strip()
print(answer)                       # A hotel in Paris may cost at most 160 euros per night.

must_contain = ["160"]
print(all(word.lower() in answer.lower() for word in must_contain))     # True

# all() is the partner of any() (Lesson 23): True only if EVERY item is true.
# .lower() on both sides, so "Team Lead" matches "team lead".
#
# Why not compare with one exact expected answer? The model words things differently every time
# ("at most 160 euros", "up to €160", ...). Required words check the FACT, not the wording.
#
# The limits, so you choose the words carefully:

print("160" in "Up to one hundred sixty euros.")      # False   right answer, check fails
print("25" in "No, 25 days of notice are needed.")    # True    wrong answer, check passes
# Use the most specific word or number of the fact. Keep it cheap and fast: no API call.


# ============================================================
# 6. Checking "I don't know"
# ============================================================

question2 = "What is the CEO's phone number?"
results2 = search(client, question2, chunks, vectors, 3)
response = client.responses.create(
    model=MODEL, instructions=RULES, input=build_prompt(question2, results2),
    temperature=0, max_output_tokens=200,
)
answer2 = response.output_text.strip()
print(answer2 == NO_ANSWER)        # True    passes only with EXACTLY the agreed sentence

# This is why Lesson 25 asked for "reply with exactly: ...": an exact sentence is easy to test.
#
# Watch both directions:
#   unanswerable question answered        -> the program invents things (worst case)
#   answerable question gets "I don't know" -> MIN_SCORE too high, or the rules too strict
# A good test set has both kinds, so you see when fixing one breaks the other.


# ============================================================
# 7. A model as the judge
# ============================================================

# Required words can't judge everything ("Is this explanation correct and complete?").
# Another option: ask a model to grade the answer. This is called LLM-AS-A-JUDGE
# (LLM = Large Language Model, the kind of model behind gpt-4.1-mini).
#
# Structured output (Lesson 20): responses.parse fills a pydantic class instead of returning free text.


class Verdict(BaseModel):
    correct: bool = Field(description="True if the answer states the same facts as the reference")
    reason: str = Field(description="One short sentence explaining the decision")


judged = client.responses.parse(
    model=MODEL,
    instructions="You grade answers. Compare the answer with the reference facts. Wording does not matter.",
    input=f"Question: {question}\nReference: hotels in Paris cost at most 160 euros per night.\nAnswer: {answer}",
    text_format=Verdict,
    temperature=0,
)
verdict = judged.output_parsed       # Verdict | None (Lesson 20, section 9: check before use)
if verdict is not None:
    print(verdict.correct, verdict.reason)    # True The answer gives the same limit of 160 euros.

# Good:  understands meaning, so "one hundred sixty" passes.
# Bad:   costs an API call per test, is slower, and the judge itself can be wrong.
# Common practice: cheap word checks for most cases, a judge only where words aren't enough.


# ============================================================
# 8. Reading the results
# ============================================================

# A full run gives you lines like:
#
#   PASS  [hit]   How much can a hotel in Paris cost per night?
#   FAIL  [hit]   Can I fly business class on a four hour flight?      <- page found, answer wrong:
#                                                                           look at the rules/prompt
#   FAIL  [miss]  What does error E2 on the coffee machine mean?       <- page not found:
#                                                                           look at chunks, k, MIN_SCORE
#   PASS  [n/a]   What is the CEO's phone number?                      <- unanswerable, said "I don't know"
#
#   Retrieval: 7/8 answerable questions found the right source.
#   Answers: 9/10 passed.
#
# Change ONE knob, run again, compare the two numbers. Keep the change only if they get better.


# ============================================================
# 9. Common improvements (what they are, so you recognise them)
# ============================================================

# Each one fixes a specific kind of failure. Add one only when your test set shows that failure.
#
# HYBRID SEARCH: meaning + exact words.
#   Embeddings are good at meaning, weaker at exact codes and names: "E2", "CM-200", "ext. 4410".
#   Hybrid search runs a classic keyword search AND the vector search, and merges the two lists.
#   Helps when questions use codes, product names or numbers.
#
# RE-RANKING: a second, more careful look.
#   Vector search is fast but rough. A re-ranker takes the top 20 chunks and scores each one
#   together with the question, more slowly and more accurately, then keeps the best 3.
#   Like a quick shortlist first, then a real interview with the shortlisted people.
#
# QUERY REWRITING: fix the question before searching.
#   "And for taxis?" means nothing alone (Lesson 25, section 13). A model first rewrites it into
#   "Are taxis paid back on work trips?" using the chat history, then that is searched.
#
# BETTER CHUNKS: often the cheapest win.
#   Different sizes, overlap, or adding the document title to each chunk so it isn't anonymous.


# ============================================================
# 10. Keep the test set growing
# ============================================================

# Every time someone reports a wrong answer, add that question to test_set.json first, then fix it.
# The test then makes sure the same mistake never comes back unnoticed.
# Java comparison: writing a regression test for every bug before fixing it.
