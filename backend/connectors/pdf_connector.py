"""PDF connector — extracts text per page using PyMuPDF. No external API needed."""
import logging
import os

import fitz  # PyMuPDF

logger = logging.getLogger("company_brain.connector.pdf")


def ingest_pdf(file_path: str, source_name: str | None = None,
               department: str = "general", updated: str = "") -> list[dict]:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF not found: {file_path}")

    source_name = source_name or os.path.basename(file_path)
    docs: list[dict] = []

    with fitz.open(file_path) as pdf:
        for i, page in enumerate(pdf):
            text = page.get_text().strip()
            if not text:
                continue
            docs.append({
                "content": text,
                "metadata": {
                    "source": source_name,
                    "platform": "pdf",
                    "page": f"Page {i + 1}",
                    "department": department,
                    "updated": updated or "Uploaded",
                },
            })

    logger.info("Extracted %d page(s) of text from %s", len(docs), source_name)
    return docs
