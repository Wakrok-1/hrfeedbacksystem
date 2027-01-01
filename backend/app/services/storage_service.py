"""
File storage in any S3-compatible bucket (Neon Object Storage in production).

Without the AWS_* settings, files go to the local disk so a dev environment
works without any config.

Bucket layout:
  complaints/        employee attachments
  vendor-responses/  vendor attachments
"""
import asyncio
import logging
import re
import uuid
from functools import lru_cache
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import UploadFile, HTTPException, status
from app.config import settings

logger = logging.getLogger(__name__)

ALLOWED_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp",
    "video/mp4", "video/quicktime",
    "application/pdf",
}
# Explicitly rejected — some browsers may send these for renamed files
_REJECTED_TYPES = {"image/svg+xml", "text/html", "text/javascript", "application/javascript", "application/x-php"}
MAX_FILE_MB = 20
MAX_TOTAL_MB = 60
MAX_FILES = 5
MIN_FILES = 1

EXT_MAP = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
    "video/mp4": "mp4",
    "video/quicktime": "mov",
    "application/pdf": "pdf",
}

# How each kind of file starts. Videos are checked in _magic_ok.
_MAGIC: dict[str, bytes] = {
    "image/jpeg": b"\xff\xd8\xff",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/gif": b"GIF8",
    "image/webp": b"RIFF",
    "application/pdf": b"%PDF",
}


def _magic_ok(content_type: str, data: bytes) -> bool:
    if content_type in ("video/mp4", "video/quicktime"):
        # Both are made of named boxes, and the name of the first one is at byte 4
        return data[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip")
    if content_type == "image/webp" and data[8:12] != b"WEBP":
        return False
    sig = _MAGIC.get(content_type)
    return sig is not None and data[:len(sig)] == sig


def _bucket_ready() -> bool:
    return bool(settings.AWS_ENDPOINT_URL_S3 and settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY)


@lru_cache
def _s3():
    return boto3.client(
        "s3",
        endpoint_url=settings.AWS_ENDPOINT_URL_S3,
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            connect_timeout=10,
            read_timeout=30,
        ),
    )


def _public_prefix(folder: str) -> str:
    if _bucket_ready():
        return f"{settings.AWS_ENDPOINT_URL_S3.rstrip('/')}/{settings.STORAGE_BUCKET}/{folder}/"
    return f"http://localhost:8000/uploads/{folder}/"


def is_own_file(url: str, folder: str) -> bool:
    """True for a link that upload_files gave out for this folder"""
    prefix = _public_prefix(folder)
    return url.startswith(prefix) and re.fullmatch(r"[0-9a-f-]{36}\.[a-z0-9]+", url[len(prefix):]) is not None


# ── Core upload ───────────────────────────────────────────────────────────────

async def upload_file(file_bytes: bytes, content_type: str, folder: str) -> str:
    """Stores the bytes and returns the public link."""
    filename = f"{uuid.uuid4()}.{EXT_MAP.get(content_type, 'bin')}"

    if _bucket_ready():
        try:
            await asyncio.to_thread(
                _s3().put_object,
                Bucket=settings.STORAGE_BUCKET,
                Key=f"{folder}/{filename}",
                Body=file_bytes,
                ContentType=content_type,
            )
        except (BotoCoreError, ClientError, ValueError) as e:
            logger.error("Upload failed: %s", e)
            raise HTTPException(status_code=500, detail="File upload failed")
        return _public_prefix(folder) + filename

    dest = Path("uploads") / folder
    dest.mkdir(parents=True, exist_ok=True)
    (dest / filename).write_bytes(file_bytes)
    return _public_prefix(folder) + filename


# ── Bulk upload (used by upload router) ───────────────────────────────────────

async def upload_files(files: list[UploadFile], folder: str) -> list[dict]:
    if len(files) < MIN_FILES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least 1 file is required")
    if len(files) > MAX_FILES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Maximum {MAX_FILES} files allowed")

    results = []
    total_mb = 0.0

    for file in files:
        ct = file.content_type or ""
        if ct in _REJECTED_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type '{ct}' is not permitted.",
            )
        if ct not in ALLOWED_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Use JPG, PNG, GIF, WebP, MP4, MOV, or PDF.",
            )

        # Before reading, so a huge file never fills the memory
        if file.size and file.size > MAX_FILE_MB * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{file.filename} exceeds {MAX_FILE_MB}MB limit",
            )
        contents = await file.read()

        # Validate actual file content against the declared MIME type
        if not _magic_ok(ct, contents):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{file.filename}: file content does not match declared type.",
            )

        size_mb = len(contents) / (1024 * 1024)

        if size_mb > MAX_FILE_MB:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{file.filename} exceeds {MAX_FILE_MB}MB limit ({size_mb:.1f}MB)",
            )

        total_mb += size_mb
        if total_mb > MAX_TOTAL_MB:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Total upload size exceeds {MAX_TOTAL_MB}MB limit",
            )

        file_url = await upload_file(contents, ct, folder)
        results.append({
            "file_name": file.filename,
            "file_url": file_url,
            "file_type": ct,
            "file_size_mb": round(size_mb, 3),
        })

    return results
