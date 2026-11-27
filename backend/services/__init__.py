"""
SAFER Backend Services Package.

Provides core services for evidence management, encryption, hashing,
AI classification, semantic search, chain of custody, and ledger operations.
"""

from services.hashing import compute_sha256, compute_sha256_file, verify_hash
from services.encryption import encrypt_data, decrypt_data, encrypt_file, decrypt_file
from services.minio_client import get_minio_client, upload_object, download_object
from services.text_extraction import extract_text, extract_metadata
from services.evidence import process_evidence_upload, get_evidence, verify_evidence_integrity
from services.ai_classifier import classify_evidence, get_classifier
from services.semantic_search import semantic_search, get_search_engine
from services.ledger import LedgerEmulator
from services.custody import record_custody_event, get_custody_chain

__all__ = [
    "compute_sha256",
    "compute_sha256_file",
    "verify_hash",
    "encrypt_data",
    "decrypt_data",
    "encrypt_file",
    "decrypt_file",
    "get_minio_client",
    "upload_object",
    "download_object",
    "extract_text",
    "extract_metadata",
    "process_evidence_upload",
    "get_evidence",
    "verify_evidence_integrity",
    "classify_evidence",
    "get_classifier",
    "semantic_search",
    "get_search_engine",
    "LedgerEmulator",
    "record_custody_event",
    "get_custody_chain",
]
