"""Housekeeping. Sold listings keep only their cover photo after the retention period.

The cover photo stays because each order keeps a copy of its URL for order history.
Photos still referenced by an order are never deleted.
"""

import json
from datetime import timedelta

from app import config, media
from app.models import Listing, Order, utcnow


def _photos(raw) -> list:
    try:
        value = json.loads(raw or "[]")
    except ValueError:
        return []
    return value if isinstance(value, list) else []


def order_uses_url(db, value: str | None) -> bool:
    """True if an order still shows this photo. Orders store references (media:<key>)."""
    ref = media.normalize(value) if value else None
    if not ref:
        return False
    return db.query(Order.id).filter(Order.items_json.contains(ref)).first() is not None


def purge_expired_photos(db) -> dict:
    if not config.storage_configured():
        return {"skipped": "photo storage is not configured"}
    cutoff = utcnow() - timedelta(days=config.PHOTO_RETENTION_DAYS)
    rows = db.query(Listing).filter(Listing.status == "sold", Listing.updated_at < cutoff).all()
    trimmed = 0
    removed = 0
    for item in rows:
        photos = _photos(item.photos_json)
        if len(photos) <= 1:
            continue
        idx = item.primary_photo_index or 0
        keep = photos[idx] if 0 <= idx < len(photos) else photos[0]
        extra = [p for p in photos if p != keep and not order_uses_url(db, p)]
        removed += media.delete_urls(extra)
        remaining = [p for p in photos if p not in extra]
        item.photos_json = json.dumps(remaining)
        item.primary_photo_index = remaining.index(keep) if keep in remaining else 0
        trimmed += 1
    db.commit()
    return {"listings_trimmed": trimmed, "photos_removed": removed}


def delete_listing_media(db, urls) -> int:
    """Delete stored files for a removed listing, except files an order still shows."""
    deletable = [u for u in urls if u and not order_uses_url(db, u)]
    return media.delete_urls(deletable)
