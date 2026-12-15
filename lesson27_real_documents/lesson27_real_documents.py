# Lesson 27: Real documents - PDFs, page numbers and citing sources
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 3 small REAL API calls (2 embedding, 1 chat): well under one cent.
#
# Install first, from the project folder:
#   .venv\Scripts\python.exe -m pip install pypdf

from pathlib import Path

from dotenv import load_dotenv
from lesson23_exercise_b_search import embed_texts
from lesson24_exercise_b_doc_search import Chunk, make_chunks, preview, search
from lesson25_exercise_a_prompt import build_prompt
from openai import OpenAI
from pypdf import PdfReader

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent / "docs"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. Real documents are rarely .txt files
# ============================================================

# Company knowledge lives in PDFs, Word files and web pages. The docs/ folder next to this file has:
#
#   travel_policy.pdf      2 pages
#   coffee_machine.pdf     3 pages
#   scanned_receipt.pdf    1 page that is only a picture, no text
#   python_notes.txt       the file from Lesson 24
#
# The rest of your pipeline (chunk, embed, store, search, answer) doesn't care where text comes from.
# Only the first step changes: getting plain text out of the file.


# ============================================================
# 2. A PDF is not a text file
# ============================================================

# Open a PDF in a text editor and you see no sentences. A PDF describes a PAGE:
# "draw these letters, in this font, at these x/y positions". A program that wants the text back
# has to collect the letters and guess where lines and words are. That guessing is not perfect,
# as you'll see in section 4.


# ============================================================
# 3. Reading a PDF with pypdf
# ============================================================

reader = PdfReader(DOCS_DIR / "travel_policy.pdf")
print(len(reader.pages))                         # 2

first_page = reader.pages[0]
print(repr(first_page.extract_text()[:40]))      # 'Travel Policy\n1. Booking\nAll work trips '

# What are these names?
#
#   PdfReader           A class from the pypdf package (installed above). It opens a PDF file.
#                       Give it a path (str or Path).
#   reader.pages        All the pages, in order. Works like a list: len(), [0], for page in ...
#   extract_text()      A method of one page. Returns that page's text as ONE str ("" if none).
#
# The shape of what you get:
#
#   reader                           PdfReader
#   reader.pages                     list-like of pages            -> [page 1, page 2]
#   reader.pages[0]                  one page (class PageObject)
#   reader.pages[0].extract_text()   str                           -> "Travel Policy\n1. Booking\n..."
#   reader.metadata                  info about the file, or None  -> reader.metadata.title == "Travel Policy"
#
# Java comparison: like Apache PDFBox's PDDocument + PDFTextStripper.

# reader = PdfReader(DOCS_DIR / "missing.pdf")   # ❌ FileNotFoundError, like open() (Lesson 10)


# ============================================================
# 4. What the extracted text looks like
# ============================================================

print(repr(reader.pages[1].extract_text()))
# '2. Expenses\nMeals are paid back up to 25 euros per day. Alcohol is never reim-\nbursed. Keep every
#  receipt and upload it to the expenses app within\n30 days after the trip.\nTaxis are ...'

# repr() (Lesson 24, section 2) shows the hidden characters. Three problems compared with the .txt files:
#
#   1. "\n" after EVERY line of the page, even in the middle of a sentence.
#   2. Words split at the end of a line keep their hyphen: "reim-\nbursed".
#   3. The blank lines between paragraphs are gone. A PDF has no "paragraphs", only lines at positions,
#      so your split_paragraphs (Lesson 24 A) finds just one big paragraph per page.
#
# Problem 2 matters for search: "reim-" and "bursed" are not the word "reimbursed".


# ============================================================
# 5. Cleaning the text
# ============================================================

raw = reader.pages[1].extract_text()
text = raw.replace("-\n", "")             # glue split words back together: "reim-\nbursed" -> "reimbursed"
text = " ".join(text.split())             # split() on ANY whitespace, join with single spaces (Lesson 2)
print(text[:90])                          # 2. Expenses Meals are paid back up to 25 euros per day. Alcohol is never

# Now each page is one clean line of text. chunk_text (Lesson 24 A) then packs its words into chunks.
#
# ❗ The "-\n" rule is a guess: "well-\nknown" also becomes "wellknown". Real cleaning code is always
#    a set of guesses that fit YOUR documents. Print the cleaned text and check it.


# ============================================================
# 6. Pages without text: scanned PDFs
# ============================================================

scanned = PdfReader(DOCS_DIR / "scanned_receipt.pdf")
print(repr(scanned.pages[0].extract_text()))     # ''

# A scanned PDF is a PICTURE of paper. There are no letters to extract, so you get "".
# Getting text out of a picture is called OCR (Optical Character Recognition). That needs other
# tools (for example Tesseract, or sending the image to a vision model) and is not in this course.
#
# What you SHOULD do: skip empty pages, and WARN about PDFs with no text at all.
# Otherwise you silently search a document that isn't there.


