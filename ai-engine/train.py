#!/usr/bin/env python3
"""Standalone training script for the SAFER forensic evidence classifier."""

from __future__ import annotations

import os
import sys

from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ai_engine.classifier import ForensicClassifier, generate_training_data


def main() -> None:
    print("[*] Generating synthetic forensic training corpus...")
    texts, labels = generate_training_data(n_per_class=160)
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42
    )

    clf = ForensicClassifier()
    print(f"[*] Training ForensicClassifier on {len(X_train)} samples...")
    clf.train(X_train, y_train)

    print(f"[*] Evaluating on {len(X_test)} test samples...")
    metrics = clf.evaluate(X_test, y_test)
    print(f"    Accuracy : {metrics['accuracy']:.4f}")
    print(f"    Macro F1 : {metrics['f1_macro']:.4f}")
    print("\nClassification Report:\n", metrics["classification_report"])

    out_path = os.path.join(os.path.dirname(__file__), "..", "data", "models", "evidence_classifier.pkl")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    clf.save(out_path)
    print(f"[+] Saved trained classifier to {os.path.abspath(out_path)}")


if __name__ == "__main__":
    main()
