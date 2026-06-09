"""
Module 2 — Retriever (the "R" in RAG).

Given a query string, return the most relevant knowledge-base chunks.
Works with whichever backend ingest.py produced (FAISS or TF-IDF).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import config
from src.ingest import VectorStore, Chunk


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float


class Retriever:
    def __init__(self, store: VectorStore):
        self.store = store
        self._embed_model = None  # lazily loaded for FAISS

    def _embed_query(self, query: str):
        import numpy as np
        from sentence_transformers import SentenceTransformer
        if self._embed_model is None:
            self._embed_model = SentenceTransformer(
                self.store.payload["model_name"])
        vec = self._embed_model.encode([query], normalize_embeddings=True)
        return np.asarray(vec, dtype="float32")

    def retrieve(self, query: str, top_k: int | None = None
                 ) -> List[RetrievedChunk]:
        top_k = top_k or config.RAG.top_k
        if self.store.backend == "faiss":
            qv = self._embed_query(query)
            scores, idxs = self.store.payload["index"].search(qv, top_k)
            results = []
            for score, idx in zip(scores[0], idxs[0]):
                if idx < 0:
                    continue
                results.append(RetrievedChunk(self.store.chunks[idx], float(score)))
            return results

        # TF-IDF fallback
        from sklearn.metrics.pairwise import cosine_similarity
        vec = self.store.payload["vectorizer"]
        matrix = self.store.payload["matrix"]
        qv = vec.transform([query])
        sims = cosine_similarity(qv, matrix)[0]
        ranked = sims.argsort()[::-1][:top_k]
        return [RetrievedChunk(self.store.chunks[i], float(sims[i]))
                for i in ranked if sims[i] > 0]

    def context_block(self, query: str, top_k: int | None = None) -> str:
        """Formatted, citation-tagged context to drop into an LLM prompt."""
        hits = self.retrieve(query, top_k)
        if not hits:
            return "(no relevant knowledge-base passages found)"
        lines = []
        for h in hits:
            lines.append(f"[KB p.{h.chunk.page}] {h.chunk.text}")
        return "\n\n".join(lines)


if __name__ == "__main__":
    from src.ingest import ingest
    r = Retriever(ingest())
    for h in r.retrieve("equivalence partitioning and boundary value analysis"):
        print(f"p.{h.chunk.page}  score={h.score:.3f}  {h.chunk.text[:90]}...")
