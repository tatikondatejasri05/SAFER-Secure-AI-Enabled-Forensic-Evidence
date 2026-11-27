#!/usr/bin/env python3
"""Experiment E2, E4, E6: Cryptographic, Hashing & Retrieval Latency Benchmarks."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from typing import Any, Dict, List

import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_engine.retrieval import ForensicRetrieval


def benchmark_crypto_and_hashing(trials: int = 10) -> List[Dict[str, Any]]:
    sizes = {
        "1KB": 1024,
        "10KB": 10 * 1024,
        "100KB": 100 * 1024,
        "1MB": 1024 * 1024,
        "10MB": 10 * 1024 * 1024,
    }
    key = os.urandom(32)
    aes = AESGCM(key)
    results = []

    for label, size_bytes in sizes.items():
        payload = os.urandom(size_bytes)
        enc_times, dec_times, hash_times = [], [], []

        for _ in range(trials):
            nonce = os.urandom(12)
            t0 = time.perf_counter()
            ct = aes.encrypt(nonce, payload, None)
            enc_times.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            _ = aes.decrypt(nonce, ct, None)
            dec_times.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            _ = hashlib.sha256(payload).hexdigest()
            hash_times.append((time.perf_counter() - t0) * 1000.0)

        results.append(
            {
                "size": label,
                "bytes": size_bytes,
                "encrypt_ms_mean": round(float(np.mean(enc_times)), 3),
                "encrypt_ms_std": round(float(np.std(enc_times)), 3),
                "decrypt_ms_mean": round(float(np.mean(dec_times)), 3),
                "decrypt_ms_std": round(float(np.std(dec_times)), 3),
                "sha256_ms_mean": round(float(np.mean(hash_times)), 3),
                "sha256_ms_std": round(float(np.std(hash_times)), 3),
            }
        )
    return results


def benchmark_search_scaling(trials: int = 10) -> List[Dict[str, Any]]:
    corpus_sizes = [100, 500, 1000, 5000]
    results = []
    for n in corpus_sizes:
        records = [
            {
                "evidence_id": f"EVD{i:05d}",
                "case_id": "CASE001",
                "document_text": f"Forensic financial transaction log entry {i} wire transfer account",
            }
            for i in range(n)
        ]
        engine = ForensicRetrieval()
        t_build = time.perf_counter()
        engine.build_index(records)
        build_ms = (time.perf_counter() - t_build) * 1000.0

        query_times = []
        for _ in range(trials):
            t0 = time.perf_counter()
            _ = engine.search("suspicious wire transfer transaction", top_k=10)
            query_times.append((time.perf_counter() - t0) * 1000.0)

        results.append(
            {
                "corpus_size": n,
                "index_build_ms": round(build_ms, 2),
                "search_ms_mean": round(float(np.mean(query_times)), 3),
                "search_ms_std": round(float(np.std(query_times)), 3),
            }
        )
    return results


def main() -> None:
    print("[*] Running AES-256-GCM & SHA-256 benchmarks...")
    crypto_results = benchmark_crypto_and_hashing()

    print("[*] Running FAISS retrieval scaling benchmarks...")
    scaling_results = benchmark_search_scaling()

    output = {
        "crypto_and_hashing": crypto_results,
        "retrieval_scaling": scaling_results,
    }
    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "performance_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print("\n=== Crypto & Hashing Performance ===")
    for r in crypto_results:
        print(
            f"  {r['size']:6s} | Enc: {r['encrypt_ms_mean']:7.3f} ms | "
            f"Dec: {r['decrypt_ms_mean']:7.3f} ms | SHA-256: {r['sha256_ms_mean']:7.3f} ms"
        )

    print("\n=== Retrieval Latency Scaling ===")
    for r in scaling_results:
        print(
            f"  N={r['corpus_size']:5d} | Build: {r['index_build_ms']:8.2f} ms | "
            f"Search: {r['search_ms_mean']:6.3f} ms"
        )
    print(f"\n[+] Saved performance results -> {out_path}")


if __name__ == "__main__":
    main()
