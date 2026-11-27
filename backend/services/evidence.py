"""Core evidence lifecycle orchestration service for SAFER."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models.case import Case
from models.evidence import Evidence, EvidenceMetadata
from services.custody import record_custody_event
from services.encryption import decrypt_file, encrypt_file
from services.hashing import compute_sha256, verify_hash
from services.ledger import LedgerEmulator
from services.minio_client import download_object, upload_object
from services.semantic_search import get_search_engine
from services.text_extraction import extract_metadata, extract_text

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".json",
    ".jpg",
    ".jpeg",
    ".png",
    ".pcap",
    ".e01",
    ".dd",
    ".log",
    ".eml",
}


async def generate_evidence_id(db: AsyncSession) -> str:
    """Generate the next sequential EVD#### identifier."""
    result = await db.execute(select(func.count(Evidence.id)))
    count = result.scalar() or 0
    return f"EVD{count + 1:04d}"


async def process_evidence_upload(
    db: AsyncSession,
    file: UploadFile,
    case_id: int,
    user_id: int,
    source_info: str = "",
) -> Evidence:
    """Acquire, hash, extract text, encrypt, store in MinIO, and register evidence."""
    filename = os.path.basename(file.filename or "evidence.bin")
    ext = os.path.splitext(filename.lower())[1]
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    file_data = await file.read()
    if len(file_data) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    if len(file_data) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size ({settings.MAX_UPLOAD_SIZE} bytes)",
        )

    case_q = await db.execute(select(Case).where(Case.id == case_id))
    case_obj = case_q.scalars().first()
    if not case_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")

    evidence_id_str = await generate_evidence_id(db)
    sha256_hash = compute_sha256(file_data)
    content_type = file.content_type or "application/octet-stream"

    extracted_text = extract_text(file_data, filename, content_type)
    meta_json = extract_metadata(file_data, filename, content_type)

    # Encrypt evidence payload with AES-256-GCM (unique nonce per object)
    encrypted_bytes, enc_meta = encrypt_file(file_data)
    meta_json["encryption"] = enc_meta

    object_key = f"{case_obj.case_id}/{evidence_id_str}_{filename}.enc"
    try:
        upload_object(settings.MINIO_BUCKET, object_key, encrypted_bytes)
    except Exception as exc:
        logger.warning("MinIO upload failed (%s); storing encrypted fallback locally.", exc)
        local_dir = os.path.join(settings.UPLOAD_DIR, case_obj.case_id)
        os.makedirs(local_dir, exist_ok=True)
        local_path = os.path.join(local_dir, f"{evidence_id_str}_{filename}.enc")
        with open(local_path, "wb") as f:
            f.write(encrypted_bytes)
        meta_json["local_fallback_path"] = local_path

    evidence = Evidence(
        evidence_id=evidence_id_str,
        case_id=case_id,
        filename=filename,
        original_filename=filename,
        file_type=ext.lstrip(".") or "bin",
        file_size=len(file_data),
        sha256_hash=sha256_hash,
        encrypted_object_key=object_key,
        uploaded_by=user_id,
        acquisition_time=datetime.utcnow(),
        source_info=source_info or "Direct Investigator Upload",
        status="encrypted_stored",
    )
    db.add(evidence)
    await db.flush()

    meta_record = EvidenceMetadata(
        evidence_id=evidence.id,
        extracted_text=extracted_text,
        metadata_json=meta_json,
        keywords="",
        processing_status="extracted",
    )
    db.add(meta_record)
    await db.flush()

    await record_custody_event(
        db=db,
        evidence_id=evidence.id,
        case_id=case_id,
        actor_id=user_id,
        action="EVIDENCE_ACQUIRED",
        details=f"Acquired '{filename}' ({len(file_data)} bytes); SHA-256={sha256_hash}",
        evidence_hash=sha256_hash,
    )

    ledger = LedgerEmulator(db)
    await ledger.add_transaction(
        evidence_id=evidence_id_str,
        case_id=case_obj.case_id,
        operation="EVIDENCE_REGISTERED",
        evidence_hash=sha256_hash,
        actor_id=f"USR{user_id:03d}",
    )

    if extracted_text.strip():
        try:
            get_search_engine().add_to_index(evidence_id_str, extracted_text)
        except Exception as exc:
            logger.warning("Could not index evidence %s in FAISS: %s", evidence_id_str, exc)

    return evidence


async def _load_encrypted_payload(evidence: Evidence) -> bytes:
    """Retrieve encrypted bytes from MinIO or local fallback."""
    try:
        return download_object(settings.MINIO_BUCKET, evidence.encrypted_object_key or "")
    except Exception:
        meta_q = evidence.metadata_record
        if meta_q and meta_q.metadata_json and "local_fallback_path" in meta_q.metadata_json:
            path = meta_q.metadata_json["local_fallback_path"]
            if os.path.exists(path):
                with open(path, "rb") as f:
                    return f.read()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Encrypted evidence object could not be retrieved from storage",
        )


async def get_evidence(db: AsyncSession, evidence_id: str) -> Evidence:
    """Fetch Evidence by EVD#### string or numeric ID."""
    stmt = select(Evidence).where(Evidence.evidence_id == evidence_id)
    if evidence_id.isdigit():
        stmt = select(Evidence).where(
            (Evidence.evidence_id == evidence_id) | (Evidence.id == int(evidence_id))
        )
    result = await db.execute(stmt)
    ev = result.scalars().first()
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence not found")
    return ev


async def retrieve_evidence_file(
    db: AsyncSession, evidence_id: str, user_id: int
) -> Tuple[bytes, str]:
    """Download, decrypt, and verify SHA-256 integrity before releasing evidence."""
    evidence = await get_evidence(db, evidence_id)
    encrypted_bytes = await _load_encrypted_payload(evidence)
    enc_meta = (evidence.metadata_record.metadata_json or {}).get("encryption", {}) if evidence.metadata_record else {}
    plaintext = decrypt_file(encrypted_bytes, enc_meta)

    if not verify_hash(plaintext, evidence.sha256_hash):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Integrity verification failed: SHA-256 mismatch detected!",
        )

    await record_custody_event(
        db=db,
        evidence_id=evidence.id,
        case_id=evidence.case_id,
        actor_id=user_id,
        action="EVIDENCE_ACCESSED",
        details=f"Decrypted and verified '{evidence.filename}' for retrieval",
        evidence_hash=evidence.sha256_hash,
    )
    return plaintext, evidence.filename


async def verify_evidence_integrity(db: AsyncSession, evidence_id: str) -> Dict[str, Any]:
    """Decrypt stored object and verify its SHA-256 digest against registered hash."""
    evidence = await get_evidence(db, evidence_id)
    encrypted_bytes = await _load_encrypted_payload(evidence)
    enc_meta = (evidence.metadata_record.metadata_json or {}).get("encryption", {}) if evidence.metadata_record else {}
    plaintext = decrypt_file(encrypted_bytes, enc_meta)
    computed_hash = compute_sha256(plaintext)
    is_valid = computed_hash == evidence.sha256_hash

    return {
        "evidence_id": evidence.evidence_id,
        "is_valid": is_valid,
        "stored_hash": evidence.sha256_hash,
        "computed_hash": computed_hash,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


async def get_case_evidence(db: AsyncSession, case_id: int) -> List[Evidence]:
    """List all non-deleted evidence items belonging to a case."""
    result = await db.execute(
        select(Evidence)
        .where(Evidence.case_id == case_id, Evidence.status != "deleted")
        .order_by(Evidence.created_at.desc())
    )
    return list(result.scalars().all())
