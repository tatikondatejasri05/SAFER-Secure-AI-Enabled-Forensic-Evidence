"""Semantic similarity search service using Sentence-BERT + FAISS (with TF-IDF fallback)."""

from __future__ import annotations

import json
import logging
import os
from typing import Dict, List

import numpy as np

from config import settings

logger = logging.getLogger(__name__)

try:
    import faiss  # type: ignore
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("faiss not installed; using numpy cosine similarity fallback.")

try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    SBERT_AVAILABLE = True
except ImportError:
    SBERT_AVAILABLE = False
    logger.warning("sentence-transformers not installed; using deterministic hash/TF-IDF embedding fallback.")


class SemanticSearchEngine:
    """Semantic search engine backed by Sentence-BERT embeddings and FAISS IndexFlatIP."""

    def __init__(self, index_dir: str | None = None, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.index_dir = index_dir or settings.FAISS_INDEX_PATH
        self.index_file = os.path.join(self.index_dir, "evidence.faiss")
        self.map_file = os.path.join(self.index_dir, "id_map.json")
        self.model_name = model_name
        self.dim = 384
        self._model = None
        self.id_map: List[str] = []
        self.vectors: List[np.ndarray] = []
        self.index = None

        if SBERT_AVAILABLE:
            try:
                self._model = SentenceTransformer(self.model_name)
                self.dim = self._model.get_sentence_embedding_dimension()
            except Exception as exc:
                logger.warning("Could not load SentenceTransformer (%s): %s", self.model_name, exc)
                self._model = None

        self._init_index()
        self.load_index(self.index_dir)

    def _init_index(self) -> None:
        if FAISS_AVAILABLE:
            self.index = faiss.IndexFlatIP(self.dim)

    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate an L2-normalized embedding vector for text."""
        if self._model is not None:
            emb = self._model.encode([text or ""], convert_to_numpy=True)[0].astype("float32")
        else:
            # Deterministic lightweight n-gram projection fallback (384-d) when SBERT is unavailable
            emb = np.zeros(self.dim, dtype="float32")
            tokens = (text or "").lower().split()
            for tok in tokens:
                idx = hash(tok) % self.dim
                emb[idx] += 1.0
        norm = float(np.linalg.norm(emb))
        if norm > 0:
            emb = emb / norm
        return emb

    def add_to_index(self, evidence_id: str, text: str) -> None:
        """Embed text and add/update it in the FAISS index."""
        emb = self.generate_embedding(text)
        if evidence_id in self.id_map:
            # Update existing vector in memory and rebuild index cleanly
            pos = self.id_map.index(evidence_id)
            self.vectors[pos] = emb
            self._rebuild_faiss()
        else:
            self.id_map.append(evidence_id)
            self.vectors.append(emb)
            if FAISS_AVAILABLE and self.index is not None:
                self.index.add(emb.reshape(1, -1))
        self.save_index(self.index_dir)

    def _rebuild_faiss(self) -> None:
        if FAISS_AVAILABLE:
            self._init_index()
            if self.vectors:
                mat = np.vstack(self.vectors).astype("float32")
                self.index.add(mat)

    def search(self, query: str, top_k: int = 10) -> List[Dict[str, object]]:
        """Search indexed evidence by cosine similarity."""
        if not self.id_map:
            return []

        q_emb = self.generate_embedding(query).reshape(1, -1)
        k = min(top_k, len(self.id_map))

        if FAISS_AVAILABLE and self.index is not None and self.index.ntotal > 0:
            scores, indices = self.index.search(q_emb, k)
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if 0 <= idx < len(self.id_map):
                    results.append(
                        {
                            "evidence_id": self.id_map[idx],
                            "similarity_score": round(max(0.0, float(score)), 4),
                        }
                    )
            return results

        # Numpy fallback
        mat = np.vstack(self.vectors).astype("float32")
        sims = (mat @ q_emb.T).flatten()
        top_indices = np.argsort(sims)[::-1][:k]
        return [
            {
                "evidence_id": self.id_map[int(i)],
                "similarity_score": round(max(0.0, float(sims[int(i)])), 4),
            }
            for i in top_indices
        ]

    def save_index(self, path: str | None = None) -> None:
        target_dir = path or self.index_dir
        try:
            os.makedirs(target_dir, exist_ok=True)
            map_path = os.path.join(target_dir, "id_map.json")
            vec_path = os.path.join(target_dir, "vectors.npy")
            with open(map_path, "w", encoding="utf-8") as f:
                json.dump(self.id_map, f)
            if self.vectors:
                np.save(vec_path, np.vstack(self.vectors).astype("float32"))
            if FAISS_AVAILABLE and self.index is not None:
                faiss.write_index(self.index, os.path.join(target_dir, "evidence.faiss"))
        except Exception as exc:
            logger.warning("Failed to save FAISS index: %s", exc)

    def load_index(self, path: str | None = None) -> None:
        target_dir = path or self.index_dir
        map_path = os.path.join(target_dir, "id_map.json")
        vec_path = os.path.join(target_dir, "vectors.npy")
        faiss_path = os.path.join(target_dir, "evidence.faiss")
        try:
            if os.path.exists(map_path):
                with open(map_path, "r", encoding="utf-8") as f:
                    self.id_map = json.load(f)
            if os.path.exists(vec_path):
                mat = np.load(vec_path)
                self.vectors = [mat[i] for i in range(mat.shape[0])]
            if FAISS_AVAILABLE and os.path.exists(faiss_path):
                self.index = faiss.read_index(faiss_path)
            elif self.vectors:
                self._rebuild_faiss()
        except Exception as exc:
            logger.warning("Failed to load FAISS index: %s", exc)

    def get_index_size(self) -> int:
        return len(self.id_map)


_engine_instance: SemanticSearchEngine | None = None


def get_search_engine() -> SemanticSearchEngine:
    """Return singleton SemanticSearchEngine instance."""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = SemanticSearchEngine()
    return _engine_instance


def semantic_search(query: str, top_k: int = 10) -> List[Dict[str, object]]:
    """Convenience wrapper for semantic evidence search."""
    return get_search_engine().search(query, top_k=top_k)
