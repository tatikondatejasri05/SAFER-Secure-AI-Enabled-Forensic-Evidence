"""MinIO object storage client service for SAFER."""

from __future__ import annotations

import io
import logging
from typing import List

from minio import Minio
from minio.error import S3Error
import urllib3

from config import settings

logger = logging.getLogger(__name__)

_client: Minio | None = None


def get_minio_client() -> Minio:
    """Create or return a singleton MinIO client instance."""
    global _client
    if _client is None:
        http_client = urllib3.PoolManager(
            timeout=urllib3.Timeout(connect=1.5, read=3.0),
            retries=urllib3.Retry(total=0),
        )
        _client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_USE_SSL,
            http_client=http_client,
        )
    return _client


def ensure_bucket_exists(bucket_name: str | None = None) -> None:
    """Create the target MinIO bucket if it does not already exist."""
    bucket = bucket_name or settings.MINIO_BUCKET
    client = get_minio_client()
    try:
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
            logger.info("Created MinIO bucket: %s", bucket)
    except S3Error as exc:
        logger.error("MinIO S3Error ensuring bucket %s: %s", bucket, exc)
        raise
    except Exception as exc:
        logger.error("Unexpected error ensuring bucket %s: %s", bucket, exc)
        raise


def upload_object(
    bucket: str,
    object_key: str,
    data: bytes,
    content_type: str = "application/octet-stream",
) -> str:
    """Upload bytes to MinIO and return the stored object key."""
    client = get_minio_client()
    ensure_bucket_exists(bucket)
    stream = io.BytesIO(data)
    client.put_object(
        bucket_name=bucket,
        object_name=object_key,
        data=stream,
        length=len(data),
        content_type=content_type,
    )
    logger.info("Uploaded object '%s' (%d bytes) to bucket '%s'", object_key, len(data), bucket)
    return object_key


def download_object(bucket: str, object_key: str) -> bytes:
    """Download an object from MinIO and return its raw bytes."""
    client = get_minio_client()
    response = None
    try:
        response = client.get_object(bucket_name=bucket, object_name=object_key)
        data = response.read()
        logger.info("Downloaded object '%s' (%d bytes) from bucket '%s'", object_key, len(data), bucket)
        return data
    except S3Error as exc:
        logger.error("Failed to download '%s' from '%s': %s", object_key, bucket, exc)
        raise
    finally:
        if response is not None:
            response.close()
            response.release_conn()


def delete_object(bucket: str, object_key: str) -> None:
    """Delete an object from MinIO."""
    client = get_minio_client()
    try:
        client.remove_object(bucket_name=bucket, object_name=object_key)
        logger.info("Deleted object '%s' from bucket '%s'", object_key, bucket)
    except S3Error as exc:
        logger.error("Failed to delete '%s' from '%s': %s", object_key, bucket, exc)
        raise


def list_objects(bucket: str, prefix: str = "") -> List[str]:
    """List object keys in a MinIO bucket matching an optional prefix."""
    client = get_minio_client()
    try:
        objects = client.list_objects(bucket_name=bucket, prefix=prefix, recursive=True)
        return [obj.object_name for obj in objects]
    except S3Error as exc:
        logger.error("Failed to list objects in '%s': %s", bucket, exc)
        return []
