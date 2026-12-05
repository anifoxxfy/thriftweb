"""SQLAlchemy ORM models for the curated thrift & grail marketplace."""

import json
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base
from app.media import resolve


def utcnow():
    return datetime.now(timezone.utc)


def _loads(val, default):
    if not val:
        return default
    try:
        return json.loads(val)
    except Exception:
        return default


class Seller(Base):
    __tablename__ = "sellers"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(80), unique=True, nullable=False, index=True)
    user_id = Column(String(36), unique=True, nullable=True, index=True)  # Supabase auth user id (None for demo stores)
    store_name = Column(String(120), nullable=False)
    bio = Column(Text, default="")
    pfp_url = Column(String(500), default="")
    phone = Column(String(30), default="")
    bank_holder = Column(String(120), default="")
    account_number = Column(String(60), default="")
    ifsc_code = Column(String(30), default="")
    pending_payout = Column(Float, default=0.0)
    total_payouts = Column(Float, default=0.0)
    sales_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    listings = relationship("Listing", back_populates="seller", cascade="all, delete-orphan")
    drops = relationship("Drop", back_populates="seller", cascade="all, delete-orphan")

    def to_dict(self, include_bank=False, active_listings_count=None):
        data = {
            "id": self.id,
            "slug": self.slug,
            "store_name": self.store_name,
            "bio": self.bio or "",
            "pfp_url": resolve(self.pfp_url or ""),
            "phone": self.phone or "",
            "pending_payout": round(self.pending_payout or 0.0, 2),
            "total_payouts": round(self.total_payouts or 0.0, 2),
            "sales_count": self.sales_count or 0,
            "active_listings_count": active_listings_count
            if active_listings_count is not None
            else sum(1 for l in self.listings if l.status == "active"),
            "store_url": f"/@{self.slug}",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_bank:
            data.update(
                {
                    "bank_holder": self.bank_holder or "",
                    "account_number": self.account_number or "",
                    "ifsc_code": self.ifsc_code or "",
                }
            )
        return data


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False)
    user_id = Column(String(36), unique=True, nullable=True, index=True)  # Supabase auth user id (None for demo buyers)
    name = Column(String(120), nullable=False)
    email = Column(String(160), default="")
    phone = Column(String(30), default="")
    pfp_url = Column(String(500), default="")
    shipping_address = Column(Text, default="")
    saved_addresses_json = Column(Text, default="[]")
    size_preferences_json = Column(Text, default="{}")
    is_signed_in = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "name": self.name,
            "email": self.email or "",
            "phone": self.phone or "",
            "pfp_url": resolve(self.pfp_url or ""),
            "shipping_address": self.shipping_address or "",
            "saved_addresses": _loads(self.saved_addresses_json, []),
            "size_preferences": _loads(self.size_preferences_json, {}),
            "is_signed_in": bool(self.is_signed_in),
        }


