"""Configuration. Every secret is read from an environment variable (Render dashboard or a local .env), never written into code."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _emails(name: str) -> set[str]:
    return {item.strip().lower() for item in _env(name).split(",") if item.strip()}


# Supabase Postgres (use the Supavisor "Transaction pooler" string from Supabase > Connect).
# If empty, the app falls back to a local SQLite file for offline development only.
DATABASE_URL = _env("DATABASE_URL")

# Supabase Auth (Google sign-in) and the public publishable key.
SUPABASE_URL = _env("SUPABASE_URL").rstrip("/")
SUPABASE_PUBLISHABLE_KEY = _env("SUPABASE_PUBLISHABLE_KEY")

# Public address of this site, used for the Google sign-in return link (no trailing slash).
APP_URL = _env("APP_URL", "http://localhost:8000").rstrip("/")

# Role lists. Emails listed here get the role when they sign in. Everyone else is a customer.
ADMIN_EMAILS = _emails("ADMIN_EMAILS")
SELLER_EMAILS = _emails("SELLER_EMAILS")

# Backblaze B2 (S3-compatible) photo and PDF storage. The bucket stays PRIVATE;
# visitors get temporary links created by the server.
B2_ENDPOINT = _env("B2_ENDPOINT").rstrip("/")          # e.g. https://s3.us-east-005.backblazeb2.com
B2_BUCKET = _env("B2_BUCKET")                          # e.g. Public-photo-listing
B2_KEY_ID = _env("B2_KEY_ID")
B2_APPLICATION_KEY = _env("B2_APPLICATION_KEY")

# Secret used by the cleanup URL that deletes old sold-listing photos (see README).
CLEANUP_TOKEN = _env("CLEANUP_TOKEN")

# Sold listings keep only their cover photo after this many days.
# Temporary photo links last this long (7 days is the maximum B2 allows).
PHOTO_LINK_SECONDS = 7 * 24 * 3600
PHOTO_RETENTION_DAYS = 30

# Cookies are marked Secure whenever the site is served over https (Render, custom domain).
SECURE_COOKIES = APP_URL.startswith("https://")


def storage_configured() -> bool:
    return all([B2_ENDPOINT, B2_BUCKET, B2_KEY_ID, B2_APPLICATION_KEY])


def auth_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY)
