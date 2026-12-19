"""Automated tests for BEDROCK SUPPLY and product intelligence.

Covers: supplier registration, product registration, search, category/location/price/availability
filters, comparisons, alternatives, missing prices, stale prices, currency handling,
quantity calculations, cost calculations, project materials, supplier quotations,
AI product recommendations, CSV ingestion and the labelled demo catalogue.
"""
import itertools

import pytest

COUNTER = itertools.count(1)


def uniq(prefix):
    return f"{prefix}{next(COUNTER)}"


def supplier_account(client, make_pro, town="Harare", kind="hardware_store", verified=False, admin=None):
    email = uniq("sup") + "@x.com"
    headers = make_pro(email, "supplier")
    body = {"business_name": "Test Suppliers " + uniq("Co"), "kind": kind, "town": town,
            "description": "Independent test supplier", "service_areas": [town],
            "contact_email": email, "contact_phone": "+263 77 000 0000",
            "delivery_services": "Local delivery", "delivery_options": ["pickup", "local_delivery"]}
    r = client.post("/supply/suppliers", json=body, headers=headers)
    assert r.status_code == 201, r.text
    supplier = r.json()
    assert supplier["verification_status"] == "unverified"
    if verified and admin:
        rv = client.post(f"/supply/admin/suppliers/{supplier['id']}/verify",
                         json={"status": "verified", "note": "checked in test"}, headers=admin)
        assert rv.status_code == 200 and rv.json()["verification_status"] == "verified"
    return headers, supplier["id"]


