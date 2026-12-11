# Lesson 24: Chunking - splitting documents into pieces you can search
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 1 small REAL API call (section 9) with text-embedding-3-small.
#    Everything else is plain Python and costs nothing.

import math
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent / "docs"
EMBED_MODEL = "text-embedding-3-small"


# ============================================================
# 1. Why split documents at all?
# ============================================================

# In Lesson 23 you searched single sentences. Real documents are pages long.
# You could embed a whole document as ONE vector, but that goes wrong in three ways:
#
#   1. Blurry meaning.  One vector for a page about wifi, holidays, expenses and the kitchen
#                       is "a bit about everything". A question about meals matches it only weakly.
#   2. Wrong size answer. Search would return "the whole handbook" when you only need one paragraph.
#                       Later in Phase 4 the found text goes INTO the prompt for the model:
#                       sending whole documents costs tokens and buries the useful sentence.
#   3. Hard limits.     An embedding input can be at most about 8,000 tokens. Long PDFs are bigger.
#
# The fix: cut each document into CHUNKS (pieces of a few sentences), and embed every chunk.
# Search then finds the one chunk that answers the question.
#
# This lesson is about HOW to cut. Bad cuts = bad search, no matter how good the model is.


# ============================================================
# 2. Loading the documents from files
# ============================================================

# The folder docs/ next to this file holds three small text files.

handbook = (DOCS_DIR / "handbook.txt").read_text(encoding="utf-8")
print(len(handbook))                 # 1250     characters
print(repr(handbook[:40]))           # 'Office Handbook\n\nOffice hours are 9:00 t'
# repr() shows the string WITH its invisible characters: \n\n is the blank line after the title.
# Remember that "\n\n" - section 6 uses it to find paragraphs.

# What are these names?
#
#   Path.glob(pattern)   A method of Path (pathlib, Lesson 10). It finds the files in a folder whose
#                        names match a pattern. "*" means "any characters", so "*.txt" = every .txt file.
#                        It returns an ITERATOR of Path objects (you loop over it, like range()),
#                        in NO guaranteed order - that's why we wrap it in sorted().
#   sorted(...)          Built-in (Lesson 4). Paths sort by name, so the order is the same on every run.
#   p.name               The file name without the folder: Path("docs/handbook.txt").name -> "handbook.txt"
#
# Java comparison: Files.newDirectoryStream(dir, "*.txt") plus a sort.

for path in sorted(DOCS_DIR.glob("*.txt")):
    print(path.name)
# handbook.txt
# python_notes.txt
# recipes.txt


# ============================================================
# 3. The simplest cut: fixed number of characters
# ============================================================

text = "Tuples cannot change. Lists can change."

size = 12
pieces = [text[i:i + size] for i in range(0, len(text), size)]
print(pieces)
# ['Tuples canno', 't change. Li', 'sts can chan', 'ge.']

# range(0, len(text), size) gives the start positions 0, 12, 24, 36.
# text[i:i + size] takes 12 characters from each start (slicing never crashes past the end).
#
# It works, but look at the cuts: "canno|t", "Li|sts", "chan|ge". Words are broken in half,
# and a sentence is spread over two chunks. Neither chunk alone "means" the full sentence.


# ============================================================
# 4. Overlap: let neighbouring chunks share a little text
# ============================================================

# If an important sentence lands on a cut, half of it is in one chunk and half in the next.
# OVERLAP repeats the end of each chunk at the start of the next one, so a sentence near a cut
# appears complete in at least one of them more often.

size = 12
overlap = 4
step = size - overlap                # 8: each new chunk starts 8 characters after the last one
pieces = [text[i:i + size] for i in range(0, len(text), step)]
print(pieces)
# ['Tuples canno', 'annot change', 'ange. Lists ', 'sts can chan', 'change.']

# Every chunk now starts with the last 4 characters of the one before it.
#
# Two problems with this quick version, both fixed in Exercise A:
#   - Leftover chunks. With other lengths the last chunk can be fully inside the one before it:

print(["abcdefghij"[i:i + 4] for i in range(0, 10, 2)])
# ['abcd', 'cdef', 'efgh', 'ghij', 'ij']        'ij' is already inside 'ghij' - a useless chunk.
#     A better loop STOPS as soon as a chunk reaches the end of the text.
#   - overlap >= size would give step <= 0, and range() with step 0 crashes:
# range(0, 10, 0)                    # ❌ ValueError: range() arg 3 must not be zero
#
# Overlap costs something: the shared text is embedded (and paid for) twice.
# A common choice is an overlap of 10-20% of the chunk size.


# ============================================================
# 5. Cutting by words instead of characters
# ============================================================

words = text.split()                 # split() with no argument: on ANY whitespace, empty pieces dropped
print(words)                         # ['Tuples', 'cannot', 'change.', 'Lists', 'can', 'change.']

max_words = 4
pieces = [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]
print(pieces)                        # ['Tuples cannot change. Lists', 'can change.']

# No more broken words. " ".join(list) glues the words back with one space (Lesson 2).
# Note: newlines and double spaces inside the chunk become single spaces - fine for search.
#
# Why words? Models count TOKENS, not characters. A rough rule for English:
#   1 token ≈ 4 characters ≈ 0.75 words
# math.ceil(x) (module math, Lesson 23) rounds UP to a whole number: 2.1 -> 3. Good for estimates,
# because "a bit more than 2 tokens" is still 3 tokens on the bill.

print(math.ceil(len(handbook) / 4))  # 313      rough token estimate for the whole handbook


# ============================================================
# 6. Respect the structure: paragraphs
# ============================================================

# People already split their texts into units of meaning: PARAGRAPHS, separated by a blank line.
# A blank line in a string is two newlines in a row: "\n\n".

