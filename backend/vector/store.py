"""ChromaDB persistent vector store. Real embeddings via OpenAI, local fallback."""
import logging
import uuid

import chromadb
from chromadb.utils import embedding_functions

from config import settings

logger = logging.getLogger("company_brain.vector")


class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PATH)
        self.embedding_mode, ef = self._embedding_function()
        self.collection = self.client.get_or_create_collection(
            name=settings.COLLECTION_NAME,
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store ready (%s embeddings, %d docs)",
                    self.embedding_mode, self.collection.count())

    def _embedding_function(self):
        if settings.OPENAI_API_KEY:
            return "openai", embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.OPENAI_API_KEY,
                model_name=settings.EMBEDDING_MODEL,
            )
        logger.warning("No OPENAI_API_KEY set — using local MiniLM embeddings")
        return "local-minilm", embedding_functions.DefaultEmbeddingFunction()

    @staticmethod
    def _clean(meta: dict) -> dict:
        # Chroma only accepts str/int/float/bool metadata values
        return {k: (v if isinstance(v, (str, int, float, bool)) else str(v))
                for k, v in meta.items()}

    def add_documents(self, chunks: list[dict]) -> int:
        if not chunks:
            return 0
        ids = [str(uuid.uuid4()) for _ in chunks]
        docs = [c["content"] for c in chunks]
        metas = [self._clean(c["metadata"]) for c in chunks]
        self.collection.add(ids=ids, documents=docs, metadatas=metas)
        logger.info("Added %d chunk(s) to vector store", len(chunks))
        return len(chunks)

    def query(self, text: str, department: str | None = None, k: int = 5) -> list[dict]:
        where = {"department": department} if department else None
        res = self.collection.query(query_texts=[text], n_results=k, where=where)
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        return [
            {"content": d, "metadata": m, "distance": dist}
            for d, m, dist in zip(docs, metas, dists)
        ]

    def count(self) -> int:
        return self.collection.count()


# Module-level singleton
store = VectorStore()
