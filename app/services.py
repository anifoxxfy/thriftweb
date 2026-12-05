"""Weekly/daily rotation keys and the checkout and bank-verification placeholders (ready for a live gateway)."""

import re
import uuid
from datetime import datetime, timezone

TITLE_MAX = 100
DESCRIPTION_MAX = 300
PHONE_RE = re.compile(r"\d{10}")
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
IFSC_RE = re.compile(r"[A-Z]{4}0[A-Z0-9]{6}")
ACCOUNT_RE = re.compile(r"\d{9,18}")
HOLDER_RE = re.compile(r"[A-Za-z][A-Za-z .'-]{1,118}")


def digits_only(value) -> str:
    return "".join(ch for ch in str(value or "") if ch.isdigit())


def clean_phone(value) -> str | None:
    """Return the 10-digit mobile number, accepting an optional +91 country code. None if invalid."""
    digits = digits_only(value)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return digits if PHONE_RE.fullmatch(digits) else None


def check_bank_fields(holder: str, account: str, ifsc: str) -> str | None:
    """Return the first problem with the bank details, or None if they look valid."""
    holder = (holder or "").strip()
    account = (account or "").strip().replace(" ", "")
    ifsc = (ifsc or "").strip().upper()
    if not holder or not account or not ifsc:
        return "All bank fields are required."
    if not HOLDER_RE.fullmatch(holder):
        return "Account holder name must use letters only (2–120 characters)."
    if not ACCOUNT_RE.fullmatch(account):
        return "Account number must be 9 to 18 digits."
    if not IFSC_RE.fullmatch(ifsc):
        return "IFSC must look like HDFC0001234 (4 letters, a 0, then 6 letters or numbers)."
    return None


def get_week_key() -> str:
    """Return ISO year-week key (e.g. '2026-W49') for weekly curated rotations."""
    now = datetime.now(timezone.utc)
    iso = now.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def get_day_key() -> str:
    """Return UTC date key for daily browsing refresh."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class PaymentGatewayAdapter:
    """Abstraction layer for checkout payments and seller bank/payout verification."""

    provider_name = "SandboxGateway (Razorpay / Stripe Ready)"

    @staticmethod
    def create_checkout_intent(amount: float, order_number: str) -> dict:
        return {
            "gateway": PaymentGatewayAdapter.provider_name,
            "intent_id": f"pay_{uuid.uuid4().hex[:12]}",
            "order_number": order_number,
            "amount": round(amount, 2),
            "currency": "INR",
            "status": "authorized",
        }

    @staticmethod
    def verify_bank_account(bank_holder: str, account_number: str, ifsc_code: str) -> dict:
        """Validate the bank details and return gateway verification status."""
        problem = check_bank_fields(bank_holder, account_number, ifsc_code)
        if problem:
            return {"verified": False, "message": problem}
        return {
            "verified": True,
            "gateway": PaymentGatewayAdapter.provider_name,
            "message": "Bank details saved and queued for live gateway penny-drop verification.",
        }