paragraphs = [p.strip() for p in handbook.split("\n\n") if p.strip()]
print(len(paragraphs))               # 7
print(paragraphs[2])
# The guest wifi is called OfficeGuest. The password is printed on the card at the reception desk ...

# .strip() removes spaces and newlines at both ends, and "if p.strip()" drops empty pieces
# (for example when there are three newlines in a row, or a trailing newline at the end).
#
# A paragraph usually talks about ONE thing, so it is a much better chunk than "120 characters".


# ============================================================
# 7. Packing small paragraphs together
# ============================================================

# Paragraphs are uneven: the handbook's title "Office Handbook" is only 15 characters,
# the expenses paragraph is 375. A 15-character chunk carries almost no meaning on its own.
# The usual approach is GREEDY PACKING: keep adding paragraphs to the current chunk
# while it stays under a size limit; when the next one would not fit, start a new chunk.

max_chars = 400
chunks: list[str] = []
current = ""
for paragraph in paragraphs:
    if not current:
        current = paragraph                          # first paragraph of a new chunk
    elif len(current) + 2 + len(paragraph) <= max_chars:
        current += "\n\n" + paragraph                # still fits (2 = the "\n\n" between them)
    else:
        chunks.append(current)                       # full: close it and start a new one
        current = paragraph
if current:
    chunks.append(current)                           # don't forget the last chunk

print([len(c) for c in chunks])      # [324, 188, 375, 356]

# 7 paragraphs became 4 chunks. The title (15 characters) now travels together with the first two
# paragraphs instead of being a useless chunk on its own. The 188 is the holidays paragraph:
# it couldn't join the next one, because 188 + 2 + 375 is more than 400.
#
# Missing piece: what if ONE paragraph is longer than max_chars? Here none is (375 < 400),
# but with max_chars = 300 the expenses paragraph would not fit anywhere.
# Exercise A handles that: a too-long paragraph is first cut into word-sized pieces.


# ============================================================
# 8. Remember where each chunk came from
# ============================================================

# A chunk is not just text. Later the answer must say WHERE it came from
# ("according to handbook.txt ..."), so each chunk carries its source and position.
# BaseModel is pydantic's base class (Lesson 20): typed fields, validation, JSON for free.


class Chunk(BaseModel):
    source: str          # the file it came from, e.g. "handbook.txt"
    index: int           # its position in that file: 0, 1, 2, ...
    text: str


handbook_chunks = [Chunk(source="handbook.txt", index=i, text=t) for i, t in enumerate(chunks)]
print(handbook_chunks[1].source, handbook_chunks[1].index)      # handbook.txt 1
print(handbook_chunks[1].text[:40])                             # Every employee has 25 days of paid holid

# Java comparison: a record Chunk(String source, int index, String text).
# (source, index) is a unique id for a chunk, like a primary key.


# ============================================================
# 9. Proof: chunks match questions better than whole documents
# ============================================================

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)

question = "How much can I spend on food when I travel for work?"

# ONE request: the question, the whole handbook, and each paragraph (Lesson 23, section 7).
inputs = [question, handbook, *paragraphs]
response = client.embeddings.create(model=EMBED_MODEL, input=inputs)
vectors = [item.embedding for item in response.data]

# *paragraphs inside a list "unpacks" the list: [a, b, *[c, d]] == [a, b, c, d].
# Same idea as Java's varargs, but you can use it anywhere you build a list.


def dot(a: list[float], b: list[float]) -> float:
    # OpenAI vectors have length 1, so dot = cosine similarity (Lesson 23, section 10)
    return sum(x * y for x, y in zip(a, b, strict=True))


question_vector = vectors[0]
whole_score = dot(question_vector, vectors[1])
paragraph_scores = [dot(question_vector, v) for v in vectors[2:]]
best = max(range(len(paragraphs)), key=lambda i: paragraph_scores[i])

print(f"whole handbook:  {whole_score:.3f}")
print(f"best paragraph:  {paragraph_scores[best]:.3f}  {paragraphs[best][:50]}")
print(f"tokens used:     {response.usage.prompt_tokens}")
# The best paragraph should be the expenses one (meals, 25 euros per day), and it should score
# clearly higher than the whole handbook. That paragraph is exactly the text you would want to
# show the model - the whole handbook would be mostly noise.
#
# max(..., key=...) works like sort(key=...) from Exercise A of Lesson 23: it compares
# the RESULT of the key function, but returns the item itself (here: the index i).


# ============================================================
# 10. How big should a chunk be?
# ============================================================

# There is no perfect size. It's a trade-off:
#
#   Too small (one sentence)       Precise, but loses context: "It is closed on Mondays." - WHAT is?
#                                  Many more chunks = more vectors to store and compare.
#   Too large (several pages)      Blurry vectors (section 1), and costly to put in the prompt later.
#   In between                     Real projects usually start around 200-500 tokens
#                                  (roughly 800-2000 characters) with 10-20% overlap, then TEST.
#
# Our documents are tiny, so the exercises use 300 characters.
# "Then test" is the important part: try real questions and look at what comes back.


# ============================================================
# 11. What can still go wrong
# ============================================================

# - A cut in the middle of a sentence or a list loses meaning on both sides (overlap helps).
# - A heading separated from its text: "Holidays" in one chunk, the rules in the next.
#   Packing (section 7) keeps short headings together with what follows.
# - Tiny leftovers: the last few words of a long paragraph can become a chunk of their own.
# - Tables and code blocks break badly when cut by size.
# - PDFs, Word files and web pages must first be turned into plain text - a topic of its own.
#
# None of these are fully solved by any library. Good chunking = sensible rules + checking results.
