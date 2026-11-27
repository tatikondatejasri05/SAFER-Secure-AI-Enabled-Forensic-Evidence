"""Semantic & keyword forensic retrieval and evaluation engine for SAFER."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Set

import numpy as np

from ai_engine.embeddings import EvidenceEmbedder

try:
    import faiss  # type: ignore
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False


def compute_ndcg(relevance_scores: List[float], k: int) -> float:
    """Compute Normalized Discounted Cumulative Gain at K (nDCG@K)."""
    rels = relevance_scores[:k]
    dcg = sum((2**rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(rels))
    ideal = sorted(relevance_scores, reverse=True)[:k]
    idcg = sum((2**rel - 1) / math.log2(idx + 2) for idx, rel in enumerate(ideal))
    return round(dcg / idcg, 4) if idcg > 0 else 0.0


def compute_mrr(relevant_positions: List[int]) -> float:
    """Compute Mean Reciprocal Rank given 1-based first-relevant ranks (0 if none)."""
    if not relevant_positions:
        return 0.0
    rr = [1.0 / pos if pos > 0 else 0.0 for pos in relevant_positions]
    return round(sum(rr) / len(rr), 4)


class ForensicRetrieval:
    """Combines Sentence-BERT embeddings + FAISS with keyword search baseline and evaluation."""

    def __init__(self, embedder: Optional[EvidenceEmbedder] = None) -> None:
        self.embedder = embedder or EvidenceEmbedder()
        self.records: List[Dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None
        self.index = None

    def build_index(self, evidence_data: List[Dict[str, Any]]) -> None:
        """Build FAISS IndexFlatIP (or numpy fallback) from evidence records."""
        self.records = evidence_data
        texts = [str(r.get("document_text") or r.get("text") or "") for r in evidence_data]
        self.embeddings = self.embedder.encode_batch(texts)

        if FAISS_AVAILABLE and len(self.records) > 0:
            self.index = faiss.IndexFlatIP(self.embeddings.shape[1])
            self.index.add(self.embeddings)

    def search(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Run semantic similarity search with optional case_id/category filters."""
        if not self.records or self.embeddings is None:
            return []

        q_vec = self.embedder.encode(query).reshape(1, -1)
        if FAISS_AVAILABLE and self.index is not None:
            scores, indices = self.index.search(q_vec, len(self.records))
            ranked_pairs = list(zip(indices[0].tolist(), scores[0].tolist()))
        else:
            sims = (self.embeddings @ q_vec.T).flatten()
            order = np.argsort(sims)[::-1]
            ranked_pairs = [(int(i), float(sims[int(i)])) for i in order]

        results: List[Dict[str, Any]] = []
        for idx, score in ranked_pairs:
            if idx < 0 or idx >= len(self.records):
                continue
            rec = self.records[idx]
            if filters:
                if filters.get("case_id") and rec.get("case_id") != filters["case_id"]:
                    continue
                if filters.get("category") and rec.get("actual_category") != filters["category"]:
                    continue
            results.append({**rec, "similarity_score": round(max(0.0, float(score)), 4)})
            if len(results) >= top_k:
                break
        return results

    @staticmethod
    def keyword_search(
        keyword: str,
        evidence_data: List[Dict[str, Any]],
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        """Simple case-insensitive term-frequency keyword search baseline."""
        terms = [t.lower() for t in keyword.split() if len(t) > 1]
        scored: List[tuple[int, Dict[str, Any]]] = []
        for rec in evidence_data:
            text = str(rec.get("document_text") or rec.get("text") or "").lower()
            hits = sum(text.count(t) for t in terms)
            if hits > 0:
                scored.append((hits, rec))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{**rec, "similarity_score": float(hits)} for hits, rec in scored[:top_k]]

    def evaluate_retrieval(
        self,
        queries: List[Dict[str, Any]],
        ground_truth: Dict[str, Set[str]],
        method: str = "semantic",
    ) -> Dict[str, float]:
        """Compute P@5, P@10, R@5, R@10, MRR, and nDCG@10 across test queries."""
        p5_list, p10_list, r5_list, r10_list, ndcg10_list = [], [], [], [], []
        first_ranks: List[int] = []

        for q in queries:
            qid = q["query_id"]
            qtext = q["query_text"]
            rel_set = ground_truth.get(qid, set())
            if not rel_set:
                continue

            if method == "semantic":
                hits = self.search(qtext, top_k=10)
            else:
                hits = self.keyword_search(qtext, self.records, top_k=10)

            hit_ids = [h["evidence_id"] for h in hits]
            rel_5 = sum(1 for eid in hit_ids[:5] if eid in rel_set)
            rel_10 = sum(1 for eid in hit_ids[:10] if eid in rel_set)

            p5_list.append(rel_5 / 5.0)
            p10_list.append(rel_10 / 10.0)
            r5_list.append(rel_5 / len(rel_set))
            r10_list.append(rel_10 / len(rel_set))

            rels = [1.0 if eid in rel_set else 0.0 for eid in hit_ids[:10]]
            ndcg10_list.append(compute_ndcg(rels, 10))

            rank = 0
            for idx, eid in enumerate(hit_ids, start=1):
                if eid in rel_set:
                    rank = idx
                    break
            first_ranks.append(rank)

        return {
            "precision_at_5": round(float(np.mean(p5_list or [0.0])), 4),
            "precision_at_10": round(float(np.mean(p10_list or [0.0])), 4),
            "recall_at_5": round(float(np.mean(r5_list or [0.0])), 4),
            "recall_at_10": round(float(np.mean(r10_list or [0.0])), 4),
            "mrr": compute_mrr(first_ranks),
            "ndcg_at_10": round(float(np.mean(ndcg10_list or [0.0])), 4),
        }

    def compare_methods(
        self,
        queries: List[Dict[str, Any]],
        ground_truth: Dict[str, Set[str]],
    ) -> Dict[str, Dict[str, float]]:
        """Compare semantic retrieval against keyword search baseline."""
        return {
            "semantic_search": self.evaluate_retrieval(queries, ground_truth, method="semantic"),
            "keyword_search": self.evaluate_retrieval(queries, ground_truth, method="keyword"),
        }
