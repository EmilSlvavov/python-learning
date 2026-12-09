# Lesson 23: Embeddings - turning text into numbers that capture meaning
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 9 small REAL API calls with text-embedding-3-small.
#    Embeddings are about 20 times cheaper than gpt-4.1-mini input: the whole file costs far less than 1/100 of a cent.

import math
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ENV_FILE = Path(__file__).parent.parent / ".env"
EMBED_MODEL = "text-embedding-3-small"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)

# ============================================================
# 1. The problem: keyword search can't see meaning
# ============================================================

notes = ["Tuples are immutable", "The wifi password is on the fridge"]
question = "sequences that can't change"

words = question.lower().split()
print([n for n in notes if any(w in n.lower() for w in words)])     # []

# A person sees at once that the first note answers the question. The code finds nothing,
# because no WORD is the same: "immutable" is not "can't change", "tuples" is not "sequences".
#
# RAG needs to find the right pieces of YOUR documents for a question.
# For that we need a way to compare texts by MEANING. That is what embeddings do.


# ============================================================
# 2. An embedding: text in, a list of numbers out
# ============================================================

response = client.embeddings.create(model=EMBED_MODEL, input="Tuples are immutable")

# What are these names?
#
#   client.embeddings          A second "department" of the same client, next to client.responses.
#                              It talks to a different endpoint: POST /v1/embeddings.
#   EMBED_MODEL                Embeddings use their OWN models. "text-embedding-3-small" is not a
#                              chat model: it can't answer questions, it only turns text into numbers.
#   CreateEmbeddingResponse    The class of `response` (from openai.types). A Pydantic model, like
#                              Response in Lesson 17: no "Param" suffix = something you RECEIVE.
#                              Fields: .data, .model, .usage
#   Embedding                  The class of each item in response.data (also openai.types).
#                              Fields: .embedding (the numbers, list[float]) and .index (its position).
#
# Java comparison: CreateEmbeddingResponse is a DTO holding a List<Embedding>.

print(type(response).__name__)       # CreateEmbeddingResponse
print(len(response.data))            # 1        one text in -> one Embedding out
vector = response.data[0].embedding
print(len(vector))                   # 1536     ALWAYS 1536 numbers with this model, for any text length
print(vector[:3])                    # e.g. [0.0214, -0.0388, 0.0051]
print(response.model)                # text-embedding-3-small

# There is no output_text. Nothing is "answered": the numbers ARE the result.
# One number alone means nothing. Only the whole list, compared with another list, is useful.


# ============================================================
# 3. A vector is a direction
# ============================================================

# A list of numbers used this way is called a VECTOR. A type alias gives it a readable name
# (same idea as Role = Literal[...] in Lesson 19: a new NAME for an existing type, not a new class).
Vector = list[float]

# With 2 numbers you can draw it: an arrow from (0, 0) to the point (x, y).
right: Vector = [1.0, 0.0]        # ->
up: Vector = [0.0, 1.0]           # ^
up_right: Vector = [1.0, 1.0]     # /
left: Vector = [-1.0, 0.0]        # <-

# The embedding model puts every text at a point in a space with 1536 dimensions instead of 2,
# in such a way that texts with a similar MEANING point in a similar DIRECTION.
# Nobody can picture 1536 dimensions, but the maths is the same as for 2.


# ============================================================
# 4. Comparing two directions: cosine similarity
# ============================================================

def dot(a: Vector, b: Vector) -> float:
    # Multiply the numbers pair by pair and add everything up.
    # zip(a, b) walks through both lists together. strict=True raises ValueError when the
    # lengths differ, instead of silently ignoring the extra numbers.
    return sum(x * y for x, y in zip(a, b, strict=True))


def norm(a: Vector) -> float:
    # The LENGTH of the arrow (Pythagoras). math.sqrt is the square root, from the standard library.
    return math.sqrt(dot(a, a))


