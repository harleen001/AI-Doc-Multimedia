"""PDF processing service using PyPDF2."""
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def extract_text_from_pdf(pdf_path: str) -> Dict[str, Any]:
    """
    Extract text from a PDF file page by page.
    Returns dict with 'text', 'pages' list, and 'page_count'.
    """
    try:
        import PyPDF2
        pages = []
        full_text = []

        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            page_count = len(reader.pages)

            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages.append({
                    "page_number": i + 1,
                    "text": text.strip(),
                })
                full_text.append(text)

        return {
            "text": "\n\n".join(full_text),
            "pages": pages,
            "page_count": page_count,
        }
    except Exception as e:
        logger.error(f"Failed to extract text from PDF {pdf_path}: {e}")
        raise
