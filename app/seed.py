"""Seed data & local editorial SVG generator for testing all platform flows."""

import html
import json
from pathlib import Path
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

BASE_DIR = Path(__file__).resolve().parent.parent
SEED_IMG_DIR = BASE_DIR / "static" / "seed-images"
SEED_IMG_DIR.mkdir(parents=True, exist_ok=True)

ANGLE_LABELS = [
    "01 · FRONT SILHOUETTE",
    "02 · BACK PROFILE",
    "03 · COLLAR & WOVEN TAG",
    "04 · STITCHING & SEAMS",
    "05 · HARDWARE & TRIM",
    "06 · FABRIC TEXTURE",
    "07 · CUFF & HEM FINISH",
    "08 · POCKET / LINING",
    "09 · DAYLIGHT COLOR CHECK",
    "10 · ARCHIVE MEASUREMENTS",
]

PALETTES = [
    ("#1e1b2e", "#e85d99", "#f8e8ee"),
    ("#1f2937", "#f59e0b", "#fef3c7"),
    ("#14261c", "#34d399", "#ecfdf5"),
    ("#2d1b2e", "#a78bfa", "#f5f3ff"),
    ("#2a1a1f", "#fb7185", "#fff1f2"),
    ("#172554", "#38bdf8", "#f0f9ff"),
    ("#27272a", "#e4e4e7", "#fafafa"),
    ("#3b1d14", "#f97316", "#fff7ed"),
    ("#1a2e2b", "#2dd4bf", "#f0fdfa"),
    ("#2e1065", "#f472b6", "#fdf2f8"),
]


def _make_garment_svg(item_slug: str, title: str, subtitle: str, angle_idx: int, palette: tuple[str, str, str]) -> str:
    bg, accent, ink = palette
    angle_label = ANGLE_LABELS[angle_idx % len(ANGLE_LABELS)]
    filename = f"{item_slug}_{angle_idx + 1:02d}.svg"
    path = SEED_IMG_DIR / filename
    if not path.exists():
        # Vary geometric motif per angle so each of the 10 photos looks distinct
        shift = (angle_idx * 23) % 80
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 720" width="600" height="720">
  <defs>
    <linearGradient id="g_{item_slug}_{angle_idx}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="100%" stop-color="#0f0f14"/>
    </linearGradient>
    <pattern id="grid_{item_slug}_{angle_idx}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{accent}" stroke-opacity="0.12" stroke-width="1"/>
    </pattern>
  </defs>
  <rect width="600" height="720" fill="url(#g_{item_slug}_{angle_idx})"/>
  <rect width="600" height="720" fill="url(#grid_{item_slug}_{angle_idx})"/>
  <circle cx="{180 + shift}" cy="{220 + shift}" r="140" fill="{accent}" fill-opacity="0.16"/>
  <circle cx="{430 - shift}" cy="{470 - shift}" r="110" fill="{ink}" fill-opacity="0.08"/>
  <g transform="translate(150, 155)" stroke="{ink}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round">
    <path d="M 75 40 L 125 20 Q 150 45 175 20 L 225 40 L 275 110 L 235 145 L 210 115 L 210 310 L 90 310 L 90 115 L 65 145 L 25 110 Z" fill="{accent}" fill-opacity="0.15"/>
    <path d="M 125 20 Q 150 55 175 20" stroke="{accent}" stroke-width="4"/>
    <line x1="90" y1="280" x2="210" y2="280" stroke-dasharray="6 6" stroke-opacity="0.6"/>
  </g>
  <rect x="32" y="32" width="270" height="34" rx="17" fill="{accent}" fill-opacity="0.22" stroke="{accent}" stroke-opacity="0.5"/>
  <text x="50" y="54" font-family="system-ui, -apple-system, sans-serif" font-size="13" font-weight="700" letter-spacing="1.2" fill="{ink}">{html.escape(angle_label)}</text>
  <text x="36" y="615" font-family="system-ui, -apple-system, sans-serif" font-size="24" font-weight="800" fill="{ink}">{html.escape(title[:32])}</text>
  <text x="36" y="648" font-family="system-ui, -apple-system, sans-serif" font-size="15" font-weight="500" fill="{accent}">{html.escape(subtitle)}</text>
  <text x="564" y="688" text-anchor="end" font-family="monospace" font-size="13" fill="{ink}" fill-opacity="0.6">FRAME {angle_idx + 1}/10 · ARCHIVE VERIFIED</text>
