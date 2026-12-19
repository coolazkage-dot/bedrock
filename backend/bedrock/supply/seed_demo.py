"""Clearly labelled demonstration catalogue for BEDROCK SUPPLY.

Every supplier and product created here is marked is_demo=True and price_status="demo".
The names start with "DEMO ... (sample)". This is NOT real supplier information and
NOT verified market data. It is only created when an administrator calls the seed endpoint.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .categories import ensure_categories
from .models import (InventoryRecord, PriceHistory, Product, Supplier, now)
from .pricing import iso

SOURCE = "BEDROCK demonstration catalogue (not verified market data)"

DEMO_SUPPLIERS = [
    {
        "business_name": "DEMO Harare Building Supplies (sample)", "kind": "building_material_wholesaler",
        "town": "Harare", "service_areas": ["Harare", "Marondera", "Chinhoyi", "Bindura"],
        "description": "Sample catalogue for demonstration only. Not a real business.",
        "contact_email": "demo.harare@example.invalid", "contact_phone": "+263 000 000 001",
        "delivery_services": "Sample: delivery within Harare (not a real service).",
        "delivery_options": ["pickup", "local_delivery"],
    },
    {
        "business_name": "DEMO Bulawayo Hardware Centre (sample)", "kind": "hardware_store",
        "town": "Bulawayo", "service_areas": ["Bulawayo", "Gwanda", "Beitbridge"],
        "description": "Sample catalogue for demonstration only. Not a real business.",
        "contact_email": "demo.bulawayo@example.invalid", "contact_phone": "+263 000 000 002",
        "delivery_services": "Sample: delivery within Bulawayo (not a real service).",
        "delivery_options": ["pickup", "local_delivery"],
    },
    {
        "business_name": "DEMO Gweru Roofing & Steel (sample)", "kind": "roofing_company",
        "town": "Gweru", "service_areas": ["Gweru", "Kwekwe", "Masvingo"],
        "description": "Sample catalogue for demonstration only. Not a real business.",
        "contact_email": "demo.gweru@example.invalid", "contact_phone": "+263 000 000 003",
        "delivery_services": "Sample: nationwide delivery quoted per order (not a real service).",
        "delivery_options": ["pickup", "nationwide_delivery_quoted"],
    },
    {
        "business_name": "DEMO Mutare Electrical & Solar (sample)", "kind": "electrical_supplier",
        "town": "Mutare", "service_areas": ["Mutare", "Masvingo"],
        "description": "Sample catalogue for demonstration only. Not a real business.",
        "contact_email": "demo.mutare@example.invalid", "contact_phone": "+263 000 000 004",
        "delivery_services": "Sample: pickup only (not a real service).",
        "delivery_options": ["pickup"],
    },
    {
        "business_name": "DEMO Masvingo Plumbing & Tiles (sample)", "kind": "plumbing_supplier",
        "town": "Masvingo", "service_areas": ["Masvingo", "Gweru"],
        "description": "Sample catalogue for demonstration only. Not a real business.",
        "contact_email": "demo.masvingo@example.invalid", "contact_phone": "+263 000 000 005",
        "delivery_services": "Sample: local delivery (not a real service).",
        "delivery_options": ["pickup", "local_delivery"],
    },
]

# supplier index -> product rows
# (name, brand, category, unit, package_size, price, currency, availability, tier, specs, last_updated, warranty)
DEMO_PRODUCTS = [
    (0, "DEMO Portland cement 42.5N", "SampleBrand", "cement", "bag", "50 kg bag", 11.50, "USD", "in_stock", "standard",
     {"grade": "42.5N", "weight_kg": 50}, "2026-12-10T08:00:00", "Supplier workmanship note only"),
    (0, "DEMO Face bricks", "SampleBrand", "bricks", "brick", "single brick", 0.35, "USD", "in_stock", "economy",
     {"type": "clay face brick", "size_mm": "222 x 106 x 73"}, "2026-12-08T08:00:00", ""),
    (0, "DEMO Concrete blocks 200mm", "SampleBrand", "blocks", "block", "single block", 0.90, "USD", "in_stock", "standard",
     {"size_mm": "400 x 200 x 200", "strength_mpa": 7}, "2026-12-05T08:00:00", ""),
    (0, "DEMO IBR roofing sheet 0.40mm (stale sample price)", "SampleRoof", "roofing-materials", "sheet", "0.4 mm x 2.4 m sheet",
     17.80, "USD", "in_stock", "economy", {"profile": "IBR", "thickness_mm": 0.4, "length_m": 2.4},
     "2026-06-01T08:00:00", ""),
    (0, "DEMO Ceramic floor tile 600x600", "SampleTile", "floor-tiles", "m2", "box covers 1.44 m2", 12.50, "USD", "in_stock", "standard",
     {"size_mm": "600 x 600", "material": "ceramic", "finish": "matt"}, "2026-12-12T08:00:00", "5 years on manufacturing defects (sample)"),
    (0, "DEMO Interior emulsion paint", "SamplePaint", "paint", "litre", "sold per litre", 6.50, "USD", "in_stock", "standard",
     {"type": "emulsion", "coverage_m2_per_litre": 10, "coats": 2}, "2026-12-09T08:00:00", ""),
    (0, "DEMO Deformed steel rebar Y12", "SampleSteel", "steel-reinforcement", "tonne", "sold per tonne", 980.00, "USD", "in_stock", "standard",
     {"diameter_mm": 12, "grade": "500B"}, "2026-12-07T08:00:00", "Mill certificate supplied (sample)"),
    (0, "DEMO Roofing timber 38x76mm", "SampleTimber", "timber", "m", "sold per metre", 4.20, "USD", "in_stock", "standard",
     {"section_mm": "38 x 76", "treatment": "CCA treated"}, "2026-12-06T08:00:00", ""),
    (0, "DEMO Interior door 800mm", "SampleJoinery", "doors", "unit", "door leaf only", 185.00, "USD", "in_stock", "standard",
     {"width_mm": 800, "type": "hollow core"}, "2026-12-04T08:00:00", "1 year (sample)"),
    (0, "DEMO Aluminium sliding window 1200x1200", "SampleAlu", "windows", "unit", "single window", 160.00, "USD", "low_stock", "standard",
     {"width_mm": 1200, "height_mm": 1200, "glazing": "4 mm glass"}, "2026-12-04T08:00:00", "2 years (sample)"),
    (0, "DEMO 2.5mm twin-and-earth cable", "SampleCable", "cables", "roll", "100 m roll", 58.00, "USD", "in_stock", "standard",
     {"size_mm2": 2.5, "length_m": 100}, "2026-12-03T08:00:00", ""),
    (0, "DEMO PPR water pipe 20mm", "SamplePlumb", "water-pipes", "m", "sold per metre", 2.10, "USD", "in_stock", "standard",
     {"diameter_mm": 20, "material": "PPR"}, "2026-12-03T08:00:00", "10 years (sample)"),
    (0, "DEMO Close-coupled toilet suite", "SampleSanitary", "toilets", "unit", "pan and cistern", 145.00, "USD", "in_stock", "standard",
     {"type": "close-coupled", "flush": "dual"}, "2026-12-02T08:00:00", "1 year (sample)"),

    (1, "DEMO Portland cement 32.5R", "SampleBrand", "cement", "bag", "50 kg bag", 11.10, "USD", "in_stock", "economy",
     {"grade": "32.5R", "weight_kg": 50}, "2026-12-11T08:00:00", ""),
    (1, "DEMO Common bricks", "SampleBrand", "bricks", "brick", "single brick", 0.32, "USD", "in_stock", "economy",
     {"type": "common clay brick"}, "2026-12-08T08:00:00", ""),
    (1, "DEMO Concrete blocks 150mm", "SampleBrand", "blocks", "block", "single block", 0.88, "USD", "in_stock", "economy",
     {"size_mm": "400 x 150 x 200"}, "2026-12-05T08:00:00", ""),
    (1, "DEMO Corrugated roofing sheet 0.45mm", "SampleRoof", "roofing-materials", "sheet", "0.45 mm x 3.0 m sheet", 22.40, "USD", "in_stock", "standard",
     {"profile": "corrugated", "thickness_mm": 0.45, "length_m": 3.0}, "2026-12-10T08:00:00", ""),
    (1, "DEMO Porcelain floor tile 600x600", "SampleTile", "floor-tiles", "m2", "box covers 1.44 m2", 16.90, "USD", "low_stock", "premium",
     {"size_mm": "600 x 600", "material": "porcelain", "water_absorption_pct": 0.5}, "2026-12-12T08:00:00", "10 years (sample)"),
    (1, "DEMO Roofing sheet (price on request)", "SampleRoof", "roofing-materials", "sheet", "0.5 mm x 3.0 m sheet", None, "USD", "unknown", "standard",
     {"profile": "IBR", "thickness_mm": 0.5, "note": "Supplier has not published a price"}, None, ""),
    (1, "DEMO Structural steel I-beam (price on request)", "SampleSteel", "structural-steel", "tonne", "sold per tonne", None, "USD", "unknown", "standard",
     {"section": "203 x 133", "note": "Quotation required"}, "2026-12-01T08:00:00", ""),

    (2, "DEMO IBR roofing sheet 0.40mm", "SampleRoof", "roofing-materials", "sheet", "0.40 mm x 2.4 m sheet", 18.25, "USD", "in_stock", "economy",
     {"profile": "IBR", "thickness_mm": 0.4, "length_m": 2.4}, "2026-12-12T08:00:00", ""),
    (2, "DEMO IBR roofing sheet 0.55mm", "SampleRoof", "roofing-materials", "sheet", "0.55 mm x 3.0 m sheet", 25.75, "USD", "in_stock", "premium",
     {"profile": "IBR", "thickness_mm": 0.55, "length_m": 3.0}, "2026-12-12T08:00:00", "20-year anti-corrosion warranty (sample)"),
    (2, "DEMO Concrete roof tile", "SampleTile", "roofing-materials", "m2", "sold per m2", 14.80, "USD", "in_stock", "standard",
     {"material": "concrete", "weight_kg_per_m2": 45}, "2026-12-09T08:00:00", "15 years (sample)"),
    (2, "DEMO Deformed steel rebar Y10", "SampleSteel", "steel-reinforcement", "tonne", "sold per tonne", 965.00, "USD", "in_stock", "economy",
     {"diameter_mm": 10, "grade": "500B"}, "2026-12-07T08:00:00", ""),
    (2, "DEMO Portland cement 42.5N (Gweru)", "SampleBrand", "cement", "bag", "50 kg bag", 11.80, "USD", "in_stock", "standard",
     {"grade": "42.5N", "weight_kg": 50}, "2026-12-10T08:00:00", ""),
    (2, "DEMO Clay roof tile", "SampleTile", "roofing-materials", "m2", "sold per m2", 19.50, "USD", "in_stock", "premium",
     {"material": "clay", "weight_kg_per_m2": 50}, "2026-12-09T08:00:00", "20 years (sample)"),

    (3, "DEMO Solar panel 450W", "SampleSolar", "solar-equipment", "unit", "single panel", 205.00, "USD", "in_stock", "standard",
     {"watts": 450, "type": "monocrystalline"}, "2026-12-11T08:00:00", "10-year product warranty (sample)"),
    (3, "DEMO Solar battery 5 kWh lithium", "SampleSolar", "batteries", "unit", "single battery", 640.00, "USD", "low_stock", "standard",
     {"capacity_kwh": 5, "chemistry": "LiFePO4"}, "2026-12-11T08:00:00", "5 years (sample)"),
    (3, "DEMO Hybrid inverter 5 kW", "SampleSolar", "inverters", "unit", "single inverter", 470.00, "USD", "in_stock", "standard",
     {"power_kw": 5, "type": "hybrid"}, "2026-12-11T08:00:00", "3 years (sample)"),
    (3, "DEMO LED ceiling light 12W", "SampleElec", "lighting", "unit", "single fitting", 12.00, "USD", "in_stock", "economy",
     {"watts": 12, "lumens": 1080}, "2026-12-06T08:00:00", "1 year (sample)"),

    (4, "DEMO Wall-hung basin", "SampleSanitary", "basins", "unit", "single basin", 85.00, "USD", "in_stock", "standard",
     {"width_mm": 500, "material": "ceramic"}, "2026-12-05T08:00:00", "1 year (sample)"),
    (4, "DEMO Shower mixer set", "SampleSanitary", "showers", "set", "mixer, head and rail", 120.00, "USD", "in_stock", "standard",
     {"type": "exposed mixer"}, "2026-12-05T08:00:00", "2 years (sample)"),
    (4, "DEMO Ceramic floor tile 400x400", "SampleTile", "floor-tiles", "m2", "box covers 1.6 m2", 11.90, "USD", "in_stock", "economy",
     {"size_mm": "400 x 400", "material": "ceramic"}, "2026-12-12T08:00:00", ""),
    (4, "DEMO Ceramic wall tile 300x600", "SampleTile", "wall-tiles", "m2", "box covers 1.62 m2", 9.80, "USD", "in_stock", "standard",
     {"size_mm": "300 x 600", "material": "ceramic"}, "2026-12-12T08:00:00", ""),
    (4, "DEMO PPR water pipe 25mm", "SamplePlumb", "water-pipes", "m", "sold per metre", 2.60, "USD", "in_stock", "standard",
     {"diameter_mm": 25, "material": "PPR"}, "2026-12-03T08:00:00", "10 years (sample)"),
]


def seed_demo_catalogue(db: Session) -> dict:
    """Replace any old demo catalogue with a fresh, clearly labelled demonstration set."""
    ensure_categories(db)
    old_demo = list(db.scalars(select(Supplier).where(Supplier.is_demo == True)))  # noqa: E712
    old_ids = [s.id for s in old_demo]
    if old_ids:
        old_products = list(db.scalars(select(Product).where(Product.supplier_id.in_(old_ids))))
        for p in old_products:
            record = db.get(InventoryRecord, p.id)
            if record:
                db.delete(record)
            for history in db.scalars(select(PriceHistory).where(PriceHistory.product_id == p.id)):
                db.delete(history)
            db.delete(p)
        for s in old_demo:
            db.delete(s)
        db.commit()

    suppliers = []
    for data in DEMO_SUPPLIERS:
        supplier = Supplier(is_demo=True, verification_status="unverified", **data)
        db.add(supplier)
        db.flush()
        suppliers.append(supplier)

    created = 0
    for row in DEMO_PRODUCTS:
        (s_index, name, brand, category, unit, package_size, price, currency, availability,
         tier, specs, last_updated, warranty) = row
        supplier = suppliers[s_index]
        product = Product(
            supplier_id=supplier.id, name=name, brand=brand, category_slug=category,
            description="Sample demonstration product. Not a real supplier offer and not verified market data.",
            specs=specs, unit=unit, package_size=package_size, price=price, currency=currency,
            availability=availability, tier=tier, price_status="demo", is_demo=True,
            source=SOURCE, source_url="", retrieved_at=now(),
            last_updated=product_dt(last_updated),
            delivery_options=", ".join(supplier.delivery_options or []), warranty=warranty,
        )
        db.add(product)
        db.flush()
        db.add(InventoryRecord(product_id=product.id, quantity_available=None,
                               status=availability, updated_at=now()))
        created += 1
    db.commit()
    return {"suppliers": len(suppliers), "products": created, "label": SOURCE,
            "warning": "Demonstration data only. Every demo supplier and product is marked is_demo=True and price_status='demo'."}


def product_dt(text):
    from .products import parse_dt
    return parse_dt(text)
