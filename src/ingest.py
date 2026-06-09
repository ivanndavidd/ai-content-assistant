"""
Module 1 — Ingestion / Knowledge Base loader.

Pipeline:  PDF  ->  extract text (per page)  ->  split into chunks
           ->  embed each chunk  ->  store in a vector index (FAISS).

Chunking keeps an overlap so an idea is not cut in half at a chunk
boundary. Each chunk carries its source page number as metadata, which
lets the rest of the pipeline cite the knowledge base.

Embeddings use a local sentence-transformers model (no API, runs
offline). If that stack is unavailable, we fall back to a lightweight
TF-IDF index so the prototype still runs anywhere.
"""
from __future__ import annotations

import json
import pickle
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

from pypdf import PdfReader

import config


# --------------------------------------------------------------------------
# Data model
# --------------------------------------------------------------------------
@dataclass
class Chunk:
    id: int
    text: str
    page: int          # source page in the KB (for citation)


# --------------------------------------------------------------------------
# Step 1 — extract text from the PDF, page by page
# --------------------------------------------------------------------------
def extract_pages(pdf_path: Path) -> List[str]:
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return pages


# --------------------------------------------------------------------------
# Step 2 — split text into overlapping chunks
# --------------------------------------------------------------------------
def split_pages(pages: List[str], chunk_size: int, overlap: int) -> List[Chunk]:
    chunks: List[Chunk] = []
    cid = 0
    for page_no, text in enumerate(pages, start=1):
        text = " ".join(text.split())          # normalise whitespace
        if not text:
            continue
        start = 0
        step = max(1, chunk_size - overlap)
        while start < len(text):
            piece = text[start:start + chunk_size].strip()
            if len(piece) > 40:                # skip tiny fragments
                chunks.append(Chunk(id=cid, text=piece, page=page_no))
                cid += 1
            start += step
    return chunks


# --------------------------------------------------------------------------
# Step 3+4 — embed chunks and persist a searchable index
# --------------------------------------------------------------------------
class VectorStore:
    """Wraps either a FAISS+embeddings index or a TF-IDF fallback."""

    def __init__(self, chunks: List[Chunk], backend: str, payload):
        self.chunks = chunks
        self.backend = backend       # "faiss" | "tfidf"
        self.payload = payload       # backend-specific data

    # -- build -------------------------------------------------------------
    @classmethod
    def build(cls, chunks: List[Chunk], embed_model: str) -> "VectorStore":
        texts = [c.text for c in chunks]
        try:
            import numpy as np
            import faiss
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(embed_model)
            emb = model.encode(texts, show_progress_bar=True,
                               normalize_embeddings=True)
            emb = np.asarray(emb, dtype="float32")
            index = faiss.IndexFlatIP(emb.shape[1])   # cosine via normalised IP
            index.add(emb)
            return cls(chunks, "faiss", {"index": index, "model_name": embed_model})
        except Exception as e:   # noqa: BLE001 - any missing dep -> fallback
            print(f"[ingest] embedding backend unavailable ({e}); "
                  f"falling back to TF-IDF.")
            from sklearn.feature_extraction.text import TfidfVectorizer
            vec = TfidfVectorizer(stop_words="english")
            matrix = vec.fit_transform(texts)
            return cls(chunks, "tfidf", {"vectorizer": vec, "matrix": matrix})

    # -- persist -----------------------------------------------------------
    def save(self, index_dir: Path) -> None:
        index_dir.mkdir(parents=True, exist_ok=True)
        with open(index_dir / "chunks.json", "w", encoding="utf-8") as f:
            json.dump([asdict(c) for c in self.chunks], f, ensure_ascii=False)
        meta = {"backend": self.backend}
        if self.backend == "faiss":
            import faiss
            faiss.write_index(self.payload["index"], str(index_dir / "faiss.idx"))
            meta["model_name"] = self.payload["model_name"]
        else:
            with open(index_dir / "tfidf.pkl", "wb") as f:
                pickle.dump(self.payload, f)
        with open(index_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f)

    # -- load --------------------------------------------------------------
    @classmethod
    def load(cls, index_dir: Path) -> "VectorStore":
        with open(index_dir / "chunks.json", encoding="utf-8") as f:
            chunks = [Chunk(**c) for c in json.load(f)]
        with open(index_dir / "meta.json", encoding="utf-8") as f:
            meta = json.load(f)
        if meta["backend"] == "faiss":
            import faiss
            index = faiss.read_index(str(index_dir / "faiss.idx"))
            return cls(chunks, "faiss",
                       {"index": index, "model_name": meta["model_name"]})
        with open(index_dir / "tfidf.pkl", "rb") as f:
            payload = pickle.load(f)
        return cls(chunks, "tfidf", payload)


# --------------------------------------------------------------------------
# Public entry point
# --------------------------------------------------------------------------
def ingest(pdf_path: Path = config.KB_PDF, force: bool = False) -> VectorStore:
    """Build (or load cached) the knowledge-base vector store.

    Each document gets its own cached index folder, so selecting a
    different PDF in the UI does not rebuild the others.
    """
    pdf_path = Path(pdf_path)
    index_dir = config.index_dir_for(pdf_path)
    if index_dir.exists() and not force:
        try:
            store = VectorStore.load(index_dir)
            print(f"[ingest] loaded cached index "
                  f"({len(store.chunks)} chunks, backend={store.backend})")
            return store
        except Exception:  # rebuild on any corruption
            pass

    print(f"[ingest] extracting text from {pdf_path.name} ...")
    pages = extract_pages(pdf_path)
    chunks = split_pages(pages, config.RAG.chunk_size, config.RAG.chunk_overlap)
    print(f"[ingest] {len(pages)} pages -> {len(chunks)} chunks")

    store = VectorStore.build(chunks, config.RAG.embed_model)
    store.save(index_dir)
    print(f"[ingest] index built and cached (backend={store.backend})")
    return store


if __name__ == "__main__":
    s = ingest(force=True)
    print(f"Done. {len(s.chunks)} chunks indexed using '{s.backend}' backend.")
