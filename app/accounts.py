"""Turns a verified Google account into the viewer: their profile, customer row, and seller row (if they are a seller)."""

import re
import secrets
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from app import config
from app.models import Customer, Profile, Seller, utcnow

GUEST_CUSTOMER = {
    "id": None,
    "username": "guest",
    "name": "",
    "email": "",
    "phone": "",
    "pfp_url": "",
    "shipping_address": "",
    "saved_addresses": [],
    "size_preferences": {},
    "is_signed_in": False,
}


def role_for_email(email: str) -> str:
    """Roles come from the ADMIN_EMAILS and SELLER_EMAILS settings, checked at every sign-in."""
    address = (email or "").strip().lower()
    if address in config.ADMIN_EMAILS:
        return "admin"
    if address in config.SELLER_EMAILS:
        return "seller"
    return "customer"


@dataclass
class Viewer:
    user: dict | None
    customer: Customer | None
    seller: Seller | None
    role: str

    @property
    def signed_in(self) -> bool:
        return self.user is not None and self.customer is not None

    @property
    def is_seller(self) -> bool:
        return self.signed_in and self.seller is not None and self.role in ("seller", "admin")

    @property
    def is_admin(self) -> bool:
        return self.signed_in and self.role == "admin"

    def customer_dict(self) -> dict:
        if not self.signed_in:
            return dict(GUEST_CUSTOMER)
        data = self.customer.to_dict()
        data["is_signed_in"] = True
        return data


GUEST = Viewer(user=None, customer=None, seller=None, role="guest")


def _base_handle(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9_]", "", (text or "").lower())[:40]
    return cleaned or "member"


def _unique(db, model, column, base: str) -> str:
    candidate = base
    while db.query(model).filter(column == candidate).first() is not None:
        candidate = f"{base[:34]}_{secrets.token_hex(2)}"
    return candidate


def _load_once(db, user: dict) -> Viewer:
    uid = str(user["id"])
    email = (user.get("email") or "").strip()
    meta = user.get("user_metadata") or {}
    full_name = str(meta.get("full_name") or meta.get("name") or "").strip()[:120]
    avatar = str(meta.get("avatar_url") or meta.get("picture") or "")[:500]
    role = role_for_email(email)
    local_part = email.split("@")[0] if email else ""

    profile = db.get(Profile, uid)
    if profile is None:
        profile = Profile(id=uid)
        db.add(profile)
    profile.email = email[:160]
    profile.role = role
    if full_name:
        profile.full_name = full_name
    if avatar:
        profile.avatar_url = avatar

    customer = db.query(Customer).filter(Customer.user_id == uid).first()
    if customer is None:
        customer = Customer(
            user_id=uid,
            username=_unique(db, Customer, Customer.username, _base_handle(local_part)),
            name=(full_name or local_part or "Member")[:120],
            email=email[:160],
            pfp_url=avatar,
            shipping_address="",
            is_signed_in=True,
        )
        db.add(customer)

    seller = db.query(Seller).filter(Seller.user_id == uid).first()
    if role in ("seller", "admin") and seller is None:
        seller = Seller(
            user_id=uid,
            slug=_unique(db, Seller, Seller.slug, _base_handle(local_part)),
            store_name=(full_name or local_part or "My Store")[:120],
            bio="",
            pfp_url=avatar,
            created_at=utcnow(),
        )
        db.add(seller)

    db.commit()
    db.refresh(customer)
    if seller is not None:
        db.refresh(seller)
    return Viewer(user=user, customer=customer, seller=seller, role=role)


def load_viewer(db, user: dict | None) -> Viewer:
    if not user or not user.get("id"):
        return GUEST
    try:
        return _load_once(db, user)
    except IntegrityError:
        # Two requests can create the same account at the same moment. The second one simply reloads.
        db.rollback()
        return _load_once(db, user)
