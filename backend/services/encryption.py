"""
SAFER Encryption Service.

Provides AES-256-GCM encryption and decryption for evidence files and data.
Uses the cryptography library for secure symmetric encryption operations.

Security Notes:
    - Encryption key is read from application settings (never hardcoded).
    - Each encryption operation uses a unique random 12-byte nonce.
    - AES-256-GCM provides both confidentiality and authenticity.
"""

import base64
import logging
import os
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config import settings

logger = logging.getLogger(__name__)


def get_encryption_key() -> bytes:
    """
    Retrieve the AES-256 encryption key from application settings.

    The key must be stored as a hex-encoded string in settings.ENCRYPTION_KEY.
    It must be exactly 32 bytes (64 hex characters) for AES-256.

    Returns:
        32-byte encryption key.

    Raises:
        ValueError: If the key is not configured or has an invalid length.
    """
    key_hex = getattr(settings, "ENCRYPTION_KEY", None)
    if not key_hex:
        raise ValueError(
            "ENCRYPTION_KEY not configured. Set a 64-character hex string in settings."
        )

    try:
        key_bytes = bytes.fromhex(key_hex)
    except ValueError as exc:
        raise ValueError("ENCRYPTION_KEY must be a valid hex string.") from exc

    if len(key_bytes) != 32:
        raise ValueError(
            f"ENCRYPTION_KEY must be 32 bytes (64 hex chars), got {len(key_bytes)} bytes."
        )

    return key_bytes


def encrypt_data(plaintext: bytes) -> dict[str, str]:
    """
    Encrypt data using AES-256-GCM.

    Generates a random 12-byte nonce for each encryption operation.
    The GCM tag is appended to the ciphertext by the AESGCM implementation
    and is separated for storage.

    Args:
        plaintext: Raw bytes to encrypt.

    Returns:
        Dictionary with base64-encoded values:
            - ciphertext: The encrypted data (without tag).
            - nonce: The 12-byte nonce used for encryption.
            - tag: The 16-byte GCM authentication tag.

    Raises:
        ValueError: If encryption key is not configured.
        Exception: If encryption fails.
    """
    if not isinstance(plaintext, bytes):
        raise TypeError(f"Expected bytes, got {type(plaintext).__name__}")

    key = get_encryption_key()
    nonce = os.urandom(12)  # 96-bit nonce for GCM
    aesgcm = AESGCM(key)

    try:
        # AESGCM.encrypt returns ciphertext + tag (last 16 bytes)
        encrypted = aesgcm.encrypt(nonce, plaintext, None)
        ciphertext = encrypted[:-16]
        tag = encrypted[-16:]

        result = {
            "ciphertext": base64.b64encode(ciphertext).decode("utf-8"),
            "nonce": base64.b64encode(nonce).decode("utf-8"),
            "tag": base64.b64encode(tag).decode("utf-8"),
        }

        logger.debug(
            "Encrypted %d bytes of data (ciphertext: %d bytes)",
            len(plaintext),
            len(ciphertext),
        )
        return result

    except Exception as exc:
        logger.error("Encryption failed: %s", str(exc))
        raise


def decrypt_data(encrypted_data: dict[str, str]) -> bytes:
    """
    Decrypt data encrypted with AES-256-GCM.

    Args:
        encrypted_data: Dictionary with base64-encoded values:
            - ciphertext: The encrypted data.
            - nonce: The nonce used during encryption.
            - tag: The GCM authentication tag.

    Returns:
        Decrypted plaintext bytes.

    Raises:
        ValueError: If encryption key is not configured or data is invalid.
        cryptography.exceptions.InvalidTag: If the authentication tag is invalid
            (data was tampered with).
    """
    required_keys = {"ciphertext", "nonce", "tag"}
    missing = required_keys - set(encrypted_data.keys())
    if missing:
        raise ValueError(f"Missing required keys in encrypted_data: {missing}")

    key = get_encryption_key()

    try:
        ciphertext = base64.b64decode(encrypted_data["ciphertext"])
        nonce = base64.b64decode(encrypted_data["nonce"])
        tag = base64.b64decode(encrypted_data["tag"])
    except Exception as exc:
        raise ValueError(f"Failed to decode base64 encrypted data: {exc}") from exc

    aesgcm = AESGCM(key)

    try:
        # AESGCM.decrypt expects ciphertext + tag concatenated
        plaintext = aesgcm.decrypt(nonce, ciphertext + tag, None)
        logger.debug("Decrypted %d bytes of data", len(plaintext))
        return plaintext

    except Exception as exc:
        logger.error("Decryption failed: %s", str(exc))
        raise


def encrypt_file(file_data: bytes) -> tuple[bytes, dict[str, Any]]:
    """
    Encrypt file data for storage.

    Encrypts the entire file content and returns the encrypted bytes
    along with metadata needed for decryption.

    Args:
        file_data: Raw file bytes to encrypt.

    Returns:
        Tuple of:
            - encrypted_bytes: The encrypted file content (ciphertext + tag).
            - metadata: Dictionary containing nonce and tag for decryption,
              plus original file size.

    Raises:
        ValueError: If encryption key is not configured.
    """
    if not isinstance(file_data, bytes):
        raise TypeError(f"Expected bytes for file_data, got {type(file_data).__name__}")

    key = get_encryption_key()
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)

    try:
        # encrypted includes ciphertext + 16-byte tag
        encrypted = aesgcm.encrypt(nonce, file_data, None)
        ciphertext = encrypted[:-16]
        tag = encrypted[-16:]

        # Store the full encrypted blob (ciphertext + tag) for file storage
        encrypted_bytes = ciphertext + tag

        metadata = {
            "nonce": base64.b64encode(nonce).decode("utf-8"),
            "tag": base64.b64encode(tag).decode("utf-8"),
            "original_size": len(file_data),
            "encrypted_size": len(encrypted_bytes),
            "algorithm": "AES-256-GCM",
        }

        logger.info(
            "Encrypted file: %d bytes -> %d bytes",
            len(file_data),
            len(encrypted_bytes),
        )
        return encrypted_bytes, metadata

    except Exception as exc:
        logger.error("File encryption failed: %s", str(exc))
        raise


def decrypt_file(encrypted_bytes: bytes, metadata: dict[str, Any]) -> bytes:
    """
    Decrypt file data that was encrypted with encrypt_file().

    Args:
        encrypted_bytes: The encrypted file content (ciphertext + tag).
        metadata: Dictionary containing the nonce used during encryption.

    Returns:
        Decrypted file bytes.

    Raises:
        ValueError: If encryption key is not configured or metadata is invalid.
        cryptography.exceptions.InvalidTag: If authentication fails.
    """
    if "nonce" not in metadata:
        raise ValueError("Metadata must contain 'nonce' for decryption.")

    key = get_encryption_key()

    try:
        nonce = base64.b64decode(metadata["nonce"])
    except Exception as exc:
        raise ValueError(f"Failed to decode nonce from metadata: {exc}") from exc

    aesgcm = AESGCM(key)

    try:
        # encrypted_bytes already has ciphertext + tag concatenated
        plaintext = aesgcm.decrypt(nonce, encrypted_bytes, None)
        logger.info(
            "Decrypted file: %d bytes -> %d bytes",
            len(encrypted_bytes),
            len(plaintext),
        )
        return plaintext

    except Exception as exc:
        logger.error("File decryption failed: %s", str(exc))
        raise
