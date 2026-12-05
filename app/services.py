"""Weekly/daily rotation keys and the checkout and bank-verification placeholders (ready for a live gateway)."""

import uuid
from datetime import datetime, timezone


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
        """Validate structure and return gateway verification status."""
        if not bank_holder.strip() or not account_number.strip() or not ifsc_code.strip():
            return {"verified": False, "message": "All bank fields are required."}
        ifsc = ifsc_code.strip().upper()
        if len(ifsc) != 11 or not ifsc[:4].isalpha():
            return {
                "verified": False,
                "message": "IFSC code must be 11 characters (e.g., HDFC0001234).",
            }
        return {
            "verified": True,
            "gateway": PaymentGatewayAdapter.provider_name,
            "message": "Bank details saved and queued for live gateway penny-drop verification.",
        }