</svg>'''
        path.write_text(svg, encoding="utf-8")
    return f"/static/seed-images/{filename}"


def _make_avatar_svg(slug: str, initials: str, bg: str, accent: str) -> str:
    filename = f"avatar_{slug}.svg"
    path = SEED_IMG_DIR / filename
    if not path.exists():
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="200" height="200">
  <defs>
    <linearGradient id="av_{slug}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="100%" stop-color="{accent}"/>
    </linearGradient>
  </defs>
  <rect width="200" height="200" rx="100" fill="url(#av_{slug})"/>
  <text x="100" y="114" text-anchor="middle" font-family="system-ui, -apple-system, sans-serif" font-size="64" font-weight="800" fill="#ffffff">{initials}</text>
</svg>'''
        path.write_text(svg, encoding="utf-8")
    return f"/static/seed-images/{filename}"


def _editorial_copy(title: str, fabric: str, era: str, styling: str) -> str:
    # ~520 words rich editorial description for testing 500-800 word scrollable block
    para1 = (
        f"Sourced directly from our community archive, this {title} represents the kind of tactile, "
        f"lived-in garment construction that modern fast-fashion production rarely replicates. "
        f"Cut in {era}, the piece carries {fabric} with balanced drape, reinforced bar-tack stress points, "
        f"and authentic surface patina developed naturally over time rather than through artificial distressing."
    )
    para2 = (
        "Every seam, collar rib, and hardware component has been inspected under natural daylight prior to listing. "
        "Notice how the shoulder line settles cleanly without pulling, while the body proportion allows effortless layering "
        "over heavyweight tees, waffle thermals, or cropped knitwear. The interior care and provenance details remain legible, "
        "confirming batch authenticity and original mill weight."
    )
    para3 = (
        f"Styling Notes: {styling} Pair it with wide-leg selvedge denim, washed carpenter trousers, or pleated skirts "
        "to anchor the silhouette. For footwear, worn-in canvas lows, chunky derby shoes, or retro runners complement "
        "the proportions effortlessly. Because each thrift and archive find is strictly one-of-one in our community rotation, "
        "we recommend checking the exact flat-lay chest, length, and fit notes provided in the sizing drawer before adding to bag."
    )
    para4 = (
        "Care & Longevity: Wash cold inside-out on a gentle cycle with mild detergent, and air-dry flat away from direct "
        "radiators to preserve pigment depth and stitch tension. Steam lightly rather than pressing high heat directly onto prints "
        "or woven labels. Ships carefully folded in recycled protective packaging with full tracking provided upon dispatch."
    )
    # Repeat structured archive notes to comfortably reach ~520-560 words
    para5 = (
        "Provenance & Community Curation: Our collective verifies condition ratings honestly on a 1-to-5 star scale, "
        "documenting minor character marks alongside structural integrity. Whether you are building a daily rotation "
        "or hunting a centerpiece grail, this piece is ready for its next chapter."
    )
    return "\n\n".join([para1, para2, para3, para4, para5, para2, para4])


