"""Starlette backend for the curated thrift & grail marketplace.

Data lives in Supabase Postgres, photos in a private Backblaze B2 bucket, and sign-in is Google through Supabase Auth.
Every route checks who is calling: customers see their own account, sellers manage their own store,
and only the admin can upload policy PDFs.
"""

import json
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from sqlalchemy import text
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from app import config, media
from app.accounts import GUEST_CUSTOMER, load_viewer
from app.auth import (
    ACCESS_COOKIE,
    REFRESH_COOKIE,
    clear_session_cookies,
    google_callback_response,
    google_login_response,
    resolve_user,
    revoke_session,
    set_session_cookies,
)
from app.constants import (
    ACCESSORY_SIZES,
    BOTTOM_SIZES,
    CONDITION_LABELS,
    FIT_PRESETS,
    MENS_CATEGORIES,
    MAX_LISTING_PHOTOS,
    MIN_LISTING_PHOTOS,
    SHIPPING_COURIERS,
    SHOE_SIZES,
    TAG_PRESETS,
    TOP_SIZES,
    WOMENS_CATEGORIES,
)
from app.database import Base, SessionLocal, engine
from app.maintenance import delete_listing_media, purge_expired_photos
from app.models import (
    Bid,
    CommunitySpotlight,
    Customer,
    Drop,
    Listing,
    Order,
    Payout,
    PolicyDocument,
    Seller,
)
from app.seed import seed_database
from app.services import (
    DESCRIPTION_MAX,
    EMAIL_RE,
    TITLE_MAX,
    PaymentGatewayAdapter,
    clean_phone,
    get_day_key,
    get_week_key,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("thriftweb")

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


# ---------- helpers ----------

def err(message: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


def _int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_url(value) -> bool:
    """Accept only http(s) links and our own seed images. Blocks javascript:, data: and similar."""
    text_value = str(value or "")
    return text_value.startswith(("https://", "http://", "/static/"))


def _loads(raw, default):
    try:
        value = json.loads(raw or "")
    except (TypeError, ValueError):
        return default
    return value if value is not None else default


def _viewer(request: Request, db):
    return load_viewer(db, request.scope.get("gc_user"))


def _owns_listing(viewer, item) -> bool:
    return viewer.is_seller and item.seller_id == viewer.seller.id


def _valid_drop_id(db, viewer, drop_id):
    drop_id = _int(drop_id)
    if drop_id is None:
        return None
    owned = db.query(Drop).filter(Drop.id == drop_id, Drop.seller_id == viewer.seller.id).first()
    return owned.id if owned else None


def _enable_row_level_security():
    """Lock every table against the public Supabase API. The app connects with the database owner, which bypasses RLS."""
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as conn:
        for name in Base.metadata.tables:
            conn.execute(text(f'ALTER TABLE "{name}" ENABLE ROW LEVEL SECURITY'))


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(bind=engine)
    _enable_row_level_security()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    db = SessionLocal()
    try:
        logger.info("Photo cleanup: %s", purge_expired_photos(db))
    except Exception:
        logger.exception("Photo cleanup did not run")
        db.rollback()
    finally:
        db.close()
    yield


async def session_middleware(request: Request, call_next):
    """Work out who is signed in for every request. Refreshed tokens are stored in cookies on the response."""
    access = request.cookies.get(ACCESS_COOKIE)
    refresh = request.cookies.get(REFRESH_COOKIE)
    user, new_session = (None, None)
    if access or refresh:
        user, new_session = await run_in_threadpool(resolve_user, access, refresh)
    request.scope["gc_user"] = user
    response = await call_next(request)
    if request.scope.get("gc_clear_session"):
        return clear_session_cookies(response)
    if new_session:
        set_session_cookies(response, new_session)
    return response


def _rank_sellers_objectively(db):
    """Rank sellers strictly by sales_count + active_listings_count with zero manual bias."""
    sellers = db.query(Seller).all()
    active_counts = {}
    for s in sellers:
        active_counts[s.id] = (
            db.query(Listing)
            .filter(Listing.seller_id == s.id, Listing.status == "active")
            .count()
        )
    ranked = sorted(
        sellers,
        key=lambda s: (s.sales_count or 0, active_counts.get(s.id, 0)),
        reverse=True,
    )
    return [s.to_dict(active_listings_count=active_counts.get(s.id, 0)) for s in ranked]


# ---------- public catalogue ----------

async def api_bootstrap(request: Request):
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        week_key = get_week_key()
        day_key = get_day_key()

        all_listings = (
            db.query(Listing)
            .filter(Listing.status == "active")
            .order_by(Listing.created_at.desc())
            .all()
        )
        listings_data = [l.to_dict() for l in all_listings]

        rare_grails = [l for l in listings_data if l["is_rare_grail"]]
        live_bids = [l for l in listings_data if l["pricing_mode"] == "bid"]
        ranked_sellers = _rank_sellers_objectively(db)
        drops = [d.to_dict() for d in db.query(Drop).order_by(Drop.created_at.desc()).all()]
        spotlights = [c.to_dict() for c in db.query(CommunitySpotlight).all()]
        policies = [p.to_dict() for p in db.query(PolicyDocument).all()]

        men_items = [l for l in listings_data if l["gender"] == "Men"]
        women_items = [l for l in listings_data if l["gender"] == "Women"]

        return JSONResponse({
            "week_key": week_key,
            "day_key": day_key,
            "config": {
                "mens_categories": MENS_CATEGORIES,
                "womens_categories": WOMENS_CATEGORIES,
                "condition_labels": CONDITION_LABELS,
                "tag_presets": TAG_PRESETS,
                "fit_presets": FIT_PRESETS,
                "couriers": SHIPPING_COURIERS,
                "sizes": {
                    "top": TOP_SIZES,
                    "bottom": BOTTOM_SIZES,
                    "shoe": SHOE_SIZES,
                    "accessory": ACCESSORY_SIZES,
                },
                "min_photos": MIN_LISTING_PHOTOS,
                "max_photos": MAX_LISTING_PHOTOS,
                "max_video_mb": 5,
            },
            "auth": {
                "provider": "Google via Supabase Auth",
                "signed_in": viewer.signed_in,
                "role": viewer.role,
            },
            "viewer": {
                "signed_in": viewer.signed_in,
                "role": viewer.role,
                "is_seller": viewer.is_seller,
                "is_admin": viewer.is_admin,
            },
            "customer": viewer.customer_dict(),
            # Bank details are returned only to the seller who owns them.
            "active_seller": viewer.seller.to_dict(include_bank=True) if viewer.is_seller else None,
            "sellers": ranked_sellers,
            "carousel": {
                "new_drops_and_grails": {
                    "week_key": week_key,
                    "drops": [d for d in drops if d["is_published"]],
                    "items": listings_data[:6],
                },
                "rare_grails": {
                    "week_key": week_key,
                    "items": rare_grails,
                },
                "top_sellers": {
                    "week_key": week_key,
                    "sellers": ranked_sellers[:4],
                },
                "top_customers": spotlights,
                "live_bids": live_bids,
            },
            "daily_browsing": {
                "day_key": day_key,
                "men": men_items,
                "women": women_items,
            },
            "listings": listings_data,
            "drops": drops,
            "policies": policies,
        })
    finally:
        db.close()


async def api_list_listings(request: Request):
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        q = (request.query_params.get("q") or "").strip().lower()
        gender = request.query_params.get("gender") or ""
        category = request.query_params.get("category") or ""
        size = request.query_params.get("size") or ""
        status = request.query_params.get("status") or "active"
        rare_only = request.query_params.get("rare_grail") == "true"
        seller_param = request.query_params.get("seller_id")
        seller_id = _int(seller_param)
        if seller_param and seller_id is None:
            return err("Invalid seller id.", 400)
        if status != "active" and not (viewer.is_seller and seller_id == viewer.seller.id):
            return err("Only the store owner can view draft or sold listings.", 403)

        query = db.query(Listing)
        if status != "all":
            query = query.filter(Listing.status == status)
        if gender:
            query = query.filter(Listing.gender == gender)
        if category:
            query = query.filter(Listing.category == category)
        if size:
            query = query.filter(Listing.size == size)
        if seller_id is not None:
            query = query.filter(Listing.seller_id == seller_id)
        if rare_only:
            query = query.filter(Listing.is_rare_grail.is_(True))

        items = [l.to_dict() for l in query.order_by(Listing.created_at.desc()).all()]
        if q:
            items = [
                l for l in items
                if q in l["title"].lower()
                or q in l["category"].lower()
                or q in l["seller_name"].lower()
                or any(q in t.lower() for t in l["tags"])
            ]
        return JSONResponse({"listings": items})
    finally:
        db.close()


async def api_get_listing(request: Request):
    listing_id = int(request.path_params["listing_id"])
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        item = db.query(Listing).filter(Listing.id == listing_id).first()
        if not item or (item.status != "active" and not _owns_listing(viewer, item)):
            return err("Listing not found", 404)
        return JSONResponse({"listing": item.to_dict()})
    finally:
        db.close()


# ---------- seller listings ----------

async def api_create_listing(request: Request):
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.is_seller:
            return err("Only sellers can add listings.", 403)
        data = await request.json()
        photos = data.get("photos") or []
        if not isinstance(photos, list) or not all(_safe_url(p) for p in photos):
            return err("Photo links must be secure (https) image links.", 400)
        if data.get("video_url") and not _safe_url(data.get("video_url")):
            return err("Video link must be a secure (https) link.", 400)
        title = str(data.get("title") or "").strip()
        description = str(data.get("description") or "")
        if not title or len(title) > TITLE_MAX:
            return err(f"Title is required and can be at most {TITLE_MAX} characters.", 400)
        if len(description) > DESCRIPTION_MAX:
            return err(f"Description can be at most {DESCRIPTION_MAX} characters.", 400)
        status = data.get("status", "active")
        if len(photos) > MAX_LISTING_PHOTOS:
            return err(f"A listing can have at most {MAX_LISTING_PHOTOS} photos.", 400)
        if status == "active" and len(photos) < MIN_LISTING_PHOTOS:
            return err(f"Minimum {MIN_LISTING_PHOTOS} photos are required to publish a listing (received {len(photos)}).", 400)
        photos = [media.normalize(p) for p in photos]

        pricing_mode = data.get("pricing_mode", "fixed")
        price = float(data.get("price") or 0)
        min_bid = float(data["min_bid"]) if data.get("min_bid") not in (None, "") else None
        if pricing_mode == "bid" and not price and min_bid:
            price = min_bid

        item = Listing(
            seller_id=viewer.seller.id,
            title=title,
            is_rare_grail=bool(data.get("is_rare_grail", False)),
            gender=data["gender"],
            category=data["category"],
            condition_rating=int(data.get("condition_rating", 4)),
            size=data["size"],
            length_cm=float(data["length_cm"]) if data.get("length_cm") not in (None, "") else None,
            chest_cm=float(data["chest_cm"]) if data.get("chest_cm") not in (None, "") else None,
            waist_cm=float(data["waist_cm"]) if data.get("waist_cm") not in (None, "") else None,
            inseam_cm=float(data["inseam_cm"]) if data.get("inseam_cm") not in (None, "") else None,
            fit_notes=data.get("fit_notes", "True to size"),
            description=description,
            pricing_mode=pricing_mode,
            price=price,
            original_price=None,
            min_bid=min_bid,
            tags_json=json.dumps(data.get("tags") or []),
            photos_json=json.dumps(photos),
            primary_photo_index=int(data.get("primary_photo_index", 0)),
            video_url=media.normalize(data.get("video_url")) or None,
            status=status,
            drop_id=_valid_drop_id(db, viewer, data.get("drop_id")),
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return JSONResponse({"listing": item.to_dict()}, status_code=201)
    except (KeyError, TypeError, ValueError):
        db.rollback()
        return err("Please check the listing form (title, gender, category, size, price) and try again.", 400)
    finally:
        db.close()


async def api_update_listing(request: Request):
    listing_id = int(request.path_params["listing_id"])
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        item = db.query(Listing).filter(Listing.id == listing_id).first()
        if not item:
            return err("Listing not found", 404)
        if not _owns_listing(viewer, item):
            return err("You can only edit your own listings.", 403)
        data = await request.json()

        if "photos" in data and not (isinstance(data["photos"], list) and all(_safe_url(p) for p in data["photos"])):
            return err("Photo links must be secure (https) image links.", 400)
        if data.get("video_url") and not _safe_url(data.get("video_url")):
            return err("Video link must be a secure (https) link.", 400)

        if "title" in data:
            title = str(data["title"] or "").strip()
            if not title or len(title) > TITLE_MAX:
                return err(f"Title is required and can be at most {TITLE_MAX} characters.", 400)
        if "description" in data and len(str(data["description"] or "")) > DESCRIPTION_MAX:
            return err(f"Description can be at most {DESCRIPTION_MAX} characters.", 400)

        photos = data.get("photos", _loads(item.photos_json, []))
        photos = [media.normalize(p) for p in photos]
        status = data.get("status", item.status)
        if len(photos) > MAX_LISTING_PHOTOS:
            return err(f"A listing can have at most {MAX_LISTING_PHOTOS} photos.", 400)
        if status == "active" and len(photos) < MIN_LISTING_PHOTOS:
            return err(f"Minimum {MIN_LISTING_PHOTOS} photos are required for an active listing.", 400)

        # Automatic discount detection when seller lowers a fixed price
        new_mode = data.get("pricing_mode", item.pricing_mode)
        if "price" in data and data["price"] not in (None, ""):
            new_price = float(data["price"])
            if new_mode == "fixed" and item.price and new_price < item.price:
                item.original_price = max(item.original_price or 0.0, item.price)
            elif new_mode == "fixed" and item.original_price and new_price >= item.original_price:
                item.original_price = None
            item.price = new_price

        for field in ("gender", "category", "size", "fit_notes", "description"):
            if field in data:
                setattr(item, field, data[field])
        if "title" in data:
            item.title = str(data["title"] or "").strip()
        if "video_url" in data:
            item.video_url = media.normalize(data["video_url"]) or None
        if "is_rare_grail" in data:
            item.is_rare_grail = bool(data["is_rare_grail"])
        if "condition_rating" in data:
            item.condition_rating = int(data["condition_rating"])
        for num_field in ("length_cm", "chest_cm", "waist_cm", "inseam_cm", "min_bid"):
            if num_field in data:
                val = data[num_field]
                setattr(item, num_field, float(val) if val not in (None, "") else None)
        item.pricing_mode = new_mode
        if "tags" in data:
            item.tags_json = json.dumps(data["tags"])
        if "photos" in data:
            item.photos_json = json.dumps(photos)
        if "primary_photo_index" in data:
            item.primary_photo_index = int(data["primary_photo_index"])
        if "drop_id" in data:
            item.drop_id = _valid_drop_id(db, viewer, data["drop_id"])
        item.status = status

        db.commit()
        db.refresh(item)
        return JSONResponse({"listing": item.to_dict()})
    except (KeyError, TypeError, ValueError):
        db.rollback()
        return err("Please check the listing form and try again.", 400)
    finally:
        db.close()


async def api_delete_listing(request: Request):
    listing_id = int(request.path_params["listing_id"])
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        item = db.query(Listing).filter(Listing.id == listing_id).first()
        if not item:
            return err("Listing not found", 404)
        if not _owns_listing(viewer, item):
            return err("You can only delete your own listings.", 403)
        urls = _loads(item.photos_json, []) + [item.video_url]
        db.delete(item)
        db.commit()
        await run_in_threadpool(delete_listing_media, db, urls)
        return JSONResponse({"deleted": True})
    finally:
        db.close()


# ---------- bidding and checkout (signed-in customers only) ----------

async def api_place_bid(request: Request):
    listing_id = int(request.path_params["listing_id"])
    data = await request.json()
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.signed_in:
            return err("Please sign in to place a bid.", 401)
        item = db.query(Listing).filter(Listing.id == listing_id).first()
        if not item or item.pricing_mode != "bid":
            return err("Bidding is not active on this item.", 400)
        if item.status != "active":
            return err("This piece is no longer available.", 400)
        if viewer.is_seller and item.seller_id == viewer.seller.id:
            return err("You can't bid on your own listing.", 400)
        try:
            amount = float(data.get("amount") or 0)
        except (TypeError, ValueError):
            return err("Please enter a valid bid amount.", 400)
        min_allowed = item.min_bid or item.price or 0
        highest = max([b.amount for b in item.bids], default=0)
        if amount < min_allowed:
            return err(f"Bid must be at least ₹{min_allowed:,.0f}.", 400)
        if amount <= highest:
            return err(f"Bid must exceed current highest bid of ₹{highest:,.0f}.", 400)

        bid = Bid(
            listing_id=item.id,
            customer_id=viewer.customer.id,
            customer_name=viewer.customer.name,
            amount=amount,
            status="active",
        )
        db.add(bid)
        item.price = amount
        db.commit()
        db.refresh(item)
        return JSONResponse({"listing": item.to_dict()}, status_code=201)
    finally:
        db.close()


async def api_accept_bid(request: Request):
    listing_id = int(request.path_params["listing_id"])
    bid_id = int(request.path_params["bid_id"])
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        item = db.query(Listing).filter(Listing.id == listing_id).first()
        if not item:
            return err("Listing or bid not found.", 404)
        if not _owns_listing(viewer, item):
            return err("You can only accept bids on your own listings.", 403)
        bid = db.query(Bid).filter(Bid.id == bid_id, Bid.listing_id == listing_id).first()
        if not bid:
            return err("Listing or bid not found.", 404)
        if bid.status != "active" or item.status != "active":
            return err("This bid can no longer be accepted.", 400)

        bid.status = "accepted"
        for other in item.bids:
            if other.id != bid.id:
                other.status = "declined"
        item.status = "sold"
        item.price = bid.amount

        customer = db.get(Customer, bid.customer_id) if bid.customer_id else None
        photos = _loads(item.photos_json, [])
        idx = item.primary_photo_index or 0
        photo = photos[idx] if 0 <= idx < len(photos) else (photos[0] if photos else "")
        order = Order(
            order_number=f"ORD-{uuid.uuid4().hex[:6].upper()}",
            seller_id=item.seller_id,
            customer_id=customer.id if customer else None,
            customer_name=bid.customer_name,
            customer_phone=customer.phone if customer else "",
            customer_email=customer.email if customer else "",
            shipping_address=customer.shipping_address if customer else "",
            items_json=json.dumps([{
                "listing_id": item.id,
                "title": item.title,
                "photo": photo,
                "price": bid.amount,
                "quantity": 1,
                "size": item.size,
            }]),
            total_quantity=1,
            total_amount=bid.amount,
            status="Pending",
        )
        db.add(order)
        db.commit()
        db.refresh(item)
        return JSONResponse({"listing": item.to_dict(), "order": order.to_dict()})
    finally:
        db.close()


async def api_list_orders(request: Request):
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        seller_id = _int(request.query_params.get("seller_id"))
        customer_id = _int(request.query_params.get("customer_id"))
        status = request.query_params.get("status")
        query = db.query(Order)
        if seller_id is not None:
            if not (viewer.is_seller and viewer.seller.id == seller_id):
                return err("You can only view orders for your own store.", 403)
            query = query.filter(Order.seller_id == seller_id)
        elif customer_id is not None:
            if not (viewer.signed_in and viewer.customer.id == customer_id):
                return err("You can only view your own orders.", 403)
            query = query.filter(Order.customer_id == customer_id)
        else:
            if not viewer.signed_in:
                return err("Please sign in to view your orders.", 401)
            query = query.filter(Order.customer_id == viewer.customer.id)
        if status:
            query = query.filter(Order.status == status)
        orders = [o.to_dict() for o in query.order_by(Order.created_at.desc()).all()]
        return JSONResponse({"orders": orders})
    finally:
        db.close()


async def api_create_order(request: Request):
    data = await request.json()
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.signed_in:
            return err("Please sign in to place an order.", 401)
        customer = viewer.customer
        items = data.get("items") or []
        if not items:
            return err("Shopping bag is empty.", 400)

        # Group items by seller. Thrift pieces are one-of-one, so each listing is bought once.
        by_seller = {}
        seen = set()
        for entry in items:
            lid = int(entry["listing_id"])
            if lid in seen:
                continue
            seen.add(lid)
            listing = db.query(Listing).filter(Listing.id == lid).first()
            if not listing:
                return err("An item in your bag no longer exists. Please remove it.", 400)
            if listing.status != "active":
                return err(f"'{listing.title}' is no longer available. Please remove it from your bag.", 400)
            if listing.pricing_mode == "bid":
                return err(f"'{listing.title}' is sold by bidding, not by checkout.", 400)
            if viewer.is_seller and listing.seller_id == viewer.seller.id:
                return err(f"You can't buy your own listing '{listing.title}'.", 400)
            by_seller.setdefault(listing.seller_id, []).append(listing)

        if not by_seller:
            return err("Shopping bag is empty.", 400)

        created_orders = []
        for sid, listings in by_seller.items():
            order_num = f"ORD-{uuid.uuid4().hex[:6].upper()}"
            order_items = []
            total_amt = 0.0
            for listing in listings:
                photos = _loads(listing.photos_json, [])
                idx = listing.primary_photo_index or 0
                photo = photos[idx] if 0 <= idx < len(photos) else (photos[0] if photos else "")
                order_items.append({
                    "listing_id": listing.id,
                    "title": listing.title,
                    "photo": photo,
                    "price": listing.price,
                    "quantity": 1,
                    "size": listing.size,
                })
                total_amt += listing.price or 0.0
                listing.status = "sold"

            payment = PaymentGatewayAdapter.create_checkout_intent(total_amt, order_num)
            order = Order(
                order_number=order_num,
                seller_id=sid,
                customer_id=customer.id,
                customer_name=data.get("customer_name") or customer.name,
                customer_phone=data.get("customer_phone") or customer.phone,
                customer_email=data.get("customer_email") or customer.email,
                shipping_address=data.get("shipping_address") or customer.shipping_address,
                items_json=json.dumps(order_items),
                total_quantity=len(order_items),
                total_amount=total_amt,
                status="Pending",
            )
            db.add(order)
            db.flush()
            created_orders.append({"order": order.to_dict(), "payment": payment})

        db.commit()
        return JSONResponse({"orders": created_orders}, status_code=201)
    except (KeyError, TypeError, ValueError):
        db.rollback()
        return err("Your bag could not be read. Please refresh and try again.", 400)
    finally:
        db.close()


async def api_order_transition(request: Request):
    order_id = int(request.path_params["order_id"])
    action = request.path_params["action"]
    data = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order or not viewer.is_seller or order.seller_id != viewer.seller.id:
            return err("Order not found", 404)

        allowed_from = {"accept": "Pending", "refuse": "Pending", "ship": "Processing", "deliver": "Shipped"}
        if action not in allowed_from:
            return err("Unknown order action", 400)
        if order.status != allowed_from[action]:
            return err(f"This order is {order.status}, so it can't be updated this way.", 400)

        if action == "accept":
            order.status = "Processing"
        elif action == "refuse":
            order.status = "Cancelled"
        elif action == "ship":
            courier = (data.get("shipping_service") or "").strip()
            awb = (data.get("tracking_awb") or "").strip()
            if not courier or not awb:
                return err("Shipping service and Tracking/AWB number are required.", 400)
            order.shipping_service = courier
            order.tracking_awb = awb
            order.status = "Shipped"
        elif action == "deliver":
            order.status = "Delivered"
            seller = db.query(Seller).filter(Seller.id == order.seller_id).first()
            if seller:
                seller.sales_count = (seller.sales_count or 0) + 1
                seller.pending_payout = (seller.pending_payout or 0.0) + (order.total_amount or 0.0)

        db.commit()
        db.refresh(order)
        return JSONResponse({"order": order.to_dict()})
    finally:
        db.close()


# ---------- seller store, payouts and drops ----------

async def api_update_seller(request: Request):
    seller_id = int(request.path_params["seller_id"])
    data = await request.json()
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.is_seller or viewer.seller.id != seller_id:
            return err("You can only edit your own store.", 403)
        seller = db.query(Seller).filter(Seller.id == seller_id).first()
        if not seller:
            return err("Seller not found", 404)
        if "store_name" in data:
            store_name = str(data["store_name"] or "").strip()
            if not 1 <= len(store_name) <= 120:
                return err("Store name must be between 1 and 120 characters.", 400)
            seller.store_name = store_name
        if "bio" in data:
            if len(str(data["bio"] or "")) > 500:
                return err("Bio can be at most 500 characters.", 400)
            seller.bio = data["bio"] or ""
        if "pfp_url" in data:
            if data["pfp_url"] and not _safe_url(data["pfp_url"]):
                return err("Profile picture link must be a secure (https) link.", 400)
            seller.pfp_url = media.normalize(data["pfp_url"] or "")
        if "phone" in data:
            phone = clean_phone(data["phone"])
            if phone is None:
                return err("Phone number must be exactly 10 digits (you may add +91).", 400)
            seller.phone = phone

        verification = None
        if any(k in data for k in ("bank_holder", "account_number", "ifsc_code")):
            holder = data.get("bank_holder", seller.bank_holder)
            account = data.get("account_number", seller.account_number)
            ifsc = data.get("ifsc_code", seller.ifsc_code)
            verification = PaymentGatewayAdapter.verify_bank_account(holder or "", account or "", ifsc or "")
            if not verification["verified"]:
                db.rollback()
                return err(verification["message"], 400)
            seller.bank_holder = holder.strip()
            seller.account_number = account.strip().replace(" ", "")
            seller.ifsc_code = ifsc.strip().upper()

        db.commit()
        db.refresh(seller)
        return JSONResponse({"seller": seller.to_dict(include_bank=True), "verification": verification})
    finally:
        db.close()


async def api_seller_payouts(request: Request):
    seller_id = int(request.path_params["seller_id"])
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.is_seller or viewer.seller.id != seller_id:
            return err("You can only view your own payouts.", 403)
        seller = db.query(Seller).filter(Seller.id == seller_id).first()
        if not seller:
            return err("Seller not found", 404)
        payouts = [p.to_dict() for p in db.query(Payout).filter(Payout.seller_id == seller_id).order_by(Payout.created_at.desc()).all()]
        return JSONResponse({
            "pending_payout": round(seller.pending_payout or 0.0, 2),
            "total_payouts": round(seller.total_payouts or 0.0, 2),
            "payouts": payouts,
        })
    finally:
        db.close()


async def api_drops(request: Request):
    db = SessionLocal()
    try:
        if request.method == "GET":
            drops = [d.to_dict() for d in db.query(Drop).order_by(Drop.created_at.desc()).all()]
            return JSONResponse({"drops": drops})

        viewer = _viewer(request, db)
        if not viewer.is_seller:
            return err("Only sellers can create drops.", 403)
        data = await request.json()
        release_mode = data.get("release_mode", "now")
        wanted_ids = [_int(x) for x in (data.get("item_ids") or [])]
        owned_ids = [
            l.id for l in db.query(Listing).filter(
                Listing.seller_id == viewer.seller.id,
                Listing.id.in_([i for i in wanted_ids if i is not None]),
            ).all()
        ] if wanted_ids else []
        drop = Drop(
            seller_id=viewer.seller.id,
            title=str(data["title"]).strip(),
            description=data.get("description", ""),
            item_ids_json=json.dumps(owned_ids),
            release_mode=release_mode,
            scheduled_at=data.get("scheduled_at"),
            is_published=(release_mode == "now"),
        )
        db.add(drop)
        db.commit()
        db.refresh(drop)
        return JSONResponse({"drop": drop.to_dict()}, status_code=201)
    except (KeyError, TypeError, ValueError):
        db.rollback()
        return err("Please enter a drop title.", 400)
    finally:
        db.close()


# ---------- customer account ----------

async def api_update_customer(request: Request):
    data = await request.json()
    if data.get("is_signed_in") is False:
        # Sign out: revoke the session on Supabase and clear the cookies on this response.
        await run_in_threadpool(revoke_session, request.cookies.get(ACCESS_COOKIE))
        request.scope["gc_clear_session"] = True
        return JSONResponse({"customer": dict(GUEST_CUSTOMER)})

    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.signed_in:
            return err("Please sign in with Google first.", 401)
        customer = viewer.customer
        if "name" in data:
            name_val = str(data["name"] or "").strip()
            if not name_val or len(name_val) > 80:
                return err("Name must be between 1 and 80 characters.", 400)
            customer.name = name_val
        if "phone" in data:
            phone = clean_phone(data["phone"])
            if phone is None:
                return err("Phone number must be exactly 10 digits (you may add +91).", 400)
            customer.phone = phone
        if "email" in data:
            email = str(data["email"] or "").strip()
            if not EMAIL_RE.fullmatch(email) or len(email) > 160:
                return err("Please enter a valid email address.", 400)
            customer.email = email
        if "shipping_address" in data:
            address = str(data["shipping_address"] or "").strip()
            if not 10 <= len(address) <= 250:
                return err("Shipping address must be between 10 and 250 characters.", 400)
            customer.shipping_address = address
        if "pfp_url" in data:
            if data["pfp_url"] and not _safe_url(data["pfp_url"]):
                return err("Profile picture link must be a secure (https) link.", 400)
            customer.pfp_url = media.normalize(data["pfp_url"] or "")
        if "saved_addresses" in data:
            customer.saved_addresses_json = json.dumps(data["saved_addresses"])
        if "size_preferences" in data:
            customer.size_preferences_json = json.dumps(data["size_preferences"])
        db.commit()
        db.refresh(customer)
        return JSONResponse({"customer": viewer.customer_dict()})
    finally:
        db.close()


# ---------- uploads ----------

async def api_upload_media(request: Request):
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
    finally:
        db.close()
    if not viewer.signed_in:
        return err("Please sign in to upload files.", 401)

    form = await request.form()
    kind = form.get("kind", "image")
    uploaded = form.get("file")
    if not uploaded:
        return err("No file provided", 400)
    content = await uploaded.read()
    try:
        if kind == "video":
            ref = await run_in_threadpool(media.save_video, content, uploaded.filename or "")
        else:
            ref = await run_in_threadpool(media.save_image, content)
    except media.MediaError as exc:
        return err(str(exc), 400)
    except Exception:
        logger.exception("Upload failed")
        return err("Upload failed. Please try again.", 502)
    return JSONResponse({"url": media.resolve(ref), "kind": kind})


async def api_upload_policy_pdf(request: Request):
    slug = request.path_params["slug"]
    db = SessionLocal()
    try:
        viewer = _viewer(request, db)
        if not viewer.is_admin:
            return err("Only the site admin can upload policy PDFs.", 403)
        doc = db.query(PolicyDocument).filter(PolicyDocument.slug == slug).first()
        if not doc:
            return err("Policy document not found", 404)
        form = await request.form()
        uploaded = form.get("file")
        if not uploaded:
            return err("No PDF file provided", 400)
        content = await uploaded.read()
        try:
            ref = await run_in_threadpool(media.save_pdf, content, uploaded.filename or "")
        except media.MediaError as exc:
            return err(str(exc), 400)
        except Exception:
            logger.exception("PDF upload failed")
            return err("Upload failed. Please try again.", 502)
        doc.pdf_url = ref
        doc.pdf_filename = uploaded.filename
        db.commit()
        db.refresh(doc)
        return JSONResponse({"policy": doc.to_dict()})
    finally:
        db.close()


# ---------- sign-in routes and housekeeping ----------

async def auth_google(request: Request):
    return google_login_response()


async def auth_callback(request: Request):
    return await run_in_threadpool(google_callback_response, request)


async def auth_logout(request: Request):
    await run_in_threadpool(revoke_session, request.cookies.get(ACCESS_COOKIE))
    return clear_session_cookies(RedirectResponse("/", status_code=302))


async def api_cleanup(request: Request):
    """Deletes old sold-listing photos. Call it daily with the header X-Cleanup-Token (see README)."""
    if not config.CLEANUP_TOKEN or request.headers.get("x-cleanup-token") != config.CLEANUP_TOKEN:
        return err("Not found", 404)
    db = SessionLocal()
    try:
        result = await run_in_threadpool(purge_expired_photos, db)
        return JSONResponse({"ok": True, **result})
    finally:
        db.close()


async def spa_index(request: Request):
    return FileResponse(STATIC_DIR / "index.html")


routes = [
    Route("/auth/google", auth_google, methods=["GET"]),
    Route("/auth/callback", auth_callback, methods=["GET"]),
    Route("/auth/logout", auth_logout, methods=["GET"]),
    Route("/internal/cleanup", api_cleanup, methods=["POST"]),
    Route("/api/bootstrap", api_bootstrap, methods=["GET"]),
    Route("/api/listings", api_list_listings, methods=["GET"]),
    Route("/api/listings", api_create_listing, methods=["POST"]),
    Route("/api/listings/{listing_id:int}", api_get_listing, methods=["GET"]),
    Route("/api/listings/{listing_id:int}", api_update_listing, methods=["PUT"]),
    Route("/api/listings/{listing_id:int}", api_delete_listing, methods=["DELETE"]),
    Route("/api/listings/{listing_id:int}/bids", api_place_bid, methods=["POST"]),
    Route("/api/listings/{listing_id:int}/bids/{bid_id:int}/accept", api_accept_bid, methods=["POST"]),
    Route("/api/orders", api_list_orders, methods=["GET"]),
    Route("/api/orders", api_create_order, methods=["POST"]),
    Route("/api/orders/{order_id:int}/{action:str}", api_order_transition, methods=["POST"]),
    Route("/api/sellers/{seller_id:int}", api_update_seller, methods=["PUT"]),
    Route("/api/sellers/{seller_id:int}/payouts", api_seller_payouts, methods=["GET"]),
    Route("/api/drops", api_drops, methods=["GET", "POST"]),
    Route("/api/customer", api_update_customer, methods=["PUT"]),
    Route("/api/upload/media", api_upload_media, methods=["POST"]),
    Route("/api/policies/{slug:str}/pdf", api_upload_policy_pdf, methods=["POST"]),
    Mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static"),
    Route("/", spa_index, methods=["GET"]),
    Route("/{path:path}", spa_index, methods=["GET"]),
]

app = Starlette(debug=False, routes=routes, lifespan=lifespan)
app.add_middleware(BaseHTTPMiddleware, dispatch=session_middleware)
