"""Sentence-BERT embedding generator for SAFER (with TF-IDF/projection fallback)."""

from __future__ import annotations

import logging
from typing import List

import numpy as np

logger = logging.getLogger(__name__)

try:
    from sentence_transformers import SentenceTransformer  # type: ignore
    SBERT_AVAILABLE = True
except ImportError:
    SBERT_AVAILABLE = False


class EvidenceEmbedder:
    """Generates normalized dense embeddings for forensic evidence text."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self.dim = 384
        self._model = None

        if SBERT_AVAILABLE:
            try:
                self._model = SentenceTransformer(model_name)
                self.dim = self._model.get_sentence_embedding_dimension()
            except Exception as exc:
                logger.warning("SentenceTransformer load failed (%s); using fallback.", exc)
                self._model = None

    def _fallback_encode(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype="float32")
        tokens = (text or "").lower().split()
        for i, tok in enumerate(tokens):
            vec[hash(tok) % self.dim] += 1.0
            if i + 1 < len(tokens):
                vec[hash(tok + "_" + tokens[i + 1]) % self.dim] += 0.5
        norm = float(np.linalg.norm(vec))
        return vec / norm if norm > 0 else vec

    def encode(self, text: str) -> np.ndarray:
        """Encode a single document or query into an L2-normalized vector."""
        if self._model is not None:
            vec = self._model.encode([text or ""], convert_to_numpy=True)[0].astype("float32")
            norm = float(np.linalg.norm(vec))
            return vec / norm if norm > 0 else vec
        return self._fallback_encode(text)

    def encode_batch(self, texts: List[str]) -> np.ndarray:
        """Encode a batch of texts into an (N, dim) L2-normalized float32 matrix."""
        if not texts:
            return np.zeros((0, self.dim), dtype="float32")
        if self._model is not None:
            mat = self._model.encode(texts, convert_to_numpy=True, show_progress_bar=False).astype("float32")
            norms = np.linalg.norm(mat, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            return mat / norms
        return np.vstack([self._fallback_encode(t) for t in texts]).astype("float32")

    def compute_similarity(self, text1: str, text2: str) -> float:
        """Compute cosine similarity between two text strings."""
        v1 = self.encode(text1)
        v2 = self.encode(text2)
        return float(np.dot(v1, v2))

    def compute_similarity_matrix(self, texts: List[str]) -> np.ndarray:
        """Compute pairwise cosine similarity matrix for a list of texts."""
        mat = self.encode_batch(texts)
        return mat @ mat.T