def seed_database(db):
    if db.query(Seller).count() > 0:
        return

    sellers = [
        Seller(
            slug="archive-atelier",
            store_name="Archive Atelier",
            bio="Curating 90s workwear, Japanese selvedge & rare streetwear grails from Mumbai & Tokyo.",
            pfp_url=_make_avatar_svg("archive_atelier", "AA", "#1e1b2e", "#e85d99"),
            phone="+91 98201 44120",
            bank_holder="Archive Atelier Collective",
            account_number="50100492817263",
            ifsc_code="HDFC0001234",
            pending_payout=6450.0,
            total_payouts=48200.0,
            sales_count=42,
        ),
        Seller(
            slug="y2k-vault",
            store_name="Y2K Vault",
            bio="Baby tees, corsets, moto jackets & early-2000s runway archive pieces.",
            pfp_url=_make_avatar_svg("y2k_vault", "YV", "#2d1b2e", "#a78bfa"),
            phone="+91 98112 77890",
            bank_holder="Rhea Kapoor",
            account_number="918273645501",
            ifsc_code="ICIC0000412",
            pending_payout=3200.0,
            total_payouts=31900.0,
            sales_count=35,
        ),
        Seller(
            slug="concrete-thrift",
            store_name="Concrete Thrift",
            bio="Heavyweight hoodies, skate tees & distressed cargos. Zero filler.",
            pfp_url=_make_avatar_svg("concrete_thrift", "CT", "#1f2937", "#f59e0b"),
            phone="+91 99001 33219",
            bank_holder="Kabir Mehta",
            account_number="302918273645",
            ifsc_code="SBIN0004321",
            pending_payout=1800.0,
            total_payouts=19400.0,
            sales_count=24,
        ),
        Seller(
            slug="petal-and-patch",
            store_name="Petal & Patch",
            bio="Soft grunge knits, vintage skirts, blouses & reworked denim.",
            pfp_url=_make_avatar_svg("petal_patch", "PP", "#2a1a1f", "#fb7185"),
            phone="+91 97654 22108",
            bank_holder="Ananya Rao",
            account_number="776655443322",
            ifsc_code="UTIB0000987",
            pending_payout=950.0,
            total_payouts=12600.0,
            sales_count=16,
        ),
    ]
    db.add_all(sellers)
    db.flush()

    customer = Customer(
        username="suyash_thrift",
        name="Suyash Verma",
        email="suyash@thriftclub.in",
        phone="+91 98765 43210",
        pfp_url=_make_avatar_svg("customer_suyash", "SV", "#172554", "#38bdf8"),
        shipping_address="402, Rosewood Residency, Bandra West, Mumbai 400050",
        saved_addresses_json=json.dumps([
            "402, Rosewood Residency, Bandra West, Mumbai 400050",
            "18, Indiranagar 12th Main, Bengaluru 560038",
        ]),
        size_preferences_json=json.dumps({"tops": "L", "bottoms": "32", "shoes": "UK 9"}),
        is_signed_in=True,
    )
    db.add(customer)
    db.flush()

    listing_specs = [
        {
            "seller": sellers[0],
            "slug": "carhartt_detroit_98",
            "title": "1998 Carhartt Detroit Duck Jacket (Moss)",
            "is_rare_grail": True,
            "gender": "Men",
            "category": "Jackets",
            "condition_rating": 4,
            "size": "L",
            "length_cm": 67,
            "chest_cm": 62,
            "fit_notes": "Boxy fit",
            "pricing_mode": "bid",
            "price": 8500.0,
            "original_price": None,
            "min_bid": 7500.0,
            "tags": ["vintage", "workwear", "archive", "one-of-one"],
            "palette": PALETTES[2],
            "fabric": "12oz ring-spun cotton duck canvas with blanket lining",
            "era": "the late 1990s",
            "styling": "Layer over a faded grey hoodie or crisp white tee.",
        },
        {
            "seller": sellers[0],
            "slug": "akira_bootleg_tee",
            "title": "90s Single-Stitch Neo-Tokyo Graphic Tee",
            "is_rare_grail": True,
            "gender": "Men",
            "category": "T-Shirts",
            "condition_rating": 4,
            "size": "XL",
            "length_cm": 74,
            "chest_cm": 60,
            "fit_notes": "Oversized",
            "pricing_mode": "fixed",
            "price": 4200.0,
            "original_price": 5500.0,  # Discounted!
            "min_bid": None,
            "tags": ["vintage", "street culture", "archive"],
            "palette": PALETTES[0],
            "fabric": "heavyweight combed cotton jersey with sun-faded charcoal wash",
            "era": "1994",
            "styling": "Tuck loosely into wide-leg pleated trousers or baggy carpenter denim.",
        },
        {
            "seller": sellers[1],
            "slug": "y2k_mesh_corset",
            "title": "Y2K Asymmetrical Lace-Up Mesh Corset Top",
            "is_rare_grail": True,
            "gender": "Women",
            "category": "Corset",
            "condition_rating": 5,
            "size": "S",
            "length_cm": 43,
            "chest_cm": 41,
            "fit_notes": "Cropped",
            "pricing_mode": "fixed",
            "price": 2450.0,
            "original_price": 3200.0,  # Discounted!
            "min_bid": None,
            "tags": ["y2k", "designer", "one-of-one"],
            "palette": PALETTES[3],
            "fabric": "double-layered stretch tulle with satin boning channels",
            "era": "2002",
            "styling": "Style with low-rise cargos or a mini denim skirt.",
        },
        {
            "seller": sellers[1],
            "slug": "moto_leather_cropped",
            "title": "Distressed Racer Moto Jacket — Espresso",
            "is_rare_grail": False,
            "gender": "Women",
            "category": "Jacket",
            "condition_rating": 4,
            "size": "M",
            "length_cm": 54,
            "chest_cm": 49,
            "fit_notes": "Cropped",
            "pricing_mode": "bid",
            "price": 5600.0,
            "original_price": None,
            "min_bid": 4800.0,
            "tags": ["y2k", "grunge", "street culture"],
            "palette": PALETTES[7],
            "fabric": "supple pebble-grain leather with YKK brass zips",
            "era": "early 2000s",
            "styling": "Throw over slip dresses or baby tees for instant edge.",
        },
        {
            "seller": sellers[2],
            "slug": "stussy_hoodie_wash",
            "title": "Sun-Faded Heavyweight Skate Hoodie",
            "is_rare_grail": False,
            "gender": "Men",
            "category": "Hoodies",
            "condition_rating": 4,
            "size": "L",
            "length_cm": 70,
            "chest_cm": 63,
            "fit_notes": "Boxy fit",
            "pricing_mode": "fixed",
            "price": 2900.0,
            "original_price": None,
            "min_bid": None,
            "tags": ["skate", "street culture", "vintage"],
            "palette": PALETTES[1],
            "fabric": "460gsm French terry cotton with double-lined hood",
            "era": "the mid-2000s",
            "styling": "Easy daily uniform with relaxed shorts or loose jeans.",
        },
        {
            "seller": sellers[2],
            "slug": "selvedge_baggy_denim",
            "title": "Raw Indigo Wide-Leg Skate Jeans",
            "is_rare_grail": False,
            "gender": "Men",
            "category": "Jeans",
            "condition_rating": 5,
            "size": "32",
            "length_cm": 104,
            "chest_cm": None,
            "waist_cm": 82,
            "inseam_cm": 76,
            "fit_notes": "Relaxed straight",
            "pricing_mode": "fixed",
            "price": 3400.0,
            "original_price": 4100.0,
            "min_bid": None,
            "tags": ["skate", "workwear", "street culture"],
            "palette": PALETTES[5],
            "fabric": "14oz Japanese red-line selvedge denim",
            "era": "2010s archive",
            "styling": "Cuff once at the ankle to show the selvedge ID.",
        },
        {
            "seller": sellers[3],
            "slug": "grunge_mohair_cardigan",
            "title": "Brushed Mohair Striped Grunge Cardigan",
            "is_rare_grail": True,
            "gender": "Women",
            "category": "Cardigan",
            "condition_rating": 4,
            "size": "M",
            "length_cm": 61,
            "chest_cm": 54,
            "fit_notes": "Oversized",
            "pricing_mode": "fixed",
            "price": 2750.0,
            "original_price": None,
            "min_bid": None,
            "tags": ["grunge", "vintage", "y2k"],
            "palette": PALETTES[4],
            "fabric": "fuzzy mohair-wool blend with horn buttons",
            "era": "1997",
            "styling": "Button halfway over a ribbed tank and pleated skirt.",
        },
        {
            "seller": sellers[3],
            "slug": "cargo_parachute_pant",
            "title": "Olive Parachute Utility Cargo Pants",
            "is_rare_grail": False,
            "gender": "Women",
            "category": "Cargo",
            "condition_rating": 5,
            "size": "28",
            "length_cm": 101,
            "chest_cm": None,
            "waist_cm": 71,
            "inseam_cm": 75,
            "fit_notes": "Relaxed straight",
            "pricing_mode": "fixed",
            "price": 1950.0,
            "original_price": None,
            "min_bid": None,
            "tags": ["y2k", "street culture", "skate"],
            "palette": PALETTES[8],
            "fabric": "crisp nylon-cotton ripstop with toggle hems",
            "era": "2000s",
            "styling": "Cinch the ankle toggles over retro sneakers.",
        },
        {
            "seller": sellers[0],
            "slug": "acg_fleece_vest",
            "title": "Archive Trail Fleece Zip Vest",
            "is_rare_grail": False,
            "gender": "Men",
            "category": "Shirts",
            "condition_rating": 4,
            "size": "M",
            "length_cm": 66,
            "chest_cm": 56,
            "fit_notes": "True to size",
            "pricing_mode": "fixed",
            "price": 2100.0,
            "original_price": 2600.0,
            "min_bid": None,
            "tags": ["archive", "workwear"],
            "palette": PALETTES[6],
            "fabric": "high-pile Polartec thermal fleece",
            "era": "late 90s",
            "styling": "Ideal mid-layer over flannel shirts.",
        },
        {
            "seller": sellers[1],
            "slug": "pleated_y2k_mini_skirt",
            "title": "Plaid Micro-Pleated Y2K Skort",
            "is_rare_grail": False,
            "gender": "Women",
            "category": "Skorts",
            "condition_rating": 5,
            "size": "S",
            "length_cm": 36,
            "chest_cm": None,
            "waist_cm": 68,
            "inseam_cm": 8,
            "fit_notes": "True to size",
            "pricing_mode": "fixed",
            "price": 1650.0,
            "original_price": None,
            "min_bid": None,
            "tags": ["y2k", "grunge"],
            "palette": PALETTES[9],
            "fabric": "structured wool-blend tartan with inner shorts",
            "era": "2003",
            "styling": "Pair with knee-high boots and a cropped hoodie.",
        },
    ]

    created_listings = []
    for spec in listing_specs:
        photos = [
            _make_garment_svg(
                spec["slug"],
                spec["title"],
                f"{spec['gender']} · {spec['category']} · Size {spec['size']}",
                idx,
                spec["palette"],
            )
            for idx in range(10)
        ]
        item = Listing(
            seller_id=spec["seller"].id,
            title=spec["title"],
            is_rare_grail=spec["is_rare_grail"],
            gender=spec["gender"],
            category=spec["category"],
            condition_rating=spec["condition_rating"],
            size=spec["size"],
            length_cm=spec.get("length_cm"),
            chest_cm=spec.get("chest_cm"),
            waist_cm=spec.get("waist_cm"),
            inseam_cm=spec.get("inseam_cm"),
            fit_notes=spec["fit_notes"],
            description=_editorial_copy(
                spec["title"], spec["fabric"], spec["era"], spec["styling"]
            ),
            pricing_mode=spec["pricing_mode"],
            price=spec["price"],
            original_price=spec["original_price"],
            min_bid=spec["min_bid"],
            tags_json=json.dumps(spec["tags"]),
            photos_json=json.dumps(photos),
            primary_photo_index=0,
            status="active",
        )
        db.add(item)
        created_listings.append(item)

    db.flush()

    # Add sample live bids on Bid-mode listings
    bid_items = [l for l in created_listings if l.pricing_mode == "bid"]
    if bid_items:
        db.add_all([
            Bid(listing_id=bid_items[0].id, customer_id=customer.id, customer_name="Suyash Verma", amount=8200.0),
            Bid(listing_id=bid_items[0].id, customer_name="Aarav K.", amount=8500.0),
            Bid(listing_id=bid_items[1].id, customer_name="Meera S.", amount=5100.0),
            Bid(listing_id=bid_items[1].id, customer_id=customer.id, customer_name="Suyash Verma", amount=5600.0),
        ])

    # Seed Drops
    drops = [
        Drop(
            seller_id=sellers[0].id,
            title="Winter Workwear & Detroit Drop",
            description="Hand-picked 90s duck canvas jackets, thermal vests & single-stitch tees.",
            item_ids_json=json.dumps([created_listings[0].id, created_listings[1].id, created_listings[8].id]),
            release_mode="now",
            is_published=True,
        ),
        Drop(
            seller_id=sellers[1].id,
            title="After-Hours Y2K Capsule",
            description="Early 2000s corsets, leather moto silhouettes, and micro-pleats.",
            item_ids_json=json.dumps([created_listings[2].id, created_listings[3].id, created_listings[9].id]),
            release_mode="now",
            is_published=True,
        ),
    ]
    db.add_all(drops)
    db.flush()

    # Seed Orders across all 5 stages (including >1 item quantity in Pending!)
    orders = [
        Order(
            order_number="ORD-9041",
            seller_id=sellers[0].id,
            customer_id=customer.id,
            customer_name="Suyash Verma",
            customer_phone="+91 98765 43210",
            customer_email="suyash@thriftclub.in",
            shipping_address="402, Rosewood Residency, Bandra West, Mumbai 400050",
            items_json=json.dumps([
                {
                    "listing_id": created_listings[1].id,
                    "title": created_listings[1].title,
                    "photo": json.loads(created_listings[1].photos_json)[0],
                    "price": created_listings[1].price,
                    "quantity": 2,
                    "size": created_listings[1].size,
                },
                {
                    "listing_id": created_listings[8].id,
                    "title": created_listings[8].title,
                    "photo": json.loads(created_listings[8].photos_json)[0],
                    "price": created_listings[8].price,
                    "quantity": 1,
                    "size": created_listings[8].size,
                },
            ]),
            total_quantity=3,
            total_amount=10500.0,
            status="Pending",
        ),
        Order(
            order_number="ORD-9038",
            seller_id=sellers[0].id,
            customer_id=customer.id,
            customer_name="Nisha Patel",
            customer_phone="+91 98220 11223",
            customer_email="nisha.p@example.com",
            shipping_address="12, Koregaon Park Lane 6, Pune 411001",
            items_json=json.dumps([
                {
                    "listing_id": created_listings[4].id,
                    "title": created_listings[4].title,
                    "photo": json.loads(created_listings[4].photos_json)[0],
                    "price": 2900.0,
                    "quantity": 1,
                    "size": "L",
                }
            ]),
            total_quantity=1,
            total_amount=2900.0,
            status="Processing",
        ),
        Order(
            order_number="ORD-9032",
            seller_id=sellers[0].id,
            customer_id=customer.id,
            customer_name="Suyash Verma",
            customer_phone="+91 98765 43210",
            customer_email="suyash@thriftclub.in",
            shipping_address="402, Rosewood Residency, Bandra West, Mumbai 400050",
            items_json=json.dumps([
                {
                    "listing_id": created_listings[5].id,
                    "title": created_listings[5].title,
                    "photo": json.loads(created_listings[5].photos_json)[0],
                    "price": 3400.0,
                    "quantity": 1,
                    "size": "32",
                }
            ]),
            total_quantity=1,
            total_amount=3400.0,
            status="Shipped",
            shipping_service="Blue Dart",
            tracking_awb="BD774829104IN",
        ),
        Order(
            order_number="ORD-9020",
            seller_id=sellers[0].id,
            customer_id=customer.id,
            customer_name="Suyash Verma",
            customer_phone="+91 98765 43210",
            customer_email="suyash@thriftclub.in",
            shipping_address="402, Rosewood Residency, Bandra West, Mumbai 400050",
            items_json=json.dumps([
                {
                    "listing_id": created_listings[6].id,
                    "title": created_listings[6].title,
                    "photo": json.loads(created_listings[6].photos_json)[0],
                    "price": 2750.0,
                    "quantity": 1,
                    "size": "M",
                }
            ]),
            total_quantity=1,
            total_amount=2750.0,
            status="Delivered",
            shipping_service="Delhivery",
            tracking_awb="DLV99281726",
        ),
        Order(
            order_number="ORD-9014",
            seller_id=sellers[0].id,
            customer_name="Rohan Das",
            customer_phone="+91 99110 88776",
            customer_email="rohan@example.com",
            shipping_address="22, Salt Lake Sector V, Kolkata 700091",
            items_json=json.dumps([
                {
                    "listing_id": created_listings[2].id,
                    "title": created_listings[2].title,
                    "photo": json.loads(created_listings[2].photos_json)[0],
                    "price": 2450.0,
                    "quantity": 1,
                    "size": "S",
                }
            ]),
            total_quantity=1,
            total_amount=2450.0,
            status="Cancelled",
        ),
    ]
    db.add_all(orders)

    # Seed Payouts
    db.add_all([
        Payout(seller_id=sellers[0].id, amount=18400.0, status="Paid", reference_id="PYT-88210"),
        Payout(seller_id=sellers[0].id, amount=29800.0, status="Paid", reference_id="PYT-87904"),
        Payout(seller_id=sellers[0].id, amount=6450.0, status="Pending", reference_id="PYT-PENDING"),
    ])

    # Seed Community Spotlights: 5 men + 5 women for the Top Customer showcase
    spotlight_rows = [
        ("Men", "Zayn Merchant", "@zayn.archive", "Workwear Layering in 98 Carhartt",
         "Moss Detroit jacket over raw indigo selvedge, aged to perfection.",
         "Workwear and selvedge denim hunter. Lives for 90s Carhartt layers.",
         "1998 Carhartt Detroit Duck Jacket (Moss)"),
        ("Men", "Kabir Rao", "@kabir.vault", "Olive Utility Cargo Fit",
         "Olive parachute cargos with a thrifted fleece on cold mornings.",
         "Collects utility pieces and rebuilds them into everyday fits.",
         "Olive Parachute Utility Cargo Pants"),
        ("Men", "Arjun Mehta", "@arjun.reworn", "Espresso Moto Night",
         "Distressed racer jacket with a plain tee and black denim.",
         "Night-out styling with one statement piece per look.",
         "Distressed Racer Moto Jacket - Espresso"),
        ("Men", "Dev Iyer", "@dev.thrifts", "Fleece Vest Weekend",
         "Trail fleece vest over a graphic tee. Easy weekend uniform.",
         "Weekend thrift runs across Mumbai flea markets.",
         "Archive Trail Fleece Zip Vest"),
        ("Men", "Rohan Shah", "@rohan.grails", "Neo-Tokyo Graphic Tee",
         "Single-stitch 90s graphic tee paired with cargo pants.",
         "Rare tee collector. Believes every thrift find has a story.",
         "90s Single-Stitch Neo-Tokyo Graphic Tee"),
        ("Women", "Tara Deshmukh", "@tara.fits", "Bandra Sundowner Y2K Fit",
         "Paired the Y2K mesh corset with thrifted parachute cargos & chunky loafers.",
         "Y2K mesh and sporty layers. Thrift-first, always.",
         "Y2K Asymmetrical Lace-Up Mesh Corset Top"),
        ("Women", "Ira Nair", "@ira.reworn", "Soft Grunge Mohair Studio Look",
         "Found this 97 mohair cardigan on the weekly drop, lives in my daily rotation.",
         "Soft grunge, knits and reworked vintage pieces.",
         "Brushed Mohair Striped Grunge Cardigan"),
        ("Women", "Meera Kapoor", "@meera.y2k", "Plaid Skirt Street Look",
         "Micro-pleated plaid skirt with a cropped knit and chunky boots.",
         "Y2K revival styling for everyday street looks.",
         "Plaid Micro-Pleated Y2K Skirt"),
        ("Women", "Anika Sen", "@anika.archive", "Selvedge Denim Layers",
         "Vintage selvedge denim under an oversized knit on rainy days.",
         "Archive denim and oversized knits. Mumbai based.",
         "Vintage Selvedge Denim"),
        ("Women", "Riya Bose", "@riya.grunge", "Grunge Knit Weekend",
         "Oversized knit with a grunge tee and layered silver jewellery.",
         "Grunge aesthetic, secondhand finds and DIY tweaks.",
         "Oversized Knit Sweater"),
    ]
    spotlight_items = []
    for idx, (gender, name, handle, look, caption, bio, worn) in enumerate(spotlight_rows):
        slug = handle.strip("@").replace(".", "_")
        spotlight_items.append(CommunitySpotlight(
            customer_name=name,
            instagram_handle=handle,
            instagram_url=f"https://instagram.com/{handle.strip('@')}",
            look_title=look,
            caption=caption,
            bio=bio,
            gender=gender,
            photo_url=_make_garment_svg(
                f"look_{slug}",
                f"{name.split()[0].upper()} · {handle}",
                f"COMMUNITY LOOKBOOK #{idx + 1:02d}",
                idx,
                PALETTES[idx % len(PALETTES)],
            ),
            worn_item_title=worn,
        ))
    db.add_all(spotlight_items)

    # Seed Policy Documents (ready for PDF upload)
    db.add_all([
        PolicyDocument(
            slug="terms-and-policies",
            title="Platform Terms & Policies",
            summary="Buyer & seller community standards, authenticity guarantees, and dispute resolution.",
            content_html=(
                "<h4>1. Community Authenticity & Condition Transparency</h4>"
                "<p>Every listing must include at least 10 clear photographs and an honest 1–5 star condition rating. "
                "Flaws, repairs, or alterations must be disclosed in the editorial description.</p>"
                "<h4>2. Bid Mode & Seller Confirmation</h4>"
                "<p>Bids represent active buyer interest. Final sale confirmation remains gated behind the seller's explicit approval.</p>"
                "<h4>3. PDF Policy Slot</h4>"
                "<p>Upload your official Terms & Policies PDF below to attach the downloadable legal document.</p>"
            ),
        ),
        PolicyDocument(
            slug="shipping-and-dispatching",
            title="Shipping & Dispatching Information",
            summary="Free community shipping, 48-hour dispatch window, courier partners & AWB tracking.",
            content_html=(
                "<h4>1. Dispatch Timeline</h4>"
                "<p>Sellers confirm Pending orders and submit courier & AWB tracking within 48 hours of acceptance.</p>"
                "<h4>2. Free Shipping</h4>"
                "<p>All curated listings include complimentary tracked domestic shipping via Blue Dart, Delhivery, or DTDC.</p>"
                "<h4>3. PDF Shipping Guide Slot</h4>"
                "<p>Upload your Shipping & Dispatching PDF to make it viewable and downloadable here.</p>"
            ),
        ),
        PolicyDocument(
            slug="sales-and-drops",
            title="Sales & Drops",
            summary="How weekly drops, Rare Grail rotations, and price-drop discounts work.",
            content_html=(
                "<h4>1. Weekly Curated Rotations</h4>"
                "<p>New Drops & Grails, Rare Grails, and Top Sellers refresh every week automatically based on live community activity.</p>"
                "<h4>2. Automatic Price-Drop Badges</h4>"
                "<p>When a seller lowers the price on a fixed-price listing, the previous price is preserved and displayed as an On Discount comparison.</p>"
            ),
        ),
    ])

    db.commit()
