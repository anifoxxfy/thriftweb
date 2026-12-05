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

# Cloudflare R2 (S3-compatible) image and PDF storage.
R2_ACCOUNT_ID = _env("R2_ACCOUNT_ID")
R2_ACCESS_KEY_ID = _env("R2_ACCESS_KEY_ID")
R2_SECRET_ACCESS_KEY = _env("R2_SECRET_ACCESS_KEY")
R2_BUCKET = _env("R2_BUCKET")
R2_PUBLIC_BASE_URL = _env("R2_PUBLIC_BASE_URL").rstrip("/")

# Secret used by the cleanup URL that deletes old sold-listing photos (see README).
CLEANUP_TOKEN = _env("CLEANUP_TOKEN")

# Sold listings keep only their cover photo after this many days.
PHOTO_RETENTION_DAYS = 30

# Cookies are marked Secure whenever the site is served over https (Render, custom domain).
SECURE_COOKIES = APP_URL.startswith("https://")


def r2_configured() -> bool:
    return all([R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET, R2_PUBLIC_BASE_URL])


def auth_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY)