# ============================================================
# 7. Page numbers
# ============================================================

# People count pages from 1, Python counts from 0. enumerate(..., start=1) (Lesson 5) gives both:

for number, page in enumerate(reader.pages, start=1):
    print(number, repr(page.extract_text()[:20]))
# 1 'Travel Policy\n1. Book'
# 2 '2. Expenses\nMeals ar'


# ============================================================
# 8. Many file types in one folder
# ============================================================

for path in sorted(DOCS_DIR.iterdir()):
    print(path.name, path.suffix)
# coffee_machine.pdf .pdf
# python_notes.txt .txt
# scanned_receipt.pdf .pdf
# travel_policy.pdf .pdf

# New names:
#   path.iterdir()   Every file and folder inside a folder (pathlib). Like glob("*"), in no fixed order,
#                    so sort it (glob is from Lesson 24).
#   path.suffix      The file extension WITH the dot: ".pdf". Use .suffix.lower() so ".PDF" works too.
#
# Then pick the right reader per type with if / elif (Lesson 3). Unknown types are skipped.


# ============================================================
# 9. The page goes into the source label
# ============================================================

# Make one "section" per PDF page, and put the page into its name:

sections: list[tuple[str, str]] = []
for number, page in enumerate(reader.pages, start=1):
    page_text = " ".join(page.extract_text().replace("-\n", "").split())
    if page_text:
        sections.append((f"travel_policy.pdf (page {number})", page_text))

chunks: list[Chunk] = []
for label, page_text in sections:
    chunks.extend(make_chunks(label, page_text, 300))     # yours, Lesson 24 B
print([(chunk.source, chunk.index) for chunk in chunks])
# [('travel_policy.pdf (page 1)', 0), ('travel_policy.pdf (page 1)', 1),
#  ('travel_policy.pdf (page 2)', 0), ('travel_policy.pdf (page 2)', 1)]

# Why the label? Everything after this already uses chunk.source: your ChunkStore ids, unique_sources,
# the "Sources:" line. So "Sources: travel_policy.pdf (page 2)" works without changing any of it.
#
# The price: where={"source": "travel_policy.pdf"} (Lesson 26) no longer matches, because the source
# now includes the page. If you need both, store "file" and "page" as SEPARATE metadata fields.


# ============================================================
# 10. Citing sources inside the answer
# ============================================================

question = "Can I take a taxi from the airport at 18:00?"
vectors, _tokens = embed_texts(client, [chunk.text for chunk in chunks])          # yours, Lesson 23
results = search(client, question, chunks, vectors, 2)                            # yours, Lesson 24
for score, chunk in results:
    print(f"{score:.3f}  {chunk.source} #{chunk.index}  {preview(chunk.text)}")

CITING_RULES = """Answer using only the text inside the <context> tags.
After each sentence, name its source in square brackets, exactly as it is written
in the context, for example [travel_policy.pdf (page 2) #0].
If the context does not contain the answer, reply with exactly: I don't know based on the documents."""

response = client.responses.create(
    model=MODEL,
    instructions=CITING_RULES,
    input=build_prompt(question, results),               # yours, Lesson 25 A: labels every chunk
    temperature=0,
    max_output_tokens=200,
)
print(response.output_text)
# No. Taxis are paid back only after 22:00 or when you carry heavy equipment [travel_policy.pdf (page 2) #1].

# Two kinds of citation:
#
#   Your program lists the chunks it SENT   always correct, but says "these were given", not "used"
#   The model cites inside the answer        shows WHICH sentence came from where, but the model can
#                                            get it wrong or invent a label. Check it if it matters:
#                                            is every [label] one of the chunks you actually sent?


# ============================================================
# 11. Keeping the store in sync with the folder
# ============================================================

# Your Lesson 26 store only ever ADDS missing chunks. With real folders, files also change:
#
#   New file             missing() finds its chunks, they get embedded          handled
#   Deleted file         its chunks stay in the store and still show up         -> remove them (Exercise B)
#   Fewer chunks         e.g. page 3 was deleted: its ids are left over        -> same fix
#   Edited text          same ids, so missing() says "already stored" and the OLD text stays.
#                        The usual fix is an id that includes a fingerprint (hash) of the text,
#                        so changed text gets a new id. Not needed for this course.


# ============================================================
# 12. Other formats you will meet
# ============================================================

#   .docx (Word)    the python-docx package: paragraphs come out as a list, much cleaner than PDF
#   .html (web)     the beautifulsoup4 package: removes the tags, keeps the text
#   .md, .csv       plain text: read_text() works, maybe split by headings or rows
#
# Same idea each time: one function per file type that returns plain text (and where it came from).
