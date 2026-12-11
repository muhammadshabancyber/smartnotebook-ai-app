"""File validation, text extraction (PDF / DOCX / TXT) and chunking."""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import PurePath

from . import config


class DocumentError(Exception):
    """Raised for invalid, unsupported or unreadable files (message is user-facing)."""


@dataclass
class PageText:
    page: int | None  # 1-based page number for PDFs, None for DOCX/TXT
    text: str


@dataclass
class ProcessedDocument:
    filename: str
    file_type: str
    num_pages: int | None
    num_chars: int
    content_hash: str
    chunks: list[dict] = field(default_factory=list)


# ---------------------------------------------------------------- validation
def sanitize_filename(name: str) -> str:
    """Strip any path components and unsafe characters from an uploaded filename."""
    base = PurePath(str(name).replace("\\", "/")).name
    base = re.sub(r"[^\w.\- ()\[\]]+", "_", base).strip(" .")
    return (base or "document")[:120]


def validate_file(filename: str, data: bytes) -> str:
    """Validate extension, size and file signature. Returns the extension (e.g. '.pdf')."""
    ext = PurePath(filename).suffix.lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(e.upper().lstrip(".") for e in config.ALLOWED_EXTENSIONS))
        raise DocumentError(f"'{filename}' is not a supported file type. Allowed: {allowed}.")
    if not data:
        raise DocumentError(f"'{filename}' is empty.")
    size_mb = len(data) / (1024 * 1024)
    if size_mb > config.MAX_FILE_SIZE_MB:
        raise DocumentError(
            f"'{filename}' is {size_mb:.1f} MB; the limit is {config.MAX_FILE_SIZE_MB} MB."
        )
    if ext == ".pdf" and not data[:1024].lstrip().startswith(b"%PDF"):
        raise DocumentError(f"'{filename}' does not look like a valid PDF file.")
    if ext == ".docx":
        if not data.startswith(b"PK"):
            raise DocumentError(f"'{filename}' does not look like a valid Word (.docx) file.")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise DocumentError(f"'{filename}' is not a valid Word (.docx) document.")
        except zipfile.BadZipFile as exc:
            raise DocumentError(f"'{filename}' is a corrupted Word (.docx) file.") from exc
    if ext == ".txt" and data[:4096].count(b"\x00") > 0:
        raise DocumentError(f"'{filename}' appears to be a binary file, not plain text.")
    return ext


# ---------------------------------------------------------------- extraction
def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(data: bytes) -> list[PageText]:
    import pymupdf

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise DocumentError("The PDF could not be opened; it may be corrupted.") from exc
    try:
        if doc.needs_pass:
            raise DocumentError("The PDF is password-protected. Please upload an unlocked copy.")
        pages = []
        for i, page in enumerate(doc, start=1):
            text = clean_text(page.get_text("text") or "")
            if text:
                pages.append(PageText(page=i, text=text))
        return pages
    finally:
        doc.close()


def extract_docx(data: bytes) -> list[PageText]:
    import docx

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:
        raise DocumentError("The Word document could not be read; it may be corrupted.") from exc
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                value = cell.text.strip()
                if value and value not in cells:  # merged cells repeat their text
                    cells.append(value)
            if cells:
                parts.append(" | ".join(cells))
    text = clean_text("\n\n".join(parts))
    return [PageText(page=None, text=text)] if text else []


def extract_txt(data: bytes) -> list[PageText]:
    for encoding in ("utf-8-sig", "utf-16") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = data.decode("latin-1")
    text = clean_text(text)
    return [PageText(page=None, text=text)] if text else []


# ---------------------------------------------------------------- chunking
_SEPARATORS = ("\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ")


def split_text(text: str, size: int = config.CHUNK_SIZE, overlap: int = config.CHUNK_OVERLAP) -> list[str]:
    """Split text into ~size character chunks with overlap, preferring natural boundaries."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + size, n)
        if end < n:
            window_start = start + int(size * 0.6)
            for sep in _SEPARATORS:
                idx = text.rfind(sep, window_start, end)
                if idx != -1:
                    end = idx + len(sep)
                    break
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        new_start = max(end - overlap, start + 1)
        space = text.find(" ", new_start, end)
        if space != -1 and space - new_start < 40:
            new_start = space + 1
        start = new_start
    return chunks


def chunk_pages(pages: list[PageText], size: int = config.CHUNK_SIZE, overlap: int = config.CHUNK_OVERLAP) -> list[dict]:
    chunks = []
    for page in pages:
        for piece in split_text(page.text, size, overlap):
            chunks.append({"chunk_index": len(chunks), "page": page.page, "text": piece})
    return chunks


# ---------------------------------------------------------------- pipeline
_EXTRACTORS = {".pdf": extract_pdf, ".docx": extract_docx, ".txt": extract_txt}


def process_file(filename: str, data: bytes) -> ProcessedDocument:
    """Validate, extract and chunk an uploaded file."""
    filename = sanitize_filename(filename)
    ext = validate_file(filename, data)
    pages = _EXTRACTORS[ext](data)
    if not pages:
        hint = (
            " It may be a scanned/image-only PDF; text-based PDFs are required."
            if ext == ".pdf"
            else ""
        )
        raise DocumentError(f"No readable text was found in '{filename}'.{hint}")
    num_pages = None
    if ext == ".pdf":
        import pymupdf

        with pymupdf.open(stream=data, filetype="pdf") as doc:
            num_pages = doc.page_count
    chunks = chunk_pages(pages)
    return ProcessedDocument(
        filename=filename,
        file_type=ext.lstrip("."),
        num_pages=num_pages,
        num_chars=sum(len(p.text) for p in pages),
        content_hash=hashlib.sha256(data).hexdigest(),
        chunks=chunks,
    )