def cosine_similarity(a: Vector, b: Vector) -> float:
    # The dot product, with both lengths divided out, so only the DIRECTION counts.
    return dot(a, b) / (norm(a) * norm(b))


print(dot([1.0, 2.0, 3.0], [4.0, 5.0, 6.0]))             # 32.0    1*4 + 2*5 + 3*6
print(norm([3.0, 4.0]))                                  # 5.0     sqrt(9 + 16)

print(cosine_similarity(right, right))                   # 1.0     same direction
print(round(cosine_similarity(right, up_right), 4))      # 0.7071  45 degrees apart
print(cosine_similarity(right, up))                      # 0.0     90 degrees: nothing in common
print(cosine_similarity(right, left))                    # -1.0    opposite

# Length doesn't matter, only direction:
print(round(cosine_similarity([1.0, 1.0], [5.0, 5.0]), 4))   # 1.0

# print(dot([1.0, 2.0], [1.0]))                          # ❌ ValueError: zip() argument 2 is shorter than argument 1
# print(cosine_similarity([0.0, 0.0], [1.0, 0.0]))       # ❌ ZeroDivisionError: a zero vector has no direction


# ============================================================
# 5. Comparing real sentences
# ============================================================

def embed(text: str) -> Vector:
    return client.embeddings.create(model=EMBED_MODEL, input=text).data[0].embedding


tuples_note = embed("Tuples are immutable")
related = embed("Sequences that can't be changed")
unrelated = embed("The wifi password is on the fridge")

print(round(cosine_similarity(tuples_note, related), 3))      # e.g. 0.41   <- related meaning
print(round(cosine_similarity(tuples_note, unrelated), 3))    # e.g. 0.07   <- nothing in common

# No shared words, and still the first pair scores much higher. That is the whole trick.


# ============================================================
# 6. How to read a score
# ============================================================

#   close to 1.0    almost the same text
#   0.4 - 0.7       clearly about the same thing          (typical for a good match with this model)
#   0.1 - 0.3       loosely related
#   around 0.0      unrelated
#
# These ranges are a rough guide for text-embedding-3-small, NOT a rule:
#   - Scores are only meaningful RELATIVE to each other: "A is closer to the question than B".
#   - There is no universal threshold. 0.35 can be the best match in one collection and noise in another.
#   - Other models give other ranges. Never compare scores from two different models.
#
# So we don't ask "is the score above X?". We ask "which texts score HIGHEST?" (section 8).


# ============================================================
# 7. Many texts in one request
# ============================================================

texts = [
    "Tuples are immutable",
    "The wifi password is on the fridge",
    "Pasta with tomato sauce takes 20 minutes",
    "Lists can be changed after they are created",
    "The invoice for March was paid twice",
]
response = client.embeddings.create(model=EMBED_MODEL, input=texts)      # input can be a list[str]
vectors = [item.embedding for item in response.data]

print(len(vectors))                    # 5      one vector per text, in the SAME order as the input
print(response.data[2].index)          # 2      .index says which input text this vector belongs to
print(response.usage.prompt_tokens)    # e.g. 37

# One request with 5 texts instead of 5 requests: faster, and fewer chances to hit a rate limit.
# One request can carry up to 2,048 texts.
#
# usage has only prompt_tokens and total_tokens (always equal here). There are no output tokens,
# because nothing is generated. "prompt_tokens" is simply the older name for "input_tokens".


# ============================================================
# 8. Semantic search: rank the texts by similarity to a question
# ============================================================

def search(query: str, texts: list[str], vectors: list[Vector], k: int = 3) -> list[tuple[float, str]]:
    query_vector = embed(query)                                    # 1. embed the question
    scored = [(cosine_similarity(query_vector, v), t)              # 2. score every text
              for t, v in zip(texts, vectors, strict=True)]
    # 3. sort by score, best first. key= tells sorted() WHAT to compare: here the first item of
    #    each pair. (lambda: a small function without a name, as in Lesson 21's retry.)
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:k]                                              # 4. keep the best k


