#!/usr/bin/env python3
"""Experiment E1 & E5: Semantic vs Keyword Retrieval Evaluation for SAFER."""

from __future__ import annotations

import csv
import json
import os
import sys
from collections import defaultdict
from typing import Dict, List, Set

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_engine.retrieval import ForensicRetrieval


def load_corpus(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_judgments(path: str) -> tuple[List[Dict[str, str]], Dict[str, Set[str]]]:
    queries_seen: Dict[str, str] = {}
    ground_truth: Dict[str, Set[str]] = defaultdict(set)
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            qid = row["query_id"]
            queries_seen[qid] = row["query_text"]
            if int(row.get("relevance_score", 1)) >= 1:
                ground_truth[qid].add(row["evidence_id"])
    queries = [{"query_id": qid, "query_text": text} for qid, text in queries_seen.items()]
    return queries, dict(ground_truth)


def main() -> None:
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    corpus_path = os.path.join(base_dir, "datasets", "ground_truth", "sample_corpus.csv")
    rel_path = os.path.join(base_dir, "datasets", "ground_truth", "relevance_judgments.csv")

    if not os.path.exists(corpus_path):
        print("[*] sample_corpus.csv not found; generating synthetic dataset first...")
        from datasets.generate_synthetic_data import main as gen_main
        gen_main()

    corpus = load_corpus(corpus_path)
    queries, ground_truth = load_judgments(rel_path)

    engine = ForensicRetrieval()
    engine.build_index(corpus)

    results = engine.compare_methods(queries, ground_truth)

    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_json = os.path.join(out_dir, "retrieval_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n=== Retrieval Evaluation (Semantic vs Keyword) ===")
    for method, metrics in results.items():
        print(f"\n[{method}]")
        for k, v in metrics.items():
            print(f"  {k:18s}: {v:.4f}")

    try:
        import matplotlib.pyplot as plt  # type: ignore

        metric_names = list(results["semantic_search"].keys())
        sem_vals = [results["semantic_search"][m] for m in metric_names]
        kw_vals = [results["keyword_search"][m] for m in metric_names]

        x = range(len(metric_names))
        width = 0.35
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.bar([i - width / 2 for i in x], sem_vals, width, label="Semantic Search (SAFER)")
        ax.bar([i + width / 2 for i in x], kw_vals, width, label="Keyword Baseline")
        ax.set_xticks(list(x))
        ax.set_xticklabels(metric_names, rotation=20, ha="right")
        ax.set_ylim(0, 1.1)
        ax.set_ylabel("Score")
        ax.set_title("SAFER Retrieval Evaluation: Semantic vs Keyword Search")
        ax.legend()
        plt.tight_layout()
        plot_path = os.path.join(out_dir, "retrieval_comparison.png")
        plt.savefig(plot_path, dpi=150)
        print(f"\n[+] Saved plot -> {plot_path}")
    except ImportError:
        print("[!] matplotlib not installed; skipped plot generation.")

    print(f"[+] Saved results -> {out_json}")


if __name__ == "__main__":
    main()
