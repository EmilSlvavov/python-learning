from pathlib import Path
from textwrap import dedent

from lesson23_exercise_b_search import EMBED_CLIENT
from lesson24_exercise_b_doc_search import OVERLAP_WORDS, Chunk, make_chunks
from pypdf import PdfReader

CONTEXT_MODEL = "llama3.2:3b"
CONTEXT_RULES = dedent("""\
    You get a page inside <page> tags and chunk inside <chunk> tags.
    Write ONE short sentence saying what the chunk is about and where it sits in the page.
    Reply with that sentence only, nothing else.
""")


def chunk_context(page: str, chunk: str) -> str:
    """Ask local llama for one sentence placing chunk within its page."""
    response = EMBED_CLIENT.responses.create(
        model=CONTEXT_MODEL,
        instructions=CONTEXT_RULES,
        input=f"<page>\n{page}\n</page>\n<chunk>\n{chunk}\n</chunk>",
        max_output_tokens=60,
        temperature=0)
    answer = response.output_text.strip()
    if not answer:
        return ""
    return answer.splitlines()[0]


def add_context(chunks: list[Chunk], sections: list[tuple[str, str]]) -> list[Chunk]:
    """Put context sentence in front of each chunk before embedding."""
    pages = dict(sections)
    changed: list[Chunk] = []
    for chunk in chunks:
        context = chunk_context(pages[chunk.source], chunk.text)
        if not context:
            changed.append(chunk)
        else:
            changed.append(Chunk(
                source=chunk.source,
                index=chunk.index, 
                text=f"{context}\n{chunk.text}"))
    return changed


def clean_text(text: str) -> str:
    """Rejoin hyphen-split words, collapse whitespace."""
    return " ".join(text.replace("-\n", "").split())


def read_pdf_pages(path: Path) -> list[str]:
    """Raw text of each PDF page."""
    reader = PdfReader(path)
    return [page.extract_text() for page in reader.pages]


def load_folder(folder: Path) -> list[tuple[str, str]]:
    """Load each .txt file and PDF page in folder as (source, text)."""
    files: list[tuple[str, str]] = []
    for file in sorted(folder.iterdir()):
        if file.suffix.lower() == ".txt":
            files.append((file.name, file.read_text(encoding="utf-8")))
        elif file.suffix.lower() == ".pdf":
            files.extend(
                [(f"{file.name} (page {n})", clean_text(text)) 
                for n, text in enumerate(read_pdf_pages(file), start=1)
                if clean_text(text)])
    return files


def empty_pdfs(folder: Path) -> list[str]:
    """List PDFs with no text, usually scans needing OCR."""
    return [file.name for file in sorted(folder.iterdir())
        if file.suffix.lower() == ".pdf"
        and not any(page.strip() for page in read_pdf_pages(file))]


def make_doc_chunks(sections: list[tuple[str, str]], max_chars: int) -> list[Chunk]:
    """Cut all sections into chunks with overlap."""
    chunks: list[Chunk] = []
    for section in sections:
        chunks.extend(make_chunks(section[0], section[1], max_chars, OVERLAP_WORDS))
    return chunks