class Listing(Base):
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey("sellers.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    is_rare_grail = Column(Boolean, default=False, index=True)
    gender = Column(String(20), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    condition_rating = Column(Integer, default=4)
    size = Column(String(40), nullable=False)
    length_cm = Column(Float, nullable=True)
    chest_cm = Column(Float, nullable=True)
    waist_cm = Column(Float, nullable=True)
    inseam_cm = Column(Float, nullable=True)
    fit_notes = Column(String(160), default="True to size")
    description = Column(Text, default="")
    pricing_mode = Column(String(20), default="fixed")  # fixed | bid
    price = Column(Float, default=0.0)
    original_price = Column(Float, nullable=True)
    min_bid = Column(Float, nullable=True)
    tags_json = Column(Text, default="[]")
    photos_json = Column(Text, default="[]")
    primary_photo_index = Column(Integer, default=0)
    video_url = Column(String(500), nullable=True)
    status = Column(String(20), default="active", index=True)  # active | draft | sold
    drop_id = Column(Integer, ForeignKey("drops.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    seller = relationship("Seller", back_populates="listings")
    bids = relationship("Bid", back_populates="listing", cascade="all, delete-orphan")

    def to_dict(self):
        photos = [resolve(p) for p in _loads(self.photos_json, [])]
        primary_idx = self.primary_photo_index or 0
        if primary_idx >= len(photos):
            primary_idx = 0
        is_discounted = (
            self.pricing_mode == "fixed"
            and self.original_price is not None
            and self.original_price > self.price
        )
        discount_pct = (
            round(((self.original_price - self.price) / self.original_price) * 100)
            if is_discounted
            else 0
        )
        sorted_bids = sorted(self.bids, key=lambda b: b.amount, reverse=True)
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.store_name if self.seller else "Curated Store",
            "seller_slug": self.seller.slug if self.seller else "store",
            "seller_pfp": resolve(self.seller.pfp_url) if self.seller else "",
            "title": self.title,
            "is_rare_grail": bool(self.is_rare_grail),
            "gender": self.gender,
            "category": self.category,
            "condition_rating": self.condition_rating,
            "size": self.size,
            "length_cm": self.length_cm,
            "chest_cm": self.chest_cm,
            "waist_cm": self.waist_cm,
            "inseam_cm": self.inseam_cm,
            "fit_notes": self.fit_notes or "True to size",
            "description": self.description or "",
            "pricing_mode": self.pricing_mode,
            "price": round(self.price or 0.0, 2),
            "original_price": round(self.original_price, 2) if self.original_price else None,
            "is_discounted": is_discounted,
            "discount_pct": discount_pct,
            "min_bid": round(self.min_bid, 2) if self.min_bid else None,
            "highest_bid": round(sorted_bids[0].amount, 2) if sorted_bids else None,
            "bids": [b.to_dict() for b in sorted_bids],
            "tags": _loads(self.tags_json, []),
            "photos": photos,
            "primary_photo_index": primary_idx,
            "cover_photo": photos[primary_idx] if photos else "",
            "video_url": resolve(self.video_url),
            "status": self.status,
            "drop_id": self.drop_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Bid(Base):
    __tablename__ = "bids"

    id = Column(Integer, primary_key=True, index=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    customer_name = Column(String(120), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(20), default="active")  # active | accepted | declined
    created_at = Column(DateTime(timezone=True), default=utcnow)

    listing = relationship("Listing", back_populates="bids")

    def to_dict(self):
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "amount": round(self.amount, 2),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(40), unique=True, nullable=False)
    seller_id = Column(Integer, ForeignKey("sellers.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    customer_name = Column(String(120), nullable=False)
    customer_phone = Column(String(40), default="")
    customer_email = Column(String(160), default="")
    shipping_address = Column(Text, default="")
    items_json = Column(Text, default="[]")
    total_quantity = Column(Integer, default=1)
    total_amount = Column(Float, default=0.0)
    status = Column(String(30), default="Pending", index=True)
    shipping_service = Column(String(80), default="")
    tracking_awb = Column(String(80), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "order_number": self.order_number,
            "seller_id": self.seller_id,
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "customer_email": self.customer_email,
            "shipping_address": self.shipping_address,
            "items": [
                {**item, "photo": resolve(item.get("photo", ""))} if isinstance(item, dict) else item
                for item in _loads(self.items_json, [])
            ],
            "total_quantity": self.total_quantity,
            "total_amount": round(self.total_amount or 0.0, 2),
            "status": self.status,
            "shipping_service": self.shipping_service or "",
            "tracking_awb": self.tracking_awb or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Drop(Base):
    __tablename__ = "drops"

    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey("sellers.id"), nullable=False, index=True)
    title = Column(String(180), nullable=False)
    description = Column(Text, default="")
    item_ids_json = Column(Text, default="[]")
    release_mode = Column(String(20), default="now")  # now | schedule
    scheduled_at = Column(String(60), nullable=True)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    seller = relationship("Seller", back_populates="drops")

    def to_dict(self):
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.store_name if self.seller else "",
            "title": self.title,
            "description": self.description or "",
            "item_ids": _loads(self.item_ids_json, []),
            "release_mode": self.release_mode,
            "scheduled_at": self.scheduled_at,
            "is_published": bool(self.is_published),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Payout(Base):
    __tablename__ = "payouts"

    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey("sellers.id"), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    status = Column(String(30), default="Paid")
    reference_id = Column(String(80), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "amount": round(self.amount, 2),
            "status": self.status,
            "reference_id": self.reference_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CommunitySpotlight(Base):
    __tablename__ = "community_spotlights"

    id = Column(Integer, primary_key=True, index=True)
    customer_name = Column(String(120), nullable=False)
    instagram_handle = Column(String(80), nullable=False)
    instagram_url = Column(String(240), nullable=False)
    look_title = Column(String(160), nullable=False)
    caption = Column(Text, default="")
    photo_url = Column(String(500), default="")
    worn_item_title = Column(String(180), default="")
    gender = Column(String(10), default="Men")
    bio = Column(Text, default="")

    def to_dict(self):
        return {
            "id": self.id,
            "gender": self.gender,
            "bio": self.bio or "",
            "customer_name": self.customer_name,
            "instagram_handle": self.instagram_handle,
            "instagram_url": self.instagram_url,
            "look_title": self.look_title,
            "caption": self.caption,
            "photo_url": resolve(self.photo_url),
            "worn_item_title": self.worn_item_title,
        }


class PolicyDocument(Base):
    __tablename__ = "policy_documents"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(80), unique=True, nullable=False)
    title = Column(String(160), nullable=False)
    summary = Column(String(300), default="")
    content_html = Column(Text, default="")
    pdf_url = Column(String(500), nullable=True)
    pdf_filename = Column(String(200), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "slug": self.slug,
            "title": self.title,
            "summary": self.summary,
            "content_html": self.content_html,
            "pdf_url": resolve(self.pdf_url),
            "pdf_filename": self.pdf_filename,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Profile(Base):
    """One row per Google account that has signed in. The role is re-checked at every sign-in."""

    __tablename__ = "profiles"

    id = Column(String(36), primary_key=True)  # Supabase auth user id
    email = Column(String(160), default="")
    full_name = Column(String(120), default="")
    avatar_url = Column(String(500), default="")
    role = Column(String(20), default="customer")  # customer | seller | admin
    created_at = Column(DateTime(timezone=True), default=utcnow)
