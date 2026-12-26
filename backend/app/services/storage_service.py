"""
File storage via Supabase Storage (free, no credit card).

If SUPABASE_SERVICE_KEY is not set, falls back to local disk so dev
environments work without any config.

Public functions:
  upload_files(files, folder)  → list[dict]   (used by upload router)
  upload_file(bytes, filename, content_type, folder) → str (public URL)
  delete_file(file_url)        → None          (fails silently)

Bucket layout:
  hr-feedback/
    complaints/        ← employee attachments
    vendor-responses/  ← vendor attachments
"""
import re
import uuid
import logging
from pathlib import Path
import httpx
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


def _supabase_ready() -> bool:
    return bool(settings.SUPABASE_URL and settings.SUPABASE_SERVICE_KEY)


def _public_prefix(folder: str) -> str:
    if _supabase_ready():
        return f"{settings.SUPABASE_URL}/storage/v1/object/public/{settings.SUPABASE_STORAGE_BUCKET}/{folder}/"
    return f"http://localhost:8000/uploads/{folder}/"


def is_own_file(url: str, folder: str) -> bool:
    """True for a link that upload_files gave out for this folder"""
    prefix = _public_prefix(folder)
    return url.startswith(prefix) and re.fullmatch(r"[0-9a-f-]{36}\.[a-z0-9]+", url[len(prefix):]) is not None


# ── Core upload ───────────────────────────────────────────────────────────────

async def upload_file(file_bytes: bytes, original_filename: str, content_type: str, folder: str) -> str:
    """
    Upload raw bytes to Supabase Storage (or local disk as fallback).
    Returns the public URL string.
    """
    ext = EXT_MAP.get(content_type, "bin")
    key = f"{folder}/{uuid.uuid4()}.{ext}"
    bucket = settings.SUPABASE_STORAGE_BUCKET

    if _supabase_ready():
        upload_url = f"{settings.SUPABASE_URL}/storage/v1/object/{bucket}/{key}"
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(
                    upload_url,
                    content=file_bytes,
                    headers={
                        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
                        "Content-Type": content_type,
                    },
                )
                r.raise_for_status()
            return _public_prefix(folder) + key.split("/")[-1]
        except httpx.HTTPStatusError as e:
            logger.error(f"Supabase upload failed for {key}: {e.response.status_code} {e.response.text}")
            raise HTTPException(status_code=500, detail="File upload failed")
        except Exception as e:
            logger.error(f"Supabase upload error for {key}: {e}")
            raise HTTPException(status_code=500, detail="File upload failed")

    # ── Local disk fallback (dev only) ────────────────────────────────────
    dest = Path("uploads") / folder
    dest.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}.{ext}"
    (dest / filename).write_bytes(file_bytes)
    return _public_prefix(folder) + filename


async def delete_file(file_url: str) -> None:
    """
    Delete a file from Supabase Storage by its public URL.
    Fails silently — never raises.
    """
    if not _supabase_ready() or not file_url:
        return
    try:
        bucket = settings.SUPABASE_STORAGE_BUCKET
        marker = f"/object/public/{bucket}/"
        if marker not in file_url:
            return
        key = file_url.split(marker, 1)[1]
        delete_url = f"{settings.SUPABASE_URL}/storage/v1/object/{bucket}"
        async with httpx.AsyncClient(timeout=10) as client:
            await client.delete(
                delete_url,
                json={"prefixes": [key]},
                headers={"Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}"},
            )
    except Exception as e:
        logger.error(f"Supabase delete failed for {file_url}: {e}")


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

        file_url = await upload_file(contents, file.filename or "upload", ct, folder)
        results.append({
            "file_name": file.filename,
            "file_url": file_url,
            "file_type": ct,
            "file_size_mb": round(size_mb, 3),
        })

    return results
