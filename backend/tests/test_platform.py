"""Tests for the platform transformation modules.

Covers: land verification workflow, preliminary estimation engine, BEDROCK AI
(rule-based mode, provider success and fallback, project context, conversation
persistence, source labels), design brief/revisions, professional directory,
supply enquiries/reviews/recommendations/verification events and additive migrations.
"""
import itertools

import pytest
from sqlalchemy import create_engine, inspect, text

COUNTER = itertools.count(1000)


def uniq(prefix):
    return f"{prefix}{next(COUNTER)}"


def supplier_account(client, make_pro, town="Harare", kind="hardware_store"):
    email = uniq("psup") + "@x.com"
    headers = make_pro(email, "supplier")
    body = {"business_name": "Platform Suppliers " + uniq("Co"), "kind": kind, "town": town,
            "description": "Independent test supplier", "service_areas": [town],
            "contact_email": email, "contact_phone": "+263 77 111 2222",
            "delivery_services": "Local delivery", "delivery_options": ["pickup", "local_delivery"]}
    r = client.post("/supply/suppliers", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return headers, r.json()["id"]


def make_product(client, headers, **kw):
    body = {"name": kw.pop("name", "Platform product " + uniq("P")), "brand": kw.pop("brand", "TestBrand"),
            "category_slug": kw.pop("category_slug", "cement"), "unit": kw.pop("unit", "bag"),
            "package_size": kw.pop("package_size", "50 kg bag"), "price": kw.pop("price", 10.0),
            "currency": kw.pop("currency", "USD"), "availability": kw.pop("availability", "in_stock"),
            "price_status": kw.pop("price_status", "supplier_confirmed"),
            "source": kw.pop("source", "supplier_submitted"), "delivery_options": "Pickup or local delivery",
            "warranty": kw.pop("warranty", "Supplier warranty"), **kw}
    r = client.post("/supply/suppliers/mine/products", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def customer_project(client, make_user, town="Harare", name=None):
    headers = make_user(uniq("pcust") + "@x.com", "homeowner")
    r = client.post("/projects", json={"name": name or "Platform House " + uniq("H"), "town": town}, headers=headers)
    assert r.status_code == 201, r.text
    return headers, r.json()["id"]


# ---------------------------------------------------------------- 1. land verification workflow
def test_land_verification_workflow_documents_and_public_filters(client, make_user, admin_headers):
    agent = make_user(uniq("agent") + "@x.com", "agent")
    other_agent = make_user(uniq("agent2") + "@x.com", "agent")
    neighbourhood = "Avondale " + uniq("N")
    body = {
        "title": "Platform land stand " + uniq("L"), "kind": "land", "town": "Gweru",
        "address": "Avondale Road", "lat": -19.45, "lng": 29.82, "price": 24000, "currency": "USD",
        "size_m2": 800, "description": "Stand for platform test", "contact": "agent@x.com",
        "category": "residential", "neighbourhood": neighbourhood, "road_access": "tarred",
        "water": "available", "electricity": "nearby", "sewer": "unknown",
        "zoning": "Residential (as stated by seller)", "zoning_source": "Seller note, not checked",
        "seller_name": "Test Seller", "seller_type": "agent",
        "nearby_infrastructure": [{"name": "School", "kind": "school", "distance_km": 1.2}],
        "photos": [{"url": "https://example.invalid/photo.jpg", "caption": "Sample"}],
    }
    created = client.post("/listings", json=body, headers=agent)
    assert created.status_code == 201, created.text
    listing = created.json()
    lid = listing["id"]
    assert listing["verified"] is False and listing["status"] == "submitted"
    assert listing["verification_status"] == "submitted" and listing["verified_scope"] == ""
    assert listing["category"] == "residential" and listing["province"] == "Midlands"
    assert listing["price"] == 24000 and listing["currency"] == "USD"

    # Unverified listings stay hidden from the public.
    assert lid not in [x["id"] for x in client.get("/listings", params={"limit": 200}).json()]
    mine = client.get("/listings/mine", headers=agent).json()
    assert any(x["id"] == lid for x in mine)

    # Documents: only the owner or an admin can attach them; uploading does not verify.
    small = {"title": "Survey diagram", "kind": "survey_diagram", "url": "https://example.invalid/survey.pdf", "note": "copy"}
    assert client.post(f"/land/listings/{lid}/documents", json=small, headers=other_agent).status_code == 403
    doc = client.post(f"/land/listings/{lid}/documents", json=small, headers=agent)
    assert doc.status_code == 201
    after_doc = client.get(f"/listings/{lid}", headers=agent).json()
    assert after_doc["status"] == "documents_received" and after_doc["verified"] is False
    assert after_doc["verification"]["verified_within_scope"] is False
    assert "Documents received" in after_doc["verification_label"]

    # Only an administrator can move the verification status.
    assert client.post(f"/land/admin/listings/{lid}/status", json={"status": "verified_within_scope"},
                       headers=agent).status_code == 403
    # Verification requires a record of what was checked and the evidence.
    missing = client.post(f"/land/admin/listings/{lid}/status",
                          json={"status": "verified_within_scope", "what_checked": "", "evidence": ""},
                          headers=admin_headers)
    assert missing.status_code == 422
    no_evidence = client.post(f"/land/admin/listings/{lid}/status",
                              json={"status": "verified_within_scope", "what_checked": "Title deed and survey diagram compared to copies."},
                              headers=admin_headers)
    assert no_evidence.status_code == 422

    # Intermediate workflow statuses do not verify the listing.
    intermediate = client.post(f"/land/admin/listings/{lid}/status",
                               json={"status": "information_checked", "what_checked": "Coordinates and town checked",
                                     "note": "Still needs title deed check"},
                               headers=admin_headers)
    assert intermediate.status_code == 200 and intermediate.json()["verified"] is False
    assert intermediate.json()["status"] == "information_checked"

    verified = client.post(f"/land/admin/listings/{lid}/status", headers=admin_headers, json={
        "status": "verified_within_scope",
        "what_checked": "Survey diagram and seller authority checked against uploaded copies.",
        "scope": "Documents and listed details only. Ownership not legally certified.",
        "evidence": "Survey diagram copy; agent mandate; seller ID copy.",
        "note": "Call local authority for zoning confirmation.",
    })
    assert verified.status_code == 200, verified.text
    v = verified.json()
    assert v["verified"] is True and v["verified_within_scope"] is True
    assert v["verification_status"] == "verified_within_scope"
    assert "Documents and listed details only" in v["verified_scope"]
    assert v["verified_by"] == "adm@x.com" and v["verified_at"]
    assert v["verification"]["what_checked"].startswith("Survey diagram")
    assert v["verification"]["checked_by"] == "adm@x.com" and v["verification"]["evidence"]
    assert len(v["verification"]["timeline"]) >= 4
    assert v["verification"]["note_text"].startswith("BEDROCK does not establish legal ownership")

    # Public visibility, public verification record and filters.
    public = client.get("/listings", params={"province": "Midlands", "category": "residential",
                                            "road_access": "tarred", "water": "available",
                                            "electricity": "nearby", "neighbourhood": neighbourhood})
    assert public.status_code == 200
    found = [x for x in public.json() if x["id"] == lid]
    assert found and found[0]["verified"] is True and found[0]["neighbourhood"] == neighbourhood
    assert client.get("/listings", params={"province": "Midlands", "category": "residential",
                                          "road_access": "dirt", "neighbourhood": neighbourhood}).json() == []
    assert client.get("/listings", params={"verified_only": True, "neighbourhood": neighbourhood}).json()
    detail = client.get(f"/listings/{lid}")
    assert detail.status_code == 200 and detail.json()["documents"][0]["title"] == "Survey diagram"
    assert detail.json()["verification"]["checked_by"] == "adm@x.com"
    hist = client.get(f"/land/listings/{lid}/verification")
    assert hist.status_code == 200 and hist.json()["verification"]["verified_within_scope"] is True
    assert hist.json()["documents"]

    # Expiring or rejecting removes public visibility and the verified flag.
    expired = client.post(f"/land/admin/listings/{lid}/status", headers=admin_headers,
                          json={"status": "expired", "what_checked": "Verification older than policy window",
                                "note": "Needs re-check"})
    assert expired.status_code == 200 and expired.json()["verified"] is False
    assert lid not in [x["id"] for x in client.get("/listings", params={"neighbourhood": neighbourhood}).json()]

    meta = client.get("/land/meta").json()
    assert "Harare" in meta["provinces"] and any(c["value"] == "verified_within_scope" for c in meta["verification_statuses"])
    assert meta["map"]["provider"] == "OpenStreetMap" and "OpenStreetMap" in meta["note"] + meta["map"]["attribution"]

    # Old-style listing callers still work (price_usd only).
    legacy = client.post("/listings", json={"title": "Legacy shape", "kind": "house", "town": "Harare",
                                            "lat": -17.8, "lng": 31.0, "price_usd": 70000, "size_m2": 250,
                                            "bedrooms": 3, "contact": "agent@x.com"}, headers=agent)
    assert legacy.status_code == 201 and legacy.json()["price"] == 70000
    assert legacy.json()["category"] == "residential" and legacy.json()["province"] == "Harare"


# ---------------------------------------------------------------- 2. preliminary estimation engine
def test_estimation_lines_overrides_scenarios_and_persistence(client, make_user, make_pro):
    basic_input = {"town": "Gweru", "floor_area_m2": 120, "bedrooms": 3, "bathrooms": 2,
                   "quality": "standard", "roof_type": "gable", "roof_material": "metal_sheets",
                   "walls": "bricks", "pool": False, "solar": True, "use_supply_prices": False,
                   "budget": 500000, "budget_currency": "USD"}
    r = client.post("/estimates/calculate", json=basic_input)
    assert r.status_code == 200, r.text
    est = r.json()
    assert est["mode"] == "preliminary_estimate" and est["ai_generated"] is False
    assert "Not a certified Bill of Quantities" in est["label"]
    required_fields = {"item_description", "quantity", "unit", "unit_price", "total_price",
                       "currency", "source", "source_date", "assumptions", "confidence", "verification_status"}
    assert est["lines"] and all(required_fields <= set(line) for line in est["lines"])
    assert all(line["source"] and line["source_date"] and line["assumptions"] for line in est["lines"])
    assert {"materials", "labour", "transport", "equipment", "professional_fees", "contingency"} <= set(est["by_group"])
    line_sum = round(sum(l["total_price"] for l in est["lines"] if l["currency"] == "USD"), 2)
    assert est["totals"]["total"] == pytest.approx(line_sum, abs=0.05)
    assert est["totals"]["currency"] == "USD"
    assert est["budget"]["status"] == "under_budget" and est["budget"]["variance"] < 0
    assert est["timeline"]["weeks"] >= 8 and est["timeline"]["phases"]
    assert est["confidence"]["overall"] == "low" and est["confidence"]["material_lines_from_suppliers"] == 0
    assert any("sample benchmark" in l["source"].lower() for l in est["lines"])
    assert any(l["group"] == "materials" and l["item_description"] == "Solar panels" for l in est["lines"])
    assert "attachment" not in est  # nothing invented

    # Changing assumptions recalculates: a higher contingency raises the total.
    higher = client.post("/estimates/calculate", json={**basic_input, "contingency_pct": 20}).json()
    assert higher["totals"]["total"] > est["totals"]["total"]
    cont_line = next(l for l in higher["lines"] if l["group"] == "contingency")
    assert "20%" in cont_line["assumptions"]
    # Direct user override on labour changes the labour line and total.
    labour = client.post("/estimates/calculate", json={**basic_input, "labour_rate_per_m2": 50}).json()
    labour_line = next(l for l in labour["lines"] if l["group"] == "labour")
    assert labour_line["unit_price"] == 50 and labour_line["confidence"] == "high"
    assert any("labour" in l["item_description"].lower() and l["total_price"] == pytest.approx(120 * 50)
               for l in labour["lines"])
    assert labour["totals"]["total"] < est["totals"]["total"]
    # Fixed transport override.
    fixed = client.post("/estimates/calculate", json={**basic_input, "transport_cost": 777}).json()
    transport = next(l for l in fixed["lines"] if l["group"] == "transport")
    assert transport["unit_price"] == 777 and "User-entered" in transport["verification_status"]
    # Over-budget comparison.
    over = client.post("/estimates/calculate", json={**basic_input, "budget": 1000}).json()
    assert over["budget"]["status"] == "over_budget" and over["budget"]["variance"] > 0
    # Mixed currency budget is not compared without conversion.
    mismatch = client.post("/estimates/calculate", json={**basic_input, "budget_currency": "ZWG"}).json()
    assert mismatch["budget"]["status"] == "not_comparable" and mismatch["budget"]["variance"] is None
    # ZWG target with no stored rate: no combined total.
    no_rate = client.post("/estimates/calculate", json={**basic_input, "target_currency": "ZWG"}).json()
    assert no_rate["totals"]["total"] is None and no_rate["totals"]["subtotals"]["USD"] > 0

    # Scenario comparison economy < standard < premium on sample rates.
    scenario = client.post("/estimates/compare", json=basic_input)
    assert scenario.status_code == 200
    sc = {s["quality"]: s["totals"]["total"] for s in scenario.json()["scenarios"]}
    assert sc["basic"] < sc["standard"] < sc["premium"]

    # A matching supplier product is used with its source, date and confidence.
    sup_headers, _ = supplier_account(client, make_pro, town="Gweru")
    product = make_product(client, sup_headers, name="Gweru estimate cement", category_slug="cement",
                           unit="bag", price=9.25, last_updated="2026-12-15T00:00:00", price_status="supplier_confirmed")
    with_supply = client.post("/estimates/calculate", json={**basic_input, "use_supply_prices": True}).json()
    cement = next(l for l in with_supply["lines"] if l.get("requirement_key") == "cement")
    assert cement["unit_price"] == 9.25 and cement["product_id"] == product["id"]
    assert "Gweru estimate cement" in cement["source"] and cement["confidence"] == "high"
    assert cement["source_date"] == "2026-12-15"
    assert with_supply["confidence"]["material_lines_from_suppliers"] >= 1

    # Save to a project; isolation; retrieve.
    headers, project_id = customer_project(client, make_user, town="Gweru")
    saved = client.post(f"/projects/{project_id}/estimates", headers=headers, json=basic_input)
    assert saved.status_code == 201, saved.text
    est_id = saved.json()["id"]
    listing = client.get(f"/projects/{project_id}/estimates", headers=headers).json()
    assert [e["id"] for e in listing] == [est_id]
    fetched = client.get(f"/estimates/{est_id}", headers=headers).json()
    assert fetched["id"] == est_id and fetched["totals"]["total"] > 0
    assert len(fetched["lines"]) >= 20 and fetched["lines"][0]["source"]
    other, _ = customer_project(client, make_user)
    assert client.get(f"/estimates/{est_id}", headers=other).status_code == 404
    assert client.post("/projects/99999/estimates", headers=headers, json=basic_input).status_code == 404
    assert client.post("/estimates/calculate", json={**basic_input, "town": "Atlantis"}).status_code == 422


# ---------------------------------------------------------------- 3. BEDROCK AI rule-based, context, sources
def test_ai_rule_based_context_sources_and_conversations(client, make_user, monkeypatch):
    for key in ("BEDROCK_AI_PROVIDER", "BEDROCK_AI_MODEL", "BEDROCK_AI_API_KEY",
                "BEDROCK_AI_BASE_URL", "BEDROCK_AI_FALLBACK"):
        monkeypatch.delenv(key, raising=False)
    providers = client.get("/ai/providers").json()
    assert providers["primary"] == "rule_based" and providers["external_provider_ready"] is False
    assert all("key" not in k.lower() or k == "api_key" for p in providers["providers"] for k in p)
    assert all("api_key" not in p for p in providers["providers"])

    headers, project_id = customer_project(client, make_user, town="Harare")
    calc = {"town": "Harare", "floor_area_m2": 100, "bedrooms": 3, "bathrooms": 2,
            "quality": "standard", "use_supply_prices": False, "budget": 1000}
    assert client.post(f"/projects/{project_id}/estimates", headers=headers, json=calc).status_code == 201

    # Budget question with project context.
    ans = client.post("/ai/ask", headers=headers, json={
        "question": "Why is my project exceeding its budget?", "project_id": project_id})
    assert ans.status_code == 200, ans.text
    data = ans.json()
    assert data["mode"] == "rule_based_demo" and data["provider"] == "rule_based"
    assert data["ai_generated"] is False and "DEMO MODE" in data["label"] and "not a language-model" in data["label"]
    assert data["intent"] == "budget_analysis"
    assert "over budget" in data["answer"].lower() and "USD" in data["answer"]
    assert data["structured"]["budget_analysis"]["status"] == "over_budget"
    assert data["structured"]["budget_analysis"]["top_cost_drivers"]
    types = {s["type"] for s in data["sources"]}
    assert {"verified_database", "calculated_estimate", "unverified_assumption"} <= types
    assert data["data_sources"]["calculated_estimates"] and data["data_sources"]["unverified_assumptions"]
    assert data["data_sources"]["ai_generated"] == []
    assert data["conversation_id"] is not None
    conv_id = data["conversation_id"]

    # Conversation persistence and ownership.
    convs = client.get("/ai/conversations", headers=headers).json()
    assert any(c["id"] == conv_id and c["project_id"] == project_id for c in convs)
    conv = client.get(f"/ai/conversations/{conv_id}", headers=headers).json()
    assert len(conv["messages"]) == 2 and conv["messages"][1]["meta"]["mode"] == "rule_based_demo"
    assert conv["messages"][1]["meta"]["sources"]
    other, _ = customer_project(client, make_user)
    assert client.get(f"/ai/conversations/{conv_id}", headers=other).status_code == 404
    assert client.post("/ai/ask", headers=other, json={"question": "Why is my project over budget?",
                                                      "project_id": project_id}).status_code == 404
    # A follow-up in the same conversation keeps the project context.
    follow = client.post("/ai/ask", headers=headers, json={
        "question": "What should happen next in my construction project?", "conversation_id": conv_id})
    assert follow.status_code == 200 and follow.json()["conversation_id"] == conv_id
    assert follow.json()["intent"] == "next_steps" and follow.json()["structured"]["next_steps"]
    assert len(client.get(f"/ai/conversations/{conv_id}", headers=headers).json()["messages"]) == 4

    # Without context the assistant refuses to guess.
    no_ctx = client.post("/ai/ask", headers=headers, json={"question": "Why is my project exceeding budget?"}).json()
    assert no_ctx["structured"]["budget_analysis"] is None and "select a project" in no_ctx["answer"].lower()

    # Materials question reuses BEDROCK SUPPLY records; says what is from DB and what is assumption.
    materials = client.post("/ai/ask", json={"question": "What materials do I need to build a three-bedroom house in Gweru?"}).json()
    assert materials["intent"] == "materials" and materials["ai_generated"] is False
    assert materials["structured"]["materials"]
    mtypes = {s["type"] for s in materials["sources"]}
    assert {"verified_database", "calculated_estimate", "unverified_assumption"} <= mtypes
    assert any("Bill of Quantities" in a for a in materials["assumptions"])

    # Land question uses the listing record and its verification scope.
    agent = make_user(uniq("ailag") + "@x.com", "agent")
    created = client.post("/listings", json={"title": "AI test stand", "kind": "land", "town": "Harare",
                                             "lat": -17.8, "lng": 31.0, "price": 15000, "size_m2": 500,
                                             "contact": "a@x.com", "zoning": "Residential (seller stated)",
                                             "water": "unknown"}, headers=agent).json()
    # Unverified listings are not exposed to anonymous callers; the owner can ask about their own listing.
    assert client.post("/ai/ask", json={"question": "What can I build on this land?",
                                         "listing_id": created["id"]}).json()["structured"]["listing"] is None
    land = client.post("/ai/ask", headers=agent, json={"question": "What can I build on this land?",
                                                       "listing_id": created["id"]}).json()
    assert land["intent"] == "land"
    assert "NOT verified" in land["answer"] and "zoning" in land["answer"].lower()
    assert "does not confirm" in land["answer"].lower() or "cannot confirm" in land["answer"].lower()
    assert land["structured"]["listing"]["id"] == created["id"]
    assert any(s["type"] == "verified_database" for s in land["sources"])

    # Professionals question includes directory counts from registered accounts.
    prof = client.post("/ai/ask", json={"question": "What professionals would I need for a house build?"}).json()
    assert prof["intent"] == "professionals"
    assert prof["structured"]["needed"] and prof["structured"]["directory"]
    assert all("registered_count" in d for d in prof["structured"]["directory"])

    # General terminology and maintenance are labelled as external/unverified, not DB facts.
    term = client.post("/ai/ask", json={"question": "What is a bill of quantities?"}).json()
    assert term["intent"] in ("term", "general") and any(s["type"] in ("external_information", "unverified_assumption") for s in term["sources"])
    maint = client.post("/ai/ask", json={"question": "How do I maintain my roof and gutters?"}).json()
    assert maint["intent"] == "maintenance" and maint["structured"]["checklist"]
    assert any(s["type"] == "unverified_assumption" for s in maint["sources"])
    assert client.get("/ai/context", params={"project_id": project_id}, headers=headers).json()["project"]["id"] == project_id


# ---------------------------------------------------------------- 4. provider success, failure fallback, no key leak
def test_ai_provider_success_and_failure_fallback(client, make_user, monkeypatch):
    from bedrock.ai import service as ai_service
    headers, project_id = customer_project(client, make_user)
    monkeypatch.setenv("BEDROCK_AI_PROVIDER", "openai_compatible")
    monkeypatch.setenv("BEDROCK_AI_MODEL", "test-model")
    monkeypatch.setenv("BEDROCK_AI_API_KEY", "secret-test-key-do-not-leak")
    monkeypatch.setenv("BEDROCK_AI_BASE_URL", "https://ai.example.invalid/v1")
    monkeypatch.setenv("BEDROCK_AI_FALLBACK", "rule_based")

    status = client.get("/ai/providers")
    assert status.status_code == 200
    assert "secret-test-key-do-not-leak" not in status.text
    assert status.json()["external_provider_ready"] is True
    assert any(p["name"] == "openai_compatible" and p["configured"] and p["is_primary"] for p in status.json()["providers"])

    calls = []

    def fake_provider(name, cfg, system, messages):
        calls.append(name)
        assert "BEDROCK context" in system and "Never invent" in system
        return {"text": "AI suggestion: check your saved estimate lines first.", "model": "test-model", "provider": name}

    monkeypatch.setattr(ai_service, "call_provider", fake_provider)
    ok = client.post("/ai/ask", headers=headers, json={
        "question": "What should happen next?", "project_id": project_id, "allow_external_processing": True}).json()
    assert ok["mode"] == "ai_provider" and ok["provider"] == "openai_compatible"
    assert ok["ai_generated"] is True and ok["answer"].startswith("AI suggestion")
    assert ok["model"] == "test-model"
    assert calls == ["openai_compatible"]
    assert any(s["type"] == "ai_generated" for s in ok["sources"])
    assert ok["data_sources"]["ai_generated"]
    assert "AI-generated answer" in ok["label"]
    # The structured data still comes from the rule engine/database, not the model.
    assert ok["structured"]["next_steps"]

    def failing_provider(name, cfg, system, messages):
        raise RuntimeError("provider timeout")

    monkeypatch.setattr(ai_service, "call_provider", failing_provider)
    fallback = client.post("/ai/ask", headers=headers, json={
        "question": "What should happen next?", "project_id": project_id, "allow_external_processing": True}).json()
    assert fallback["mode"] == "rule_based_demo" and fallback["provider"] == "rule_based"
    assert fallback["ai_generated"] is False and fallback["answer"] == fallback["rule_based_answer"]
    assert "provider timeout" in fallback["fallback_reason"]
    assert fallback["provider_fallback"][0]["provider"] == "openai_compatible"
    assert "External provider unavailable" in fallback["label"]
    assert not any(s["type"] == "ai_generated" for s in fallback["sources"])

    # Missing key for a configured external provider also falls back cleanly.
    monkeypatch.setattr(ai_service, "call_provider", fake_provider)
    monkeypatch.delenv("BEDROCK_AI_API_KEY")
    no_key = client.post("/ai/ask", json={"question": "What materials do I need for a three-bedroom house?", "allow_external_processing": True}).json()
    assert no_key["mode"] == "rule_based_demo" and no_key["ai_generated"] is False
    assert "not configured" in no_key["fallback_reason"]
    assert calls == ["openai_compatible"]  # no second call when not configured


def test_ai_external_processing_requires_explicit_per_question_consent(client, make_user, monkeypatch):
    from bedrock.ai import service as ai_service
    headers, project_id = customer_project(client, make_user)
    monkeypatch.setenv("BEDROCK_AI_PROVIDER", "openai_compatible")
    monkeypatch.setenv("BEDROCK_AI_MODEL", "test-model")
    monkeypatch.setenv("BEDROCK_AI_API_KEY", "secret-test-key")
    monkeypatch.setenv("BEDROCK_AI_BASE_URL", "https://ai.example.invalid/v1")
    calls = []
    monkeypatch.setattr(ai_service, "call_provider", lambda *args: calls.append(args) or {"text": "external", "model": "test", "provider": args[0]})

    # The default is privacy-preserving: no external request is made.
    private = client.post("/ai/ask", headers=headers, json={
        "question": "What should happen next?", "project_id": project_id
    }).json()
    assert private["mode"] == "rule_based_demo"
    assert private["external_processing_authorised"] is False
    assert calls == []

    # An explicit per-question opt-in allows the configured provider to receive context.
    opted_in = client.post("/ai/ask", headers=headers, json={
        "question": "What should happen next?", "project_id": project_id, "allow_external_processing": True
    }).json()
    assert opted_in["mode"] == "ai_provider"
    assert opted_in["external_processing_authorised"] is True
    assert len(calls) == 1


# ---------------------------------------------------------------- 5. design brief, saving, revisions
def test_design_brief_reader_and_saved_design_revisions(client, make_user):
    brief = client.post("/architect/brief", json={"text": (
        "I want a four-bedroom modern house in Gweru with a double garage, open-plan kitchen, dining area, "
        "swimming pool and solar power. The budget is $85,000. Step-free access and a ramp are needed.")})
    assert brief.status_code == 200, brief.text
    b = brief.json()
    assert b["bedrooms"] == 4 and b["garage"] == 2 and b["town"] == "Gweru"
    assert b["style"] == "modern" and b["pool"] is True and b["solar"] is True and b["open_plan"] is True
    assert b["budget"] == 85000 and b["energy"]["solar"] is True
    assert b["accessibility"]["step_free_access"] and b["accessibility"]["ramp"]
    assert b["roof_preference"] == "gable" and "roof_preference: default" in " ".join(b["assumptions"])
    assert b["rooms"] and b["requirements"] and "Rule-based brief parsing" in b["label"]
    assert b["ai_generated"] is False

    headers, project_id = customer_project(client, make_user)
    design_body = {"name": "Concept A", "project_id": project_id, "concept_id": "A",
                   "concept_name": "Linear Pavilion", "style": "modern", "roof": "flat",
                   "brief": b, "layout": {"rooms": [{"name": "Master", "w": 5.2, "d": 5.5}], "width": 12, "depth": 9}}
    created = client.post("/designs", headers=headers, json=design_body)
    assert created.status_code == 201, created.text
    d = created.json()
    did = d["id"]
    assert d["version"] == 1 and len(d["revisions"]) == 1
    assert d["status"] == "preliminary_concept" and "not structurally checked" in d["label"]

    edited = client.patch(f"/designs/{did}", headers=headers, json={
        "layout": {"rooms": [{"name": "Master", "w": 6.0, "d": 5.5}], "width": 12, "depth": 9},
        "revision_note": "Widened master bedroom"})
    assert edited.status_code == 200 and edited.json()["version"] == 2 and len(edited.json()["revisions"]) == 2
    snapshot = client.post(f"/designs/{did}/revisions", headers=headers, json={"note": "Snapshot before roof change"}).json()
    assert snapshot["version"] == 3 and len(snapshot["revisions"]) == 3
    first_rev_id = snapshot["revisions"][0]["id"]
    restored = client.post(f"/designs/{did}/restore/{first_rev_id}", headers=headers).json()
    assert restored["layout"]["rooms"][0]["w"] == 5.2 and restored["version"] == 4
    assert "Restored from version 1" in restored["revisions"][-1]["note"]

    other, _ = customer_project(client, make_user)
    assert client.get(f"/designs/{did}", headers=other).status_code == 404
    assert client.patch(f"/designs/{did}", headers=other, json={"name": "Hijack"}).status_code == 404
    assert client.get("/designs/mine", headers=headers).json()[0]["id"] == did
    assert client.delete(f"/designs/{did}", headers=other).status_code in (403, 404)
    assert client.delete(f"/designs/{did}", headers=headers).json()["deleted"] is True
    assert client.get(f"/designs/{did}", headers=headers).status_code == 404


# ---------------------------------------------------------------- 6. professional directory and privacy
def test_professional_directory_verification_and_privacy(client, make_user, make_pro, admin_headers):
    email = uniq("pro") + "@x.com"
    headers = make_pro(email, "architect")
    uid = client.get("/me", headers=headers).json()["id"]
    client.get("/users/profile", headers=headers)
    spec = "Residential design " + uniq("S")
    profile = client.patch("/users/professional-profile", headers=headers, json={
        "business_name": "Moyo Test Studio " + uniq("B"), "specialisations": [spec, "Solar installation"],
        "services": ["Architectural design"], "service_areas": ["Gweru", "Kwekwe"],
        "experience_years": 9, "availability": "accepting",
        "qualifications": [{"title": "BSc Architecture", "institution": "Test University", "year": 2015}],
        "portfolio": [{"title": "Test Villa", "description": "Concept", "url": "https://example.invalid/p", "image": ""}],
    })
    assert profile.status_code == 200, profile.text
    assert client.patch("/users/profile", headers=headers, json={"city": "Gweru", "province": "Midlands"}).status_code == 200

    found = client.get("/professionals", params={"category": "architect", "town": "Gweru", "specialisation": spec}).json()
    entry = next(p for p in found["professionals"] if p["user_id"] == uid)
    assert entry["verified"] is False and entry["verified_steps"] == []
    assert entry["business_name"].startswith("Moyo Test Studio")
    assert entry["qualifications"][0]["year"] == 2015 and entry["portfolio"][0]["title"] == "Test Villa"
    assert entry["verification_label"].startswith("Registered account only")
    assert "email" not in entry and "phone" not in entry

    # Unverified professionals are excluded when verified_only is requested.
    assert uid not in [p["user_id"] for p in client.get("/professionals", params={"verified_only": True, "q": spec}).json()["professionals"]]
    # Admin verifies one step.
    assert client.post(f"/admin/pro-roles/{uid}/architect/verify", json={"status": "registration"},
                       headers=admin_headers).status_code == 200
    verified = client.get("/professionals", params={"verified_only": True, "specialisation": spec}).json()["professionals"]
    record = next(p for p in verified if p["user_id"] == uid)
    assert record["verified_steps"] == ["registration"] and record["verified"] is True
    assert "Some steps verified" in record["verification_label"]
    detail = client.get(f"/professionals/{uid}").json()
    assert detail["user_id"] == uid and detail["categories"][0]["category"] == "architect"

    # Privacy: a members-only profile is hidden from anonymous callers but visible to signed-in members.
    assert client.patch("/users/preferences", headers=headers, json={"profile_visibility": "members"}).status_code == 200
    assert uid not in [p["user_id"] for p in client.get("/professionals", params={"q": spec}).json()["professionals"]]
    assert client.get(f"/professionals/{uid}").status_code == 404
    member = make_user(uniq("member") + "@x.com", "homeowner")
    assert uid in [p["user_id"] for p in client.get("/professionals", params={"q": spec}, headers=member).json()["professionals"]]
    assert client.get(f"/professionals/{uid}", headers=member).status_code == 200
    # Business contact is not invented; only shown when the professional enables it.
    assert "email" not in client.get(f"/professionals/{uid}", headers=member).json()
    assert client.patch("/users/preferences", headers=headers, json={"show_email": True}).status_code == 200
    assert client.get(f"/professionals/{uid}", headers=member).json()["email"] == email

    meta = client.get("/professionals/meta").json()
    assert any(c["value"] == "architect" for c in meta["categories"]) and meta["specialisations"]
    assert client.get("/professionals/999999").status_code == 404


# ---------------------------------------------------------------- 7. supply enquiries, reviews, recommendations, verification
def test_supply_enquiries_replies_completed_reviews_and_recommendations(client, make_user, make_pro, admin_headers):
    sup, sid = supplier_account(client, make_pro, town="Gweru")
    other_sup, other_sid = supplier_account(client, make_pro, town="Gweru")
    product = make_product(client, sup, name="Review cement", category_slug="cement", unit="bag",
                           price=10.5, min_order_qty=50, last_updated="2026-12-15T00:00:00")

    # Enquiry can be sent without sign-in, with contact details.
    enq = client.post("/supply/enquiries", json={
        "product_id": product["id"], "name": "Test Buyer", "email": "buyer@example.com",
        "quantity": "100 bags", "message": "Please confirm stock and delivery to Gweru."})
    assert enq.status_code == 201, enq.text
    e = enq.json()
    assert e["status"] == "open" and e["supplier_id"] == sid and e["reply"] == ""
    assert client.post("/supply/enquiries", json={"product_id": product["id"], "message": "No contact"}).status_code == 422
    assert client.post("/supply/enquiries", json={"product_id": product["id"], "email": "x@y.com", "supplier_id": other_sid,
                                                  "message": "Mismatch test"}).status_code == 422

    listing = client.get("/supply/supplier/enquiries", headers=sup).json()
    assert any(x["id"] == e["id"] for x in listing)
    assert not any(x["id"] == e["id"] for x in client.get("/supply/supplier/enquiries", headers=other_sup).json())
    assert client.post(f"/supply/supplier/enquiries/{e['id']}/reply", headers=other_sup,
                       json={"reply": "Not mine"}).status_code == 403
    reply = client.post(f"/supply/supplier/enquiries/{e['id']}/reply", headers=sup,
                        json={"reply": "In stock, delivery available."})
    assert reply.status_code == 200 and reply.json()["status"] == "replied" and reply.json()["replied_at"]
    customer, project_id = customer_project(client, make_user, town="Gweru")
    mine = client.post("/supply/enquiries", headers=customer, json={
        "supplier_id": sid, "message": "Do you supply blocks too?"}).json()
    assert mine["email"] and mine["status"] == "open"
    assert mine["id"] in [x["id"] for x in client.get("/supply/enquiries/mine", headers=customer).json()]
    closed = client.post(f"/supply/enquiries/{mine['id']}/close", headers=customer).json()
    assert closed["status"] == "closed"
    assert client.post(f"/supply/supplier/enquiries/{mine['id']}/reply", headers=sup,
                       json={"reply": "Late reply"}).status_code == 409

    # Quotation -> offer -> select -> complete -> review (ratings exist only after a completed order).
    req = client.post("/supply/quotations", headers=customer, json={
        "title": "Cement order", "project_id": project_id, "delivery_town": "Gweru",
        "items": [{"product_id": product["id"], "quantity": 100}]}).json()
    offer = client.post(f"/supply/quotations/{req['id']}/responses", headers=sup,
                        json={"total_amount": 1000, "currency": "USD", "lead_time_days": 3}).json()
    assert client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/complete", headers=customer).status_code == 409  # not selected yet
    client.post(f"/supply/quotations/{req['id']}/select/{offer['id']}", headers=customer)
    assert client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/review", headers=customer,
                       json={"rating": 5, "comment": "Too early"}).status_code == 409
    completed = client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/complete", headers=sup)
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed" and completed.json()["completed_at"]
    reviewed = client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/review", headers=customer,
                           json={"rating": 5, "comment": "Delivered on time."})
    assert reviewed.status_code == 201, reviewed.text
    assert reviewed.json()["supplier_rating"] == {"average": 5.0, "count": 1,
                                                  "note": "Average of reviews from customers with a completed selected quotation."}
    assert client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/review", headers=customer,
                       json={"rating": 1}).status_code == 409
    other_customer, _ = customer_project(client, make_user)
    assert client.post(f"/supply/quotations/{req['id']}/responses/{offer['id']}/review", headers=other_customer,
                       json={"rating": 1}).status_code == 404
    public = client.get(f"/supply/suppliers/{sid}").json()
    assert public["rating"]["average"] == 5.0 and public["rating"]["count"] == 1
    assert public["verification"]["status"] == "unverified"
    reviews = client.get(f"/supply/suppliers/{sid}/reviews").json()
    assert reviews["reviews"][0]["rating"] == 5 and "customer" not in str(reviews["reviews"][0]).lower()

    # Supplier verification records what was checked, by whom, when and evidence.
    assert client.post(f"/supply/admin/suppliers/{sid}/verify", headers=sup,
                       json={"status": "verified"}).status_code == 403
    verified = client.post(f"/supply/admin/suppliers/{sid}/verify", headers=admin_headers, json={
        "status": "verified", "what_checked": "Company registration and physical address checked.",
        "evidence": "CR14 copy; site visit 2026-12-16.", "note": "Scope: business identity only."})
    assert verified.status_code == 200 and verified.json()["verification_status"] == "verified"
    ver = client.get(f"/supply/suppliers/{sid}/verification").json()
    assert ver["verified"] is True and ver["checked_by"] == "adm@x.com"
    assert ver["what_checked"].startswith("Company registration") and "site visit" in ver["evidence"]
    assert ver["timeline"][-1]["status"] == "verified" and ver["timeline"][-1]["checked_at"]
    assert "not a guarantee" in ver["note_text"]

    # Minimum order quantity is stored and shown.
    assert product["min_order_qty"] == 50
    patched = client.patch(f"/supply/products/{product['id']}", headers=sup, json={"min_order_qty": 25}).json()
    assert patched["min_order_qty"] == 25

    # Recommendation engine: explainable scoring on same category and unit.
    cheap = make_product(client, sup, name="Rec economy sheet", category_slug="roofing-materials", unit="sheet",
                         price=15.0, tier="economy", availability="in_stock",
                         specs={"profile": "IBR", "thickness_mm": 0.4}, last_updated="2026-12-15T00:00:00")
    standard = make_product(client, sup, name="Rec standard sheet with delivery", category_slug="roofing-materials",
                            unit="sheet", price=19.0, tier="standard", availability="in_stock",
                            specs={"profile": "IBR", "thickness_mm": 0.5}, last_updated="2026-12-15T00:00:00")
    premium = make_product(client, other_sup, name="Rec premium sheet", category_slug="roofing-materials", unit="sheet",
                           price=27.0, tier="premium", availability="in_stock",
                           specs={"profile": "corrugated"}, last_updated="2026-12-15T00:00:00")
    out_stock = make_product(client, sup, name="Rec out of stock sheet", category_slug="roofing-materials", unit="sheet",
                             price=5.0, availability="out_of_stock", last_updated="2026-12-15T00:00:00")
    make_product(client, sup, name="Rec tile different unit", category_slug="roofing-materials", unit="m2", price=9.0)
    rec = client.get("/supply/recommendations", params={
        "category": "roofing-materials", "unit": "sheet", "town": "Gweru", "quality": "standard",
        "application": "IBR sheet", "delivery_required": "true", "limit": 10}).json()
    ids = [p["id"] for p in rec["recommendations"]]
    assert standard["id"] in ids and cheap["id"] in ids and premium["id"] in ids
    assert out_stock["id"] not in ids[:3]  # out of stock is heavily penalised
    assert all(p["unit"] == "sheet" for p in rec["recommendations"])
    top = rec["recommendations"][0]
    assert top["recommendation"]["score"] > 0 and top["recommendation"]["reasons"]
    assert any("price" in r.lower() or "tier" in r.lower() or "Gweru" in r for r in top["recommendation"]["reasons"])
    assert any("buying aid" in rec["note"] for _ in [0])
    in_stock = client.get("/supply/recommendations", params={
        "category": "roofing-materials", "unit": "sheet", "in_stock_only": "true"}).json()
    assert out_stock["id"] not in [p["id"] for p in in_stock["recommendations"]]
    per_product = client.get(f"/supply/products/{standard['id']}/recommendations",
                             params={"town": "Gweru", "quality": "standard"}).json()
    assert per_product["product_id"] == standard["id"]
    assert all(p["unit"] == "sheet" and p["category_slug"] == "roofing-materials" for p in per_product["recommendations"])
    # Out-of-stock warning appears when out-of-stock products are included without filter.
    all_rec = client.get("/supply/recommendations", params={
        "category": "roofing-materials", "unit": "sheet", "limit": 20, "quality": "standard"}).json()
    oos = next(p for p in all_rec["recommendations"] if p["id"] == out_stock["id"])
    assert any("Out of stock" in w for w in oos["recommendation"]["warnings"])


