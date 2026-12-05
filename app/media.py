"""Photos, videos and policy PDFs, kept in a PRIVATE Backblaze B2 bucket.

The database stores references such as "media:listings/abc.webp". When a page is
sent to a visitor, the server turns each reference into a temporary link (up to
7 days). Nothing is written to the server's disk.
"""

import io
import logging
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import unquote

from app import config

logger = logging.getLogger("thriftweb.media")

MEDIA_PREFIX = "media:"
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_VIDEO_BYTES = 5 * 1024 * 1024  # matches MAX_VIDEO_BYTES in constants.py and the 5 MB note in the UI
MAX_IMAGE_SIDE = 1000
WEBP_QUALITY = 75
ACCEPTED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
VIDEO_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}

_client = None
_client_lock = threading.Lock()
_link_cache: dict[str, tuple[float, str]] = {}  # key -> (expires_at, link)
_link_lock = threading.Lock()
LINK_CACHE_SECONDS = 6 * 3600  # links are good for 7 days, so reuse them for 6 hours


class MediaError(Exception):
    """A problem the user can fix (wrong type, too big, storage not connected). The message is shown to them."""


def storage_configured() -> bool:
    return config.storage_configured()


def _region() -> str:
    # https://s3.us-east-005.backblazeb2.com -> us-east-005
    host = config.B2_ENDPOINT.split("//")[-1]
    parts = host.split(".")
    return parts[1] if len(parts) > 1 else "us-east-005"


def _s3():
    global _client
    with _client_lock:
        if _client is None:
            import boto3
            from botocore.config import Config

            _client = boto3.client(
                "s3",
                endpoint_url=config.B2_ENDPOINT,
                aws_access_key_id=config.B2_KEY_ID,
                aws_secret_access_key=config.B2_APPLICATION_KEY,
                region_name=_region(),
                config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
            )
    return _client


def storage_key(value) -> str | None:
    """Return the bucket key for one of our files, from either a stored reference or an old temporary link. Anything else gives None."""
    if not value:
        return None
    text_value = str(value)
    if text_value.startswith(MEDIA_PREFIX):
        return text_value[len(MEDIA_PREFIX):]
    base = f"{config.B2_ENDPOINT}/{config.B2_BUCKET}/"
    if config.B2_ENDPOINT and config.B2_BUCKET and text_value.startswith(base):
        return unquote(text_value[len(base):].split("?", 1)[0])
    return None


def normalize(value):
    """What the database stores: our files become media:<key>. Seed images and outside links are kept as they are."""
    key = storage_key(value)
    return f"{MEDIA_PREFIX}{key}" if key else value


def resolve(value):
    """What the page receives: media:<key> becomes a temporary link. Everything else is returned unchanged."""
    if not value or not str(value).startswith(MEDIA_PREFIX):
        return value
    key = str(value)[len(MEDIA_PREFIX):]
    if not storage_configured():
        return ""
    now = time.time()
    with _link_lock:
        hit = _link_cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    link = _s3().generate_presigned_url(
        "get_object",
        Params={"Bucket": config.B2_BUCKET, "Key": key},
        ExpiresIn=config.PHOTO_LINK_SECONDS,
    )
    with _link_lock:
        _link_cache[key] = (now + LINK_CACHE_SECONDS, link)
        if len(_link_cache) > 20000:
            _link_cache.clear()
    return link


def compress_image(data: bytes) -> bytes:
    """Return a WebP version of the picture, at most 1000px on its longest side."""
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
        img.save(out, format="WEBP", quality=WEBP_QUALITY, method=6)
        return out.getvalue()
    except MediaError:
        raise
    except Exception:  # not a picture Pillow can read, truncated, or too large to decode
        raise MediaError(bad_file)


def _put(key: str, body: bytes, content_type: str) -> str:
    if not storage_configured():
        raise MediaError("Photo storage is not connected yet. Ask the site owner to add the Backblaze settings.")
    _s3().put_object(
        Bucket=config.B2_BUCKET,
        Key=key,
        Body=body,
        ContentType=content_type,
        CacheControl="private, max-age=604800",
    )
    return f"{MEDIA_PREFIX}{key}"


def save_image(data: bytes) -> str:
    """Store a photo and return its reference (media:<key>)."""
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


def delete_urls(values) -> int:
    """Delete our own stored files. Accepts references or old links. Returns how many were removed. Failures are logged, not raised."""
    removed = 0
    if not storage_configured():
        return removed
    for value in values:
        key = storage_key(value)
        if not key:
            continue
        try:
            _s3().delete_object(Bucket=config.B2_BUCKET, Key=key)
            removed += 1
        except Exception:
            logger.exception("Could not delete %s from storage", key)
    return removed
