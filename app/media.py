"""Listing photos, videos, profile pictures and policy PDFs.

Images are checked as real pictures (SVG and disguised files are rejected), rotated
upright, resized to at most 1200px and saved as WebP before they are stored. Files go
to Cloudflare R2, which is S3-compatible. Nothing is written to the server's disk.
"""

import io
import logging
import threading
import uuid
from pathlib import Path

from app import config

logger = logging.getLogger("thriftweb.media")

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_VIDEO_BYTES = 5 * 1024 * 1024  # matches MAX_VIDEO_BYTES in constants.py and the 5 MB note in the UI
MAX_IMAGE_SIDE = 1200
ACCEPTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
VIDEO_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}

_client = None
_client_lock = threading.Lock()


class MediaError(Exception):
    """A problem the user can fix (wrong type, too big). The message is shown to them."""


def _s3():
    global _client
    with _client_lock:
        if _client is None:
            import boto3
            from botocore.config import Config

            _client = boto3.client(
                "s3",
                endpoint_url=f"https://{config.R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
                aws_access_key_id=config.R2_ACCESS_KEY_ID,
                aws_secret_access_key=config.R2_SECRET_ACCESS_KEY,
                region_name="auto",
                config=Config(signature_version="s3v4"),
            )
    return _client


def public_url(key: str) -> str:
    return f"{config.R2_PUBLIC_BASE_URL}/{key}"


def key_from_url(url: str | None) -> str | None:
    """Return the R2 object key for one of our own URLs, or None for anything else (seed images, outside links)."""
    base = f"{config.R2_PUBLIC_BASE_URL}/"
    if url and config.R2_PUBLIC_BASE_URL and url.startswith(base):
        return url[len(base):]
    return None


def is_our_media(url: str | None) -> bool:
    return bool(url) and (key_from_url(url) is not None or url.startswith("/static/seed-images/"))


def compress_image(data: bytes) -> bytes:
    """Return a WebP version of the picture, at most 1200px on its longest side."""
    from PIL import Image, ImageOps

    bad_file = "This file could not be read as a picture. Use JPG, PNG, WEBP or GIF."
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ACCEPTED_IMAGE_FORMATS:
            raise MediaError("Unsupported image format. Use JPG, PNG, WEBP or GIF.")
        img.seek(0)  # first frame of an animated GIF
        img = ImageOps.exif_transpose(img)
        has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
        if has_alpha:
            rgba = img.convert("RGBA")
            flat = Image.new("RGB", rgba.size, (255, 255, 255))
            flat.paste(rgba, mask=rgba.split()[-1])
            img = flat
        else:
            img = img.convert("RGB")
        img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
        out = io.BytesIO()
        img.save(out, format="WEBP", quality=82, method=6)
        return out.getvalue()
    except MediaError:
        raise
    except Exception:  # not a picture Pillow can read, truncated, or too large to decode
        raise MediaError(bad_file)


def _put(key: str, body: bytes, content_type: str) -> str:
    if not config.r2_configured():
        raise MediaError("Image storage is not configured yet. Ask the site owner to add the R2 settings.")
    _s3().put_object(
        Bucket=config.R2_BUCKET,
        Key=key,
        Body=body,
        ContentType=content_type,
        CacheControl="public, max-age=31536000, immutable",
    )
    return public_url(key)


def save_image(data: bytes) -> str:
    if len(data) > MAX_IMAGE_BYTES:
        raise MediaError("Image is larger than 10 MB. Please upload a smaller photo.")
    webp = compress_image(data)
    return _put(f"listings/{uuid.uuid4().hex[:16]}.webp", webp, "image/webp")


def save_video(data: bytes, filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in VIDEO_TYPES:
        raise MediaError("Unsupported video format. Use MP4, MOV, or WEBM.")
    if len(data) > MAX_VIDEO_BYTES:
        mb = len(data) / (1024 * 1024)
        raise MediaError(f"Video exceeds 5 MB limit ({mb:.2f} MB uploaded). Please upload a 3–5 MB clip.")
    return _put(f"videos/{uuid.uuid4().hex[:16]}{ext}", data, VIDEO_TYPES[ext])


def save_pdf(data: bytes, filename: str) -> str:
    if Path(filename or "").suffix.lower() != ".pdf":
        raise MediaError("Only .pdf files are accepted for policy documents.")
    if len(data) > MAX_PDF_BYTES:
        raise MediaError("PDF is larger than 10 MB.")
    if not data.startswith(b"%PDF-"):
        raise MediaError("This file is not a valid PDF.")
    return _put(f"policies/{uuid.uuid4().hex[:12]}.pdf", data, "application/pdf")


def delete_urls(urls) -> int:
    """Delete our own stored files. Returns how many were removed. Failures are logged, not raised."""
    removed = 0
    if not config.r2_configured():
        return removed
    for url in urls:
        key = key_from_url(url)
        if not key:
            continue
        try:
            _s3().delete_object(Bucket=config.R2_BUCKET, Key=key)
            removed += 1
        except Exception:
            logger.exception("Could not delete %s from R2", key)
    return removed
