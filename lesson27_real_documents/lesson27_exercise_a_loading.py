from pathlib import Path

from lesson24_exercise_b_doc_search import Chunk, make_chunks, OVERLAP_WORDS
from pypdf import PdfReader


def clean_text(text: str) -> str:
    return " ".join(text.replace("-\n", "").split())


def read_pdf_pages(path: Path) -> list[str]:
    reader = PdfReader(path)
    return [page.extract_text() for page in reader.pages]


def load_folder(folder: Path) -> list[tuple[str, str]]:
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
    return [file.name for file in sorted(folder.iterdir())
        if file.suffix.lower() == ".pdf"
        and not any(page.strip() for page in read_pdf_pages(file))]


def make_doc_chunks(sections: list[tuple[str, str]], max_chars: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        chunks.extend(make_chunks(section[0], section[1], max_chars, OVERLAP_WORDS))
    return chunks
