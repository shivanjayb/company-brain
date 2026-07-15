"""ChromaDB vector store. Uses Chroma's built-in local embedding function
(all-MiniLM-L6-v2 via ONNX) so no embeddings API key is needed.

Two collections:
  documents  — knowledge chunks with rich metadata for cited answers
  decisions  — one entry per decision node, for the Memory Agent
"""
import chromadb

from .config import CHROMA_DIR

_client = None


def _chroma():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return _client


def docs_collection():
    return _chroma().get_or_create_collection(
        name="documents", metadata={"hnsw:space": "cosine"})


def decisions_collection():
    return _chroma().get_or_create_collection(
        name="decisions", metadata={"hnsw:space": "cosine"})


def add_chunks(doc_id: str, chunks: list[str], metadata: dict):
    """Store chunks for one document, replacing any previous version."""
    col = docs_collection()
    existing = col.get(where={"doc_id": doc_id})
    if existing["ids"]:
        col.delete(ids=existing["ids"])
    ids = [f"{doc_id}::{i}" for i in range(len(chunks))]
    metas = [{**metadata, "doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    if ids:
        col.add(ids=ids, documents=chunks, metadatas=metas)
    return len(ids)


def search_docs(query: str, department: str | None = None, n: int = 8):
    col = docs_collection()
    if col.count() == 0:
        return []
    where = None
    if department and department != "General":
        where = {"department": {"$eq": department}}
    res = col.query(query_texts=[query], n_results=min(n, col.count()), where=where)
    hits = _to_hits(res)
    # If department filtering starved the retrieval, fall back to all sources.
    if department and len(hits) < 2:
        res = col.query(query_texts=[query], n_results=min(n, col.count()))
        hits = _to_hits(res)
    return hits


def add_decision(decision_id: str, text: str, metadata: dict):
    decisions_collection().add(ids=[decision_id], documents=[text], metadatas=[metadata])


def search_decisions(query: str, n: int = 3):
    col = decisions_collection()
    if col.count() == 0:
        return []
    res = col.query(query_texts=[query], n_results=min(n, col.count()))
    return _to_hits(res)


def _to_hits(res):
    hits = []
    for i, cid in enumerate(res["ids"][0]):
        distance = res["distances"][0][i]
        hits.append({
            "id": cid,
            "text": res["documents"][0][i],
            "metadata": res["metadatas"][0][i],
            # cosine distance -> similarity in [0, 1]
            "similarity": max(0.0, min(1.0, 1.0 - distance)),
        })
    return hits