# ---------------------------------------------------------------- 8. additive migration for old databases
def test_additive_migrations_are_safe_and_idempotent(tmp_path):
    from bedrock.migrate import apply_additive_migrations
    engine = create_engine("sqlite:///" + str(tmp_path / "old.db"))
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE listings (id INTEGER PRIMARY KEY, title VARCHAR(140), verified BOOLEAN, is_demo BOOLEAN)"))
        conn.execute(text("INSERT INTO listings (title, verified, is_demo) VALUES ('Old listing', 1, 0)"))
        conn.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name VARCHAR(160))"))
    first = apply_additive_migrations(engine)
    assert "listings.status" in first and "listings.verified_at" in first and "products.min_order_qty" in first
    columns = {c["name"] for c in inspect(engine).get_columns("listings")}
    assert {"status", "category", "province", "neighbourhood", "currency", "verified_scope", "verified_at", "verified_by"} <= columns
    # Existing data is kept and gets the default status. Old verified rows still read as verified via legacy flag.
    with engine.connect() as conn:
        row = conn.execute(text("SELECT title, verified, status, category FROM listings")).mappings().one()
    assert row["title"] == "Old listing" and row["verified"] == 1 and row["status"] == "unverified"
    assert row["category"] == "residential"
    second = apply_additive_migrations(engine)
    assert second == []


def test_health_endpoints(client):
    live = client.get("/health/live")
    ready = client.get("/health/ready")
    assert live.status_code == 200 and live.json()["status"] == "alive"
    assert ready.status_code == 200 and ready.json()["database"] == "connected"
    assert live.headers["x-content-type-options"] == "nosniff"
    assert live.headers["cache-control"] == "no-store"
