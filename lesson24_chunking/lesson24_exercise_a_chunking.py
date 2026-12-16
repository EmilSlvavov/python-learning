from math import ceil


def chunk_chars(text: str, size: int, overlap: int = 0) -> list[str]:
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError
    if not text:
        return []
    chunks: list[str] = []
    for i in range(0, len(text), size - overlap):
        chunks.append(text[i:i+size])
        if i + size >= len(text):
            break
    return chunks


def chunk_words(text: str, max_words: int, overlap_words: int = 0) -> list[str]:
    if max_words <= 0 or overlap_words < 0 or overlap_words >= max_words:
        raise ValueError
    if not text:
        return []
    chunks: list[str] = []
    words: list[str] = text.split()
    for i in range(0,len(words), max_words - overlap_words):
        chunks.append(" ".join(words[i: i + max_words]))
        if i + max_words >= len(words):
            break
    return chunks


def split_paragraphs(text: str) -> list[str]:
    """Split text at blank lines, drop empty paragraphs."""
    if not text:
        return []
    return [chunk.strip() for chunk in text.split("\n\n") if chunk.strip()]


def pack(pieces: list[str], max_chars: int, sep: str) -> list[str]:
    """Join small pieces into chunks under max_chars."""
    if max_chars <= 0:
        raise ValueError
    chunked: list[str] = []
    piece: str = ""
    for current in pieces:
        if not current:
            continue
        if not piece:
            piece = current
        elif len(current) + len(sep) + len(piece) <= max_chars:
            piece += sep + current
        else:
            if piece:
                chunked.append(piece)
            piece = current
    if piece:
        chunked.append(piece)
    return chunked


def chunk_text(text: str, max_chars: int, overlap_words: int = 0) -> list[str]:
    """Cut text into chunks under max_chars, splitting by paragraph if possible, by word if paragraph too long."""
    paragrapghed = split_paragraphs(text)
    pieces: list[str] = []
    for paragraph in paragrapghed:
        if len(paragraph) <= max_chars:
            pieces.append(paragraph)
            continue
        pieces.extend(pack(paragraph.split(), max_chars, " "))
    return add_overlap(pack(pieces, max_chars, "\n\n"), overlap_words)


def add_overlap(chunks: list[str], overlap_words: int) -> list[str]:
    """Put last N words of previous chunk into the next one, because mid sentence cuts."""
    if overlap_words < 0:
        raise  ValueError
    if overlap_words == 0:
        return chunks
    overlapped: list[str] = chunks[:1]
    for i,chunk in enumerate(chunks[1:], start=1):
        over = " ".join(chunks[(i-1)].split()[-overlap_words:]) + " " + chunk
        overlapped.append(over)
    return overlapped


def estimate_tokens(text: str) -> int:
    return ceil(len(text) / 4)
