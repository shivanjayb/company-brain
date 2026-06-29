"""Splits raw text into overlapping chunks with metadata carried through."""
import logging

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings

logger = logging.getLogger("company_brain.chunker")

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=settings.CHUNK_SIZE * 4,        # ~4 chars per token, char-based splitter
    chunk_overlap=settings.CHUNK_OVERLAP * 4,
    separators=["\n\n", "\n", ". ", " ", ""],
)


def chunk_documents(docs: list[dict]) -> list[dict]:
    """
    docs: [{ "content": str, "metadata": {source, platform, page, department, updated} }]
    returns: list of chunk dicts in the same shape, one per chunk.
    """
    chunks: list[dict] = []
    for doc in docs:
        text = (doc.get("content") or "").strip()
        if not text:
            continue
        for piece in _splitter.split_text(text):
            piece = piece.strip()
            if len(piece) < 20:                 # skip near-empty fragments
                continue
            chunks.append({"content": piece, "metadata": dict(doc["metadata"])})
    logger.info("Chunked %d document(s) into %d chunk(s)", len(docs), len(chunks))
    return chunks
