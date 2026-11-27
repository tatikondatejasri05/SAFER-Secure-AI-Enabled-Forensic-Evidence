"""
SAFER Hashing Service.

Provides SHA-256 hashing utilities for evidence integrity verification.
Used throughout the system to compute and verify cryptographic hashes
of evidence files and data.
"""

import hashlib
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def compute_sha256(data: bytes) -> str:
    """
    Compute SHA-256 hash of data.

    Args:
        data: Raw bytes to hash.

    Returns:
        Hexadecimal string representation of the SHA-256 hash.
    """
    if not isinstance(data, bytes):
        raise TypeError(f"Expected bytes, got {type(data).__name__}")
    hash_value = hashlib.sha256(data).hexdigest()
    logger.debug("Computed SHA-256 hash: %s... (%d bytes)", hash_value[:16], len(data))
    return hash_value


def compute_sha256_file(file_path: str) -> str:
    """
    Compute SHA-256 hash of a file, reading in chunks.

    Reads the file in 8KB chunks to handle large files without
    loading the entire file into memory.

    Args:
        file_path: Path to the file to hash.

    Returns:
        Hexadecimal string representation of the SHA-256 hash.

    Raises:
        FileNotFoundError: If the file does not exist.
        PermissionError: If the file cannot be read.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    sha256 = hashlib.sha256()
    total_bytes = 0
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
            total_bytes += len(chunk)

    hash_value = sha256.hexdigest()
    logger.debug(
        "Computed SHA-256 for file %s (%d bytes): %s...",
        path.name,
        total_bytes,
        hash_value[:16],
    )
    return hash_value


def verify_hash(data: bytes, expected_hash: str) -> bool:
    """
    Verify data matches expected SHA-256 hash.

    Args:
        data: Raw bytes to verify.
        expected_hash: Expected SHA-256 hex digest.

    Returns:
        True if the computed hash matches the expected hash.
    """
    computed = compute_sha256(data)
    is_valid = computed == expected_hash.lower().strip()
    if not is_valid:
        logger.warning(
            "Hash mismatch: expected %s..., got %s...",
            expected_hash[:16],
            computed[:16],
        )
    else:
        logger.debug("Hash verification successful: %s...", computed[:16])
    return is_valid
