"""PDF -> chunks that remember which page they came from."""
from io import BytesIO

from pypdf import PdfReader


def read_pages(data: bytes) -> list[tuple[int, str]]:
    reader = PdfReader(BytesIO(data))
    # Postgres rejects NUL characters, which some PDFs contain.
    return [(n, (page.extract_text() or "").replace("\x00", "").strip())
            for n, page in enumerate(reader.pages, start=1)]


def chunk_pages(pages, size=1200, overlap=200) -> list[tuple[int, str]]:
    """Split each page on its own, so every chunk has exactly one page number."""
    chunks = []
    for page, text in pages:
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                # Prefer to cut at a line break or space in the second half.
                cut = max(text.rfind("\n", start + size // 2, end),
                          text.rfind(" ", start + size // 2, end))
                end = cut if cut != -1 else end
            chunks.append((page, text[start:end].strip()))
            if end == len(text):
                break
            start = end - overlap
    return chunks