def make_product(client, headers, **kw):
    body = {"name": kw.pop("name", "Test product " + uniq("P")), "brand": kw.pop("brand", "TestBrand"),
            "category_slug": kw.pop("category_slug", "cement"), "unit": kw.pop("unit", "bag"),
            "package_size": kw.pop("package_size", "50 kg bag"), "price": kw.pop("price", 10.0),
            "currency": kw.pop("currency", "USD"), "availability": kw.pop("availability", "in_stock"),
            "price_status": kw.pop("price_status", "supplier_confirmed"),
            "source": kw.pop("source", "supplier_submitted"), "delivery_options": "Pickup or local delivery",
            "warranty": kw.pop("warranty", "Supplier warranty"), **kw}
    r = client.post("/supply/suppliers/mine/products", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def customer_project(client, make_user, email=None):
    headers = make_user(email or uniq("cust") + "@x.com", "homeowner")
    r = client.post("/projects", json={"name": "Test House " + uniq("H"), "town": "Harare"}, headers=headers)
    assert r.status_code == 201, r.text
    return headers, r.json()["id"]


# ---------------------------------------------------------------- 1. supplier and product registration
def test_supplier_registration_and_product_registration(client, make_user, make_pro, admin_headers):
    headers, sid = supplier_account(client, make_pro, town="Gweru", verified=True, admin=admin_headers)
    profile = client.get("/supply/suppliers/mine", headers=headers)
    assert profile.status_code == 200 and profile.json()["verification_status"] == "verified"
    assert profile.json()["contact_email"]

    product = make_product(client, headers, name="Test IBR sheet", category_slug="roofing-materials",
                           unit="sheet", package_size="0.4 mm x 2.4 m", price=18.5,
                           specs={"thickness_mm": 0.4, "profile": "IBR"}, warranty="10 years")
    for field in ("name", "brand", "category_slug", "description", "image_url", "specs", "unit",
                  "package_size", "price", "currency", "supplier", "availability", "last_updated",
                  "source", "delivery_options", "warranty", "price_status"):
        assert field in product, field
    assert product["supplier"]["id"] == sid and product["price_display"] == "USD 18.50"
    assert product["last_updated"] is not None

    detail = client.get(f"/supply/products/{product['id']}")
    assert detail.status_code == 200 and "price_history" in detail.json() and detail.json()["inventory"]

    # A customer cannot register a supplier or add products.
    customer = make_user(uniq("notsup") + "@x.com", "homeowner")
    assert client.post("/supply/suppliers", json={"business_name": "No", "town": "Harare"}, headers=customer).status_code == 403
    assert client.post("/supply/suppliers/mine/products", json={}, headers=customer).status_code == 403

    # Another supplier cannot edit this product.
    other_headers, _ = supplier_account(client, make_pro)
    assert client.patch(f"/supply/products/{product['id']}", json={"price": 1}, headers=other_headers).status_code == 403

    # Validation of fixed lists.
    bad = client.post("/supply/suppliers/mine/products", json={
        "name": "Bad unit", "category_slug": "cement", "unit": "wheelbarrow", "price": 1}, headers=headers)
    assert bad.status_code == 422
    bad_town = client.post("/supply/suppliers", json={"business_name": "Nowhere", "town": "Atlantis"},
                           headers=other_headers)
    assert bad_town.status_code in (409, 422)


# ---------------------------------------------------------------- 2. search, category, location, availability filters
def test_product_search_category_location_price_and_availability_filters(client, make_pro):
    gweru_headers, gweru_id = supplier_account(client, make_pro, town="Gweru")
    harare_headers, harare_id = supplier_account(client, make_pro, town="Harare")
    brand = "Brand" + uniq("X")
    cheap = make_product(client, gweru_headers, name="Gweru Roofing sheet", brand=brand,
                         category_slug="roofing-materials", unit="sheet", price=17.0,
                         availability="in_stock", specs={"profile": "IBR"})
    dear = make_product(client, harare_headers, name="Harare Roofing sheet", brand=brand,
                        category_slug="roofing-materials", unit="sheet", price=29.0,
                        availability="out_of_stock", specs={"profile": "corrugated"})
    cement = make_product(client, harare_headers, name="Harare Cement", category_slug="cement",
                          unit="bag", price=11.0)

    # Category filter
    cats = client.get("/supply/products", params={"category": "roofing-materials", "brand": brand}).json()
    assert {p["id"] for p in cats["products"]} == {cheap["id"], dear["id"]}
    # Location filter (supplier town)
    gweru = client.get("/supply/products", params={"category": "roofing-materials", "brand": brand, "town": "Gweru"}).json()
    assert [p["id"] for p in gweru["products"]] == [cheap["id"]]
    # Price filter and sort
    cheap_only = client.get("/supply/products", params={"brand": brand, "max_price": 20}).json()
    assert [p["id"] for p in cheap_only["products"]] == [cheap["id"]]
    ordered = client.get("/supply/products", params={"brand": brand, "sort": "price_asc"}).json()["products"]
    assert [p["id"] for p in ordered] == [cheap["id"], dear["id"]]
    # Availability filter: out of stock hidden with in_stock_only
    in_stock = client.get("/supply/products", params={"brand": brand, "in_stock_only": True}).json()["products"]
    assert [p["id"] for p in in_stock] == [cheap["id"]]
    out = client.get("/supply/products", params={"brand": brand, "availability": "out_of_stock"}).json()["products"]
    assert [p["id"] for p in out] == [dear["id"]]
    # Specification filter
    ib = client.get("/supply/products", params={"brand": brand, "spec": "profile=IBR"}).json()["products"]
    assert [p["id"] for p in ib] == [cheap["id"]]
    # Text search by name
    named = client.get("/supply/products", params={"q": "Gweru Roofing"}).json()["products"]
    assert cheap["id"] in [p["id"] for p in named]
    # Unit filter prevents mixing units
    bags = client.get("/supply/products", params={"q": "Harare", "unit": "bag"}).json()["products"]
    assert cement["id"] in [p["id"] for p in bags] and dear["id"] not in [p["id"] for p in bags]

    # Supplier discovery by town and category
    suppliers = client.get("/supply/suppliers", params={"town": "Gweru", "category": "roofing-materials"}).json()
    assert gweru_id in [s["id"] for s in suppliers] and harare_id not in [s["id"] for s in suppliers]


# ---------------------------------------------------------------- 3. comparison and alternatives
def test_compare_products_and_alternatives(client, make_pro):
    headers, _ = supplier_account(client, make_pro, town="Harare")
    brand = "Alt" + uniq("B")
    a = make_product(client, headers, name="Alt tile A", brand=brand, category_slug="floor-tiles",
                     unit="m2", package_size="box 1.44 m2", price=10.0, tier="economy")
    b = make_product(client, headers, name="Alt tile B", brand=brand, category_slug="floor-tiles",
                     unit="m2", package_size="box 1.44 m2", price=15.0, tier="standard")
    c = make_product(client, headers, name="Alt tile C", brand=brand, category_slug="floor-tiles",
                     unit="m2", package_size="box 1.44 m2", price=22.0, tier="premium")
    d = make_product(client, headers, name="Alt tile D", brand=brand, category_slug="floor-tiles",
                     unit="pack", package_size="pack", price=20.0)

    alt = client.get(f"/supply/products/{b['id']}/alternatives").json()
    assert [p["id"] for p in alt["tiers"]["economy"]] == [a["id"]]
    assert [p["id"] for p in alt["tiers"]["premium"]] == [c["id"]]
    assert any(x["id"] == d["id"] for x in alt["excluded_other_units"])  # different unit, not mixed in
    assert any("not a quality ranking" in n for n in alt["notes"])

    same = client.get("/supply/products/compare", params={"ids": f"{a['id']},{b['id']}"}).json()
    assert same["same_unit"] is True and same["warnings"] == []
    mixed = client.get("/supply/products/compare", params={"ids": f"{a['id']},{d['id']}"}).json()
    assert mixed["same_unit"] is False and any("different units" in w for w in mixed["warnings"])
    assert len(mixed["rows"]) == 2


# ---------------------------------------------------------------- 4. missing price and stale price warnings
def test_missing_price_and_stale_price_handling(client, make_pro):
    headers, _ = supplier_account(client, make_pro, town="Bulawayo")
    unpriced = make_product(client, headers, name="Price on request steel", category_slug="structural-steel",
                            unit="tonne", price=None, availability="unknown", price_status="indicative")
    assert unpriced["price"] is None
    assert unpriced["price_display"] == "Price unavailable"
    assert any("Price unavailable" in w for w in unpriced["warnings"])

    stale = make_product(client, headers, name="Old price cement", category_slug="cement", unit="bag",
                         price=11.0, last_updated="2025-01-15T00:00:00")
    assert stale["stale"] is True
    assert any("Stale price" in w for w in stale["warnings"])
    fresh = make_product(client, headers, name="Fresh price cement", category_slug="cement", unit="bag",
                         price=11.5, last_updated="2026-12-15T00:00:00")
    assert fresh["stale"] is False and fresh["warnings"] == []

    # A missing price never becomes zero in cost calculations.
    from bedrock.supply.cost_intelligence import calculate_cost
    result = calculate_cost([
        {"name": "Steel", "quantity": 2, "waste_pct": 5, "unit": "tonne", "unit_price": None, "currency": "USD"},
        {"name": "Cement", "quantity": 10, "waste_pct": 10, "unit": "bag", "unit_price": 10, "currency": "USD"},
    ])
    assert result["missing_prices"] == 1
    assert result["total"]["total"] == 110.0  # only the priced line: 10 * 1.1 * 10
    assert result["lines"][0]["line_total"] is None and result["lines"][0]["line_total_display"] == "Price unavailable"


# ---------------------------------------------------------------- 5 & 9. quantity calculations, project materials, export
def test_design_quantities_are_documented_and_influence_by_dimensions(client, make_pro):
    from bedrock.supply.cost_intelligence import derive_requirements
    small = derive_requirements({"bedrooms": 2, "bathrooms": 1, "floor_area_m2": 80, "roof_type": "flat",
                                 "roof_material": "metal_sheets"})
    large = derive_requirements({"bedrooms": 4, "bathrooms": 3, "floor_area_m2": 200, "roof_type": "flat",
                                 "roof_material": "metal_sheets"})
    q = lambda plan, key: next(r for r in plan["requirements"] if r["key"] == key)["quantity"]
    assert q(large, "floor_tiles") > q(small, "floor_tiles")       # floor area drives tiles
    assert q(large, "paint") > q(small, "paint")                   # wall area drives paint
    assert q(large, "cement") > q(small, "cement")
    assert q(large, "bricks") > q(small, "bricks")
    flat = derive_requirements({"floor_area_m2": 160, "roof_type": "flat"})
    gable = derive_requirements({"floor_area_m2": 160, "roof_type": "gable"})
    assert q(gable, "roofing") > q(flat, "roofing")                # roof type changes roof covering
    tiles = derive_requirements({"floor_area_m2": 160, "roof_material": "concrete_tiles"})
    assert next(r for r in tiles["requirements"] if r["key"] == "roofing")["unit"] == "m2"
    # Waste is calculated separately from the net quantity.
    req = next(r for r in large["requirements"] if r["key"] == "floor_tiles")
    assert req["waste_quantity"] > 0
    assert req["quantity_with_waste"] == pytest.approx(req["quantity"] + req["waste_quantity"], abs=0.02)
    assert "assumption" in req and "floor area" in req["assumption"].lower()
    assert small["label"].startswith("Preliminary planning quantities")


def test_project_materials_list_cost_export_and_isolation(client, make_user, make_pro):
    headers, project_id = customer_project(client, make_user)
    supplier_headers, _ = supplier_account(client, make_pro, town="Harare")
    cement = make_product(client, supplier_headers, name="Project cement", category_slug="cement", unit="bag",
                          price=11.0, last_updated="2026-12-10T00:00:00")

    r = client.post(f"/projects/{project_id}/materials/from-design", headers=headers, json={
        "bedrooms": 3, "bathrooms": 2, "floor_area_m2": 120, "roof_type": "gable",
        "roof_material": "metal_sheets", "quality": "standard"})
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["created"] >= 15 and data["model"]["roof_area_m2"] > 90
    by_key = {m["requirement_key"]: m for m in data["materials"]}
    assert by_key["floor_tiles"]["unit"] == "m2" and by_key["floor_tiles"]["waste_pct"] == 10
    assert by_key["cement"]["origin"] == "design"

    # Add a manual line with a user-entered price, then adjust it.
    added = client.post(f"/projects/{project_id}/materials", headers=headers, json={
        "name": "Site clearance", "quantity": 1, "unit": "unit", "waste_pct": 0,
        "unit_price": 150, "currency": "USD"}).json()
    assert added["price_status"] == "user_entered" and added["line_total"] == 150

    # Select a product for the cement line (same unit required).
    cement_line = by_key["cement"]
    bad = client.patch(f"/projects/{project_id}/materials/{cement_line['id']}", headers=headers, json={
        "product_id": cement["id"], "unit": "m2"})
    assert bad.status_code == 422
    chosen = client.patch(f"/projects/{project_id}/materials/{cement_line['id']}", headers=headers,
                          json={"product_id": cement["id"], "quantity": 100, "waste_pct": 10}).json()
    assert chosen["unit_price"] == 11.0 and chosen["price_status"] == "supplier_confirmed"
    assert chosen["line_total"] == pytest.approx(100 * 1.1 * 11.0)

    # Adjust quantity, track purchase and delivery.
    tracked = client.patch(f"/projects/{project_id}/materials/{added['id']}", headers=headers,
                           json={"quantity": 2, "status": "purchased", "delivery_status": "in_transit"}).json()
    assert tracked["quantity"] == 2 and tracked["line_total"] == 300
    assert tracked["status"] == "purchased" and tracked["delivery_status"] == "in_transit"

    cost = client.get(f"/projects/{project_id}/materials/cost", headers=headers).json()
    # Only priced lines count; waste allowance is separate from the materials subtotal.
    assert cost["materials_subtotal"]["total"] > 0 and cost["waste_allowance"]["total"] > 0
    assert cost["total"]["total"] == pytest.approx(cost["materials_subtotal"]["total"] + cost["waste_allowance"]["total"])
    assert cost["missing_prices"] > 0 and cost["total"]["currency"] == "USD"

    shopping = client.get(f"/projects/{project_id}/materials/shopping-list", headers=headers).json()
    assert any(g["supplier"] and g["supplier"]["id"] == cement["supplier"]["id"] for g in shopping["groups"])

    md = client.get(f"/projects/{project_id}/materials/export", params={"format": "markdown"}, headers=headers)
    csv_res = client.get(f"/projects/{project_id}/materials/export", params={"format": "csv"}, headers=headers)
    assert md.status_code == 200 and "Materials report" in md.text and "Price unavailable" in md.text
    assert csv_res.status_code == 200 and "Material,Quantity,Unit" in csv_res.text

    # Refresh prices picks up a product price change.
    client.patch(f"/supply/products/{cement['id']}", json={"price": 12.5}, headers=supplier_headers)
    refreshed = client.post(f"/projects/{project_id}/materials/refresh-prices", headers=headers).json()
    assert refreshed["updated"] >= 1
    after = client.get(f"/projects/{project_id}/materials", headers=headers).json()
    line = next(m for m in after["materials"] if m["id"] == cement_line["id"])
    assert line["unit_price"] == 12.5

    # Another customer cannot see or change the project materials.
    other, _ = customer_project(client, make_user)
    assert client.get(f"/projects/{project_id}/materials", headers=other).status_code == 404
    assert client.delete(f"/projects/{project_id}/materials/{added['id']}", headers=other).status_code == 404

    # Delete a line.
    assert client.delete(f"/projects/{project_id}/materials/{added['id']}", headers=headers).status_code == 200
    assert len(client.get(f"/projects/{project_id}/materials", headers=headers).json()["materials"]) == data["created"]


# ---------------------------------------------------------------- 6. currency handling
def test_currency_handling_never_combines_without_rate(client, make_user, admin_headers):
    headers, project_id = customer_project(client, make_user)
    client.post(f"/projects/{project_id}/materials", headers=headers, json={
        "name": "USD item", "quantity": 10, "unit": "bag", "waste_pct": 0, "unit_price": 10, "currency": "USD"})
    client.post(f"/projects/{project_id}/materials", headers=headers, json={
        "name": "ZWG item", "quantity": 5, "unit": "bag", "waste_pct": 0, "unit_price": 100, "currency": "ZWG"})

    no_rate = client.get(f"/projects/{project_id}/materials/cost", headers=headers).json()
    assert no_rate["total"]["total"] is None
    assert no_rate["total"]["subtotals"] == {"USD": 100.0, "ZWG": 500.0}
    assert any("conversion rate" in n for n in no_rate["total"]["notes"])
    assert no_rate["total"]["converted"] is False

    target_no_rate = client.get(f"/projects/{project_id}/materials/cost", params={"target_currency": "USD"},
                                headers=headers).json()
    assert target_no_rate["total"]["total"] is None

    # Store an explicit rate with a source and retrieval time.
    rate = client.post("/supply/admin/exchange-rates", headers=admin_headers, json={
        "base_currency": "USD", "quote_currency": "ZWG", "rate": 26.5,
        "source": "test rate source", "fetched_at": "2026-12-17T09:00:00Z"})
    assert rate.status_code == 201, rate.text
    assert client.post("/supply/admin/exchange-rates", json={
        "base_currency": "USD", "quote_currency": "ZWG", "rate": 1}, headers=headers).status_code == 403

    converted = client.get(f"/projects/{project_id}/materials/cost", params={"target_currency": "USD"},
                           headers=headers).json()
    assert converted["total"]["converted"] is True
    assert converted["total"]["currency"] == "USD"
    assert converted["total"]["total"] == pytest.approx(100 + 500 / 26.5, abs=0.01)
    # The stored rate is USD -> ZWG (26.5); converting ZWG back to USD uses its inverse.
    assert converted["total"]["rates_used"][0]["base"] == "ZWG" and converted["total"]["rates_used"][0]["quote"] == "USD"
    assert converted["total"]["rates_used"][0]["rate"] == pytest.approx(1 / 26.5)
    assert converted["total"]["rates_used"][0]["fetched_at"].startswith("2026-12-17T09:00:00")
    rates = client.get("/supply/exchange-rates").json()
    assert any(r["rate"] == 26.5 and r["source"] == "test rate source" for r in rates)

    from bedrock.supply.pricing import add_amounts
    mixed = add_amounts([{"amount": 10, "currency": "USD"}, {"amount": 26.5, "currency": "ZWG"}])
    assert mixed["total"] is None and mixed["subtotals"]["USD"] == 10


# ---------------------------------------------------------------- 7. supplier quotations
def test_supplier_quotation_flow_with_real_responses_only(client, make_user, make_pro):
    customer, project_id = customer_project(client, make_user)
    sup_a, sid_a = supplier_account(client, make_pro, town="Harare")
    sup_b, sid_b = supplier_account(client, make_pro, town="Gweru")
    product_a = make_product(client, sup_a, name="Quote cement A", category_slug="cement", unit="bag", price=11.0)

    created = client.post("/supply/quotations", headers=customer, json={
        "title": "Cement for house", "project_id": project_id, "delivery_town": "Harare",
        "delivery_location": "Avondale, Harare", "needed_by": "2027-01-15",
        "items": [{"product_id": product_a["id"], "quantity": 100}]})
    assert created.status_code == 201, created.text
    request = created.json()
    assert request["responses"] == [] and request["status"] == "open"  # no fake responses
    assert request["items"][0]["unit"] == "bag" and request["items"][0]["quantity"] == 100

    # The owner supplier sees the request (without customer identity); another supplier does not.
    seen = client.get("/supply/supplier/quotations", headers=sup_a).json()
    assert request["id"] in [r["id"] for r in seen]
    assert "customer_id" not in seen[0] and "customer@x.com" not in str(seen)
    assert request["id"] not in [r["id"] for r in client.get("/supply/supplier/quotations", headers=sup_b).json()]
    assert client.post(f"/supply/quotations/{request['id']}/responses", headers=sup_b,
                       json={"total_amount": 900}).status_code == 403

    # Supplier submits a real offer.
    offer = client.post(f"/supply/quotations/{request['id']}/responses", headers=sup_a, json={
        "total_amount": 1050, "currency": "USD", "delivery_cost": 30, "lead_time_days": 3,
        "valid_until": "2027-01-10", "notes": "Price includes 100 bags."})
    assert offer.status_code == 201, offer.text
    assert client.post(f"/supply/quotations/{request['id']}/responses", headers=sup_a,
                       json={"total_amount": 1000}).status_code == 409  # one offer per supplier

    detail = client.get(f"/supply/quotations/{request['id']}", headers=customer).json()
    assert detail["response_count"] == 1
    response = detail["responses"][0]
    assert response["total_amount"] == 1050 and response["supplier"]["id"] == sid_a
    assert response["lead_time_days"] == 3 and response["delivery_cost"] == 30
    assert response["supplier"]["verification_status"] == "unverified"

    chosen = client.post(f"/supply/quotations/{request['id']}/select/{response['id']}", headers=customer).json()
    assert chosen["status"] == "selected" and chosen["selected_response_id"] == response["id"]
    assert chosen["responses"][0]["status"] == "selected"

    # Other customers cannot read or select it.
    other, _ = customer_project(client, make_user)
    assert client.get(f"/supply/quotations/{request['id']}", headers=other).status_code == 404
    assert client.post(f"/supply/quotations/{request['id']}/select/{response['id']}", headers=other).status_code == 404


# ---------------------------------------------------------------- 8. AI product recommendations
def test_ai_ask_materials_products_suppliers_and_simple_questions(client, make_pro):
    gweru, _ = supplier_account(client, make_pro, town="Victoria Falls", kind="roofing_company")
    bulawayo, _ = supplier_account(client, make_pro, town="Victoria Falls", kind="cement_supplier")
    tile_brand = "AiTile" + uniq("T")
    sheet = make_product(client, gweru, name="AI test IBR roofing sheet", brand="AiRoof" + uniq("R"),
                         category_slug="roofing-materials", unit="sheet", price=18.0, tier="economy",
                         specs={"profile": "IBR"})
    make_product(client, gweru, name="AI test premium roofing sheet", brand="AiRoof" + uniq("R"),
                 category_slug="roofing-materials", unit="sheet", price=26.0, tier="premium")
    cement = make_product(client, bulawayo, name="AI test cement", category_slug="cement", unit="bag",
                          price=11.2, last_updated="2026-12-10T00:00:00")
    make_product(client, gweru, name="AI test floor tile", brand=tile_brand, category_slug="floor-tiles",
                 unit="m2", price=12.0, tier="standard")
    make_product(client, gweru, name="AI test bricks", category_slug="bricks", unit="brick", price=0.35)

    # 1. Materials for a three-bedroom house
    r = client.post("/intelligence/ask", json={"question": "What materials do I need to build a three-bedroom house in Victoria Falls?"})
    assert r.status_code == 200, r.text
    ans = r.json()
    assert ans["intent"] == "materials" and ans["mode"] == "rule_based_demo"
    assert ans["project"]["bedrooms"] == 3 and ans["project"]["town"] == "Victoria Falls"
    keys = {m["requirement"]["key"]: m for m in ans["materials"]}
    assert {"cement", "bricks", "roofing", "floor_tiles", "steel_reinforcement"} <= set(keys)
    roofing = keys["roofing"]
    assert roofing["recommended_product"]["id"] == sheet["id"]  # in-town product preferred
    assert roofing["unit_price"] == 18.0 and roofing["price_status"] == "supplier_confirmed"
    assert roofing["supplier"]["town"] == "Victoria Falls" and roofing["supplier_contact"]
    assert set(roofing["alternatives"].keys()) == {"economy", "standard", "premium"}
    assert any(p["tier"] == "premium" for p in roofing["alternatives"]["premium"])
    assert keys["cement"]["recommended_product"]["id"] == cement["id"]
    assert keys["cement"]["supplier"]["town"] == "Victoria Falls" and keys["cement"]["supplier_contact"]
    assert ans["totals"]["total"]["subtotals"].get("USD") is not None
    assert ans["totals"]["waste_allowance"]["total"] is not None
    assert any(s["key"] == "bricks-vs-blocks" for s in ans["substitutions"])
    assert any(s["structural_review"] for s in ans["substitutions"])
    assert "Not a professional Bill of Quantities" in ans["label"]
    # Lines with no matching product must say Price unavailable.
    assert any(m["estimated_total_display"] == "Price unavailable" for m in ans["materials"])

    # 2. Natural product search with location and affordability
    r2 = client.post("/intelligence/ask", json={"question": "Find affordable roofing sheets in Victoria Falls"})
    p = r2.json()
    assert p["intent"] == "products"
    ids = [x["id"] for x in p["products"]]
    assert sheet["id"] in ids
    assert all(x["supplier"]["town"] == "Victoria Falls" for x in p["products"])
    prices = [x["price"] for x in p["products"] if x["price"] is not None]
    assert prices == sorted(prices)

    # 3. Supplier discovery
    r3 = client.post("/intelligence/ask", json={"question": "Show me cement suppliers near Victoria Falls"})
    s = r3.json()
    assert s["intent"] == "suppliers"
    assert any(sup["town"] == "Victoria Falls" and any(pr["id"] == cement["id"] for pr in sup["products"]) for sup in s["suppliers"])
    assert all("contact_options" in sup for sup in s["suppliers"])

    # 4. Solar system for a three-bedroom house
    r4 = client.post("/intelligence/ask", json={"question": "Find solar systems for a three-bedroom house"})
    solar = r4.json()
    assert solar["intent"] == "materials"
    solar_keys = {m["requirement"]["key"] for m in solar["materials"]}
    assert {"solar_equipment", "batteries", "inverters"} <= solar_keys

    # 5. A simple non-material question is not overloaded with product cards.
    r5 = client.post("/intelligence/ask", json={"question": "What does a quantity surveyor do?"})
    g = r5.json()
    assert g["intent"] == "general" and g["products"] == []


def test_ai_design_materials_and_add_to_project(client, make_user, make_pro):
    supplier_headers, _ = supplier_account(client, make_pro, town="Harare")
    make_product(client, supplier_headers, name="Design cement", category_slug="cement", unit="bag", price=9.99)
    headers, project_id = customer_project(client, make_user)
    r = client.post("/intelligence/design-materials", json={
        "town": "Harare", "bedrooms": 3, "bathrooms": 2, "floor_area_m2": 140,
        "roof_type": "gable", "roof_material": "metal_sheets", "quality": "premium", "solar": True})
    assert r.status_code == 200, r.text
    plan = r.json()
    keys = {m["requirement"]["key"]: m for m in plan["materials"]}
    assert keys["cement"]["recommended_product"]["price"] == 9.99
    assert "insulation" in keys and "solar_equipment" in keys  # quality and solar influence the list
    assert plan["project"]["roof_area_m2"] == pytest.approx(140 / 1.6 * 1.25, rel=0.02)

    # Add to project requires sign-in and project membership.
    denied = client.post("/intelligence/design-materials", json={"floor_area_m2": 100, "add_to_project": True,
                                                                 "project_id": project_id})
    assert denied.status_code == 401
    other, other_project = customer_project(client, make_user)
    assert client.post("/intelligence/design-materials", headers=other,
                       json={"floor_area_m2": 100, "add_to_project": True, "project_id": project_id}).status_code == 404
    added = client.post("/intelligence/design-materials", headers=headers, json={
        "floor_area_m2": 100, "bedrooms": 3, "bathrooms": 2, "add_to_project": True, "project_id": project_id})
    assert added.status_code == 200 and added.json()["added_to_project"] >= 1
    materials = client.get(f"/projects/{project_id}/materials", headers=headers).json()["materials"]
    assert any(m["origin"] == "ai" and m["product_id"] for m in materials)

    ask_add = client.post(f"/projects/{project_id}/materials/from-ask", headers=headers,
                          json={"question": "What materials do I need to build a three-bedroom house?"})
    assert ask_add.status_code == 200 and ask_add.json()["added_to_project"] >= 1


# ---------------------------------------------------------------- 11. CSV ingestion, data sources, saved, inventory, history
def test_csv_ingestion_inventory_saved_and_price_history(client, make_user, make_pro, admin_headers):
    headers, sid = supplier_account(client, make_pro, town="Mutare")
    import csv as csv_module
    import io
    buf = io.StringIO()
    writer = csv_module.writer(buf)
    writer.writerow(["name", "brand", "category_slug", "unit", "package_size", "price", "currency",
                     "availability", "price_status", "specs", "warranty"])
    writer.writerow(["CSV cement one", "CSVBrand", "cement", "bag", "50 kg bag", "10.50", "USD",
                     "in_stock", "supplier_confirmed", '{"grade": "42.5"}', "1 year"])
    writer.writerow(["CSV tile", "CSVBrand", "floor-tiles", "m2", "box", "12.00", "USD",
                     "low_stock", "supplier_confirmed", "", "5 years"])
    writer.writerow(["Bad row", "CSVBrand", "cement", "bag", "50 kg bag", "not-a-number", "USD",
                     "in_stock", "supplier_confirmed", "", ""])
    writer.writerow(["Bad unit", "CSVBrand", "cement", "wheelbarrow", "bag", "10", "USD",
                     "in_stock", "supplier_confirmed", "", ""])
    csv_text = buf.getvalue()
    imported = client.post("/supply/suppliers/mine/import-csv", headers=headers, json={
        "csv_text": csv_text, "source_name": "Test supplier price list", "retrieved_at": "2026-12-16T10:00:00Z"})
    assert imported.status_code == 200, imported.text
    result = imported.json()
    assert result["created"] == 2 and len(result["errors"]) == 2
    product_id = result["product_ids"][0]
    detail = client.get(f"/supply/products/{product_id}").json()
    assert detail["source"] == "Test supplier price list" and detail["retrieved_at"].startswith("2026-12-16T10:00:00")
    assert detail["specs"]["grade"] == "42.5" and detail["warranty"] == "1 year"

    sources = client.get("/supply/data-sources", headers=headers).json()
    assert any(s["kind"] == "supplier_csv" and s["name"] == "Test supplier price list" for s in sources)
    assert client.post("/supply/data-sources", headers=headers, json={
        "kind": "external_feed", "name": "Some website feed", "url": "https://example.com"}).status_code == 403
    feed = client.post("/supply/data-sources", headers=admin_headers, json={
        "kind": "external_feed", "name": "Approved partner feed (not connected)", "url": "https://example.com/feed",
        "terms_note": "Written permission needed before use"})
    assert feed.status_code == 201 and feed.json()["approved"] is False

    # Inventory update changes availability filters.
    inv = client.put(f"/supply/products/{product_id}/inventory", headers=headers,
                     json={"status": "out_of_stock", "quantity_available": 0, "lead_time_days": 14})
    assert inv.status_code == 200 and inv.json()["availability"] == "out_of_stock"
    assert product_id not in [p["id"] for p in client.get("/supply/products", params={"q": "CSV cement one", "in_stock_only": True}).json()["products"]]

    # Price history records changes.
    client.patch(f"/supply/products/{product_id}", headers=headers, json={"price": 12.0, "price_status": "supplier_confirmed"})
    history = client.get(f"/supply/products/{product_id}/price-history").json()
    assert history["current"]["price"] == 12.0 and len(history["history"]) >= 1
    assert any(h["price"] == 12.0 for h in history["history"])

    # Saved products.
    user = make_user(uniq("saver") + "@x.com", "homeowner")
    assert client.post(f"/supply/saved/{product_id}", headers=user).status_code == 201
    assert product_id in [p["id"] for p in client.get("/supply/saved", headers=user).json()]
    assert client.delete(f"/supply/saved/{product_id}", headers=user).status_code == 200
    assert client.get("/supply/saved", headers=user).json() == []


# ---------------------------------------------------------------- demo catalogue is labelled and admin only
def test_demo_seed_is_clearly_labelled_and_admin_only(client, admin_headers, make_pro):
    headers, _ = supplier_account(client, make_pro, town="Harare")
    assert client.post("/supply/admin/seed-demo", headers=headers).status_code == 403
    assert client.post("/supply/admin/seed-demo").status_code == 401
    seeded = client.post("/supply/admin/seed-demo", headers=admin_headers)
    assert seeded.status_code == 200, seeded.text
    data = seeded.json()
    assert data["suppliers"] == 5 and data["products"] >= 30
    demo = client.get("/supply/products", params={"category": "cement", "limit": 200}).json()["products"]
    demo_rows = [p for p in demo if p["is_demo"]]
    assert demo_rows and all(p["price_status"] == "demo" for p in demo_rows)
    assert all("Sample demonstration data" in " ".join(p["warnings"]) for p in demo_rows)
    assert all(p["supplier"]["is_demo"] for p in demo_rows if p["supplier"])
    stale = [p for p in client.get("/supply/products", params={"q": "stale sample", "limit": 50}).json()["products"] if p["stale"]]
    assert stale
    unpriced = [p for p in client.get("/supply/products", params={"q": "price on request", "limit": 50}).json()["products"]
                if p["price"] is None]
    assert unpriced and all(p["price_display"] == "Price unavailable" for p in unpriced)

    # Natural-language search finds real database records only.
    answer = client.post("/intelligence/ask", json={"question": "Find affordable roofing sheets in Gweru"}).json()
    assert answer["products"] and all(p["supplier"]["town"] == "Gweru" for p in answer["products"])
    suppliers = client.post("/intelligence/ask", json={"question": "Show me cement suppliers near Bulawayo"}).json()
    assert suppliers["intent"] == "suppliers" and suppliers["suppliers"]
