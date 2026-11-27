"""Text and metadata extraction service for forensic evidence files."""

from __future__ import annotations

import csv
import io
import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict

logger = logging.getLogger(__name__)


def extract_text_from_txt(data: bytes) -> str:
    """Decode plain text bytes using UTF-8 with Latin-1 fallback."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1", errors="replace")


def extract_text_from_csv(data: bytes) -> str:
    """Convert CSV bytes into readable text lines."""
    text = extract_text_from_txt(data)
    reader = csv.reader(io.StringIO(text))
    rows = [" | ".join(row) for row in reader if row]
    return "\n".join(rows)


def extract_text_from_json(data: bytes) -> str:
    """Pretty-format JSON bytes into readable text."""
    text = extract_text_from_txt(data)
    try:
        parsed = json.loads(text)
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        return text


def extract_text_from_pdf(data: bytes) -> str:
    """Extract text from PDF bytes if pypdf/PyPDF2 is available, else fallback."""
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except ImportError:
        pass
    try:
        from PyPDF2 import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except ImportError:
        logger.warning("No PDF library installed; returning printable ASCII fallback.")
        return "".join(chr(b) if 32 <= b < 127 or b in (10, 13, 9) else " " for b in data[:8192]).strip()
    except Exception as exc:
        logger.warning("PDF extraction error: %s", exc)
        return ""


def extract_text_from_docx(data: bytes) -> str:
    """Extract text from DOCX bytes if python-docx is available."""
    try:
        import docx  # type: ignore

        document = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs if p.text).strip()
    except ImportError:
        logger.warning("python-docx not installed; returning empty text for DOCX.")
        return "[DOCX binary content - python-docx not installed]"
    except Exception as exc:
        logger.warning("DOCX extraction error: %s", exc)
        return ""


def extract_text(file_data: bytes, filename: str, file_type: str = "") -> str:
    """Dispatch text extraction based on filename extension or MIME type."""
    ext = os.path.splitext(filename.lower())[1]

    if ext in {".txt", ".log", ".eml", ".md"} or file_type.startswith("text/plain"):
        return extract_text_from_txt(file_data)
    if ext == ".csv" or "csv" in file_type:
        return extract_text_from_csv(file_data)
    if ext == ".json" or "json" in file_type:
        return extract_text_from_json(file_data)
    if ext == ".pdf" or "pdf" in file_type:
        return extract_text_from_pdf(file_data)
    if ext == ".docx" or "wordprocessingml" in file_type:
        return extract_text_from_docx(file_data)
    if ext in {".jpg", ".jpeg", ".png"} or file_type.startswith("image/"):
        return "[Image file - metadata only]"
    if ext in {".pcap", ".e01", ".dd"}:
        return f"[Forensic binary artifact ({ext}) - metadata and hash preserved]"

    return extract_text_from_txt(file_data[:16384])


def extract_metadata(file_data: bytes, filename: str, file_type: str = "") -> Dict[str, Any]:
    """Extract basic forensic acquisition metadata from an evidence file."""
    ext = os.path.splitext(filename.lower())[1]
    return {
        "filename": filename,
        "extension": ext,
        "file_size_bytes": len(file_data),
        "declared_mime_type": file_type or "application/octet-stream",
        "extraction_timestamp": datetime.now(timezone.utc).isoformat(),
    }