for score, text in search("What can I cook tonight?", texts, vectors):
    print(f"{score:.3f}  {text}")
# e.g.
# 0.352  Pasta with tomato sauce takes 20 minutes
# 0.118  The invoice for March was paid twice
# 0.094  Lists can be changed after they are created

# This is the "R" in RAG: Retrieval. The texts were embedded ONCE (section 7).
# Each question costs one tiny embedding call plus some arithmetic on your own machine.
# The model that ANSWERS the question has not been involved at all yet. That part comes later in Phase 4.


# ============================================================
# 9. It works across languages
# ============================================================

for score, text in search("Каква е паролата за интернет?", texts, vectors, k=1):
    print(f"{score:.3f}  {text}")
# e.g. 0.402  The wifi password is on the fridge

# The question is Bulgarian, the note is English, and no word matches.
# The model places texts by meaning, and the meaning is the same in both languages.


# ============================================================
# 10. OpenAI's vectors already have length 1
# ============================================================

print(round(norm(tuples_note), 6))                             # 1.0
print(round(dot(tuples_note, related), 3))                     # e.g. 0.41   the same number as in section 5

# When both lengths are 1, dividing by them changes nothing: cosine similarity == dot product.
# Many libraries use the plain dot product for that reason (it's faster).
# We keep cosine_similarity: it is also correct for vectors that are NOT length 1.


# ============================================================
# 11. Cost, limits and the dimensions parameter
# ============================================================

# text-embedding-3-small   1536 numbers   $0.02 per 1M tokens    <- this course
# text-embedding-3-large   3072 numbers   $0.13 per 1M tokens    slightly better, 6.5x the price
# (gpt-4.1-mini input, for comparison:    $0.40 per 1M tokens)
#
# A 300-page book is roughly 150,000 tokens: embedding ALL of it costs about $0.003.
#
# Limits:
#   - One text can be at most about 8,000 tokens. Longer documents must be split first (the next lesson).
#   - An empty string is rejected:
# _ = client.embeddings.create(model=EMBED_MODEL, input="")    # ❌ BadRequestError (400)

# dimensions= asks for shorter vectors. They take less space and compare faster, and lose a little quality.
short = client.embeddings.create(model=EMBED_MODEL, input="Tuples are immutable", dimensions=256)
print(len(short.data[0].embedding))                            # 256

# ❗ Only vectors from the SAME model with the SAME dimensions can be compared.
#    A 256-number vector and a 1536-number vector: dot() raises ValueError (strict=True).
#    Two models with the same size: no error, but the scores are meaningless. That one is on you.


# ============================================================
# 12. Never embed the same text twice
# ============================================================

# The same text gives (practically) the same vector every time. So keep what you already paid for:
cache: dict[str, Vector] = {}


def embed_cached(text: str) -> Vector:
    if text not in cache:
        cache[text] = embed(text)       # the only line that costs money
    return cache[text]


first = embed_cached("Tuples are immutable")       # API call
second = embed_cached("Tuples are immutable")      # from the dict, free and instant
print(first is second)                             # True   the very same list object
print(len(cache))                                  # 1

# A dict is gone when the program ends. Real systems save texts + vectors to disk or to a
# vector database, and embed only what is new. Exercise B saves them to a JSON file.


# ============================================================
# 13. What embeddings can't do
# ============================================================

# - "Similar" is not "correct". The best match is only the LEAST BAD text you have.
#   If no note answers the question, search still returns k results.
# - They capture topic and meaning well, exact details badly: "invoice 1041" and "invoice 1042"
#   are nearly the same vector. Keyword search is better at exact ids and names.
# - Negation is weak: "The export works" and "The export does not work" score as very similar.
# - A long text about five topics gets ONE vector that is a blur of all five.
#   That is why documents are split into small pieces before embedding (the next lesson).
#
# The pipeline you are building in Phase 4:
#   split documents -> embed the pieces ONCE -> embed the question -> find the closest pieces
#   -> put them in the prompt -> the model answers from them
