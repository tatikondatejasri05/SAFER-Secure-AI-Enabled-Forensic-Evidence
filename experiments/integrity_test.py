#!/usr/bin/env python3
"""Experiment E3 & E4: Forensic Integrity, Encryption & Ledger Tamper-Detection Tests."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any, Dict, List

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_block_hash(block: Dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(block, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_tests() -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []

    # Test 1: Untampered evidence hash match
    original = b"Forensic bank log: wire transfer $42,000 to ACCT-998811"
    registered_hash = compute_sha256(original)
    results.append(
        {
            "test": "T1_untampered_hash_match",
            "passed": compute_sha256(original) == registered_hash,
            "details": "Untampered copy matches registered SHA-256 digest.",
        }
    )

    # Test 2: Modified working copy tamper detection
    tampered_copy = original.replace(b"$42,000", b"$4,200")
    results.append(
        {
            "test": "T2_modified_copy_detection",
            "passed": compute_sha256(tampered_copy) != registered_hash,
            "details": "1-byte/character alteration in working copy produced SHA-256 mismatch.",
        }
    )

    # Test 3: AES-256-GCM encrypt/decrypt round-trip
    key = os.urandom(32)
    nonce = os.urandom(12)
    aes = AESGCM(key)
    ciphertext = aes.encrypt(nonce, original, None)
    decrypted = aes.decrypt(nonce, ciphertext, None)
    results.append(
        {
            "test": "T3_aes256_gcm_roundtrip",
            "passed": decrypted == original and compute_sha256(decrypted) == registered_hash,
            "details": "AES-256-GCM decryption restored exact original bytes.",
        }
    )

    # Test 4: Valid hash-linked ledger chain
    chain = []
    prev = "0" * 64
    for i in range(1, 5):
        body = {
            "block_number": i,
            "transaction_id": f"TXN{i:04d}",
            "evidence_id": f"EVD{i:04d}",
            "previous_block_hash": prev,
        }
        cur = canonical_block_hash(body)
        chain.append({**body, "current_block_hash": cur})
        prev = cur

    def verify_chain(blocks: List[Dict[str, Any]]) -> bool:
        expected_prev = "0" * 64
        for b in blocks:
            if b["previous_block_hash"] != expected_prev:
                return False
            body = {k: v for k, v in b.items() if k != "current_block_hash"}
            if canonical_block_hash(body) != b["current_block_hash"]:
                return False
            expected_prev = b["current_block_hash"]
        return True

    results.append(
        {
            "test": "T4_valid_ledger_chain",
            "passed": verify_chain(chain),
            "details": f"Verified {len(chain)} hash-linked ledger blocks.",
        }
    )

    # Test 5: Ledger entry alteration detection
    tampered_chain = [dict(b) for b in chain]
    tampered_chain[1]["evidence_id"] = "EVD9999"
    results.append(
        {
            "test": "T5_ledger_tamper_detection",
            "passed": not verify_chain(tampered_chain),
            "details": "Altering block #2 invalidated ledger chain verification.",
        }
    )

    # Test 6: RBAC unauthorized access simulation
    case_assignments = {"CASE001": {"lead_investigator_1", "investigator_1"}}
    actor = "investigator_2"
    access_granted = actor in case_assignments["CASE001"]
    results.append(
        {
            "test": "T6_unauthorized_access_denied",
            "passed": not access_granted,
            "details": f"Access denied for unassigned user '{actor}' on CASE001.",
        }
    )

    return results


def main() -> None:
    results = run_tests()
    out_dir = os.path.join(os.path.dirname(__file__), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "integrity_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("\n=== SAFER Integrity & Security Verification Suite ===")
    all_passed = True
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        all_passed = all_passed and r["passed"]
        print(f"  [{status}] {r['test']}: {r['details']}")
    print(f"\n[+] Saved integrity results -> {out_path}")
    if not all_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
