"""
SAFER AI Engine
===============
Secure AI-Enabled Forensic Evidence Repository - AI/ML Components

Provides:
- ForensicClassifier: Evidence classification using TF-IDF + Logistic Regression
- EvidenceEmbedder: Semantic embedding generation using sentence-transformers
- ForensicRetrieval: Combined semantic + keyword retrieval with FAISS indexing
"""

from .classifier import ForensicClassifier, generate_training_data
from .embeddings import EvidenceEmbedder
from .retrieval import ForensicRetrieval

__version__ = "1.0.0"
__all__ = [
    "ForensicClassifier",
    "EvidenceEmbedder",
    "ForensicRetrieval",
    "generate_training_data",
]
