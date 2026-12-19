# BEDROCK Product Discovery & Cost Intelligence

This document lists what was built, what was changed, the API, the workflows, test results,
known limitations and exact local run steps.

## 1. Existing functionality audit (before changes)

The two uploaded ZIP files were two versions of the same prototype:

| ZIP | Backend | Frontend |
|---|---|---|
| `bedrock-modular` | FastAPI + SQLAlchemy in a `bedrock/` package: `models.py`, `schemas.py`, `security.py`, `roles.py`, `towns.py`, `estimate.py`, `seed.py`, `navigation.py`, one file per feature in `routers/`. Tests in `backend/tests/` (29 tests). | No build step, plain ES modules: `landing.html`, `index.html` (Architect + Land), `dashboards.html` (demo accounts), `listings.html`. CSS split per page in `css/`, JS split in `js/shared`, `js/architect`, `js/land`, `js/landing`, `js/listings`, `js/dashboards`. |
| `bedrock-full8` | One-file `backend/app.py` (auth, roles, projects, listings, `/estimate`, enquiries/quotes) plus an `accounts/` package: profiles, 14 account types, preferences, notifications, professional profile, onboarding, password reset, logout revocation, support messages, `/meta/options`, privacy. Tests: `test_api.py`, `test_accounts.py`. | Single-file HTML pages (`index.html`, `landing.html`, `dashboards.html`, `listings.html`) plus account pages `signup.html`, `login.html`, `reset.html`, `onboarding.html`, `profile.html`, `settings.html`, `terms.html` and `assets/` (theme CSS, API client `bedrock-core.js`, UI helpers, onboarding, settings sections). |

Overlap: the modular backend and `full8/app.py` share the same core tables (`users`, `projects`,
`project_members`, `listings`, `pro_roles`, `enquiries`, `quotes`) and endpoints. The modular
version was a refactor of `app.py` into a package; `full8` added the account system on top.

## 2. How the two ZIPs were combined

The modular structure was kept as the base and the `full8` account system was merged into it:

- `backend/accounts/` was moved to `backend/bedrock/accounts/` and its imports changed from
  `from app import ...` to the bedrock package (`accounts/deps.py` and `accounts/service.py`).
- `backend/app.py` now includes the original feature routers, the account routers
  (`bedrock/routers/accounts.py`) and the new supply routers (`bedrock/routers/supply.py`).
- The modular auth/account/security code took the superset of `full8` features: full registration
  (`account_types`), login by email or username with "remember me", token `jti`/`tv` revocation,
  `/me` with profile payload, extra professional categories (`interior_designer`,
  `other_professional`).
- The `full8` account pages and `assets/` were added to the modular `frontend/`.
  The modular `landing.html`, `index.html`, `dashboards.html`, `listings.html`, CSS and JS were kept.
  The landing log-in and sign-up dialogs now point to the real account pages.
- `full8/backend/tests/test_accounts.py` was adapted to the bedrock imports and kept as
  `backend/tests/test_accounts.py`. The modular tests were kept unchanged.

All 29 previous tests (modular) + account tests still pass together with the new supply tests.

## 3. New modules and files

### Backend (`backend/bedrock/supply/`)

| File | Purpose |
|---|---|
| `constants.py` | Fixed lists: 52 starting categories in 6 groups (extensible), units, currencies, availability, price statuses, tiers, supplier kinds, requirement-to-category map, keyword map. |
| `models.py` | Tables: `product_categories`, `suppliers`, `products`, `inventory_records`, `price_history`, `exchange_rates`, `supply_data_sources`, `project_materials`, `saved_products`, `supply_quotation_requests`, `supply_quotation_items`, `supply_quotation_responses`. |
| `schemas.py` | Pydantic request bodies for every supply endpoint. |
| `categories.py` | Seeds the category taxonomy and lists categories. |
| `suppliers.py` | Supplier registration, update, discovery, admin verification. |
| `products.py` | Product create/update, search and filters, alternatives (economy/standard/premium), comparison, tier derivation. |
| `inventory.py` | Stock quantity/status/lead-time records; keeps `products.availability` in step. |
| `pricing.py` | Price labels ("Price unavailable"), stale warnings (>90 days or unknown date), exchange rates with timestamp, safe money addition. |
| `ingestion.py` | CSV catalogue import with row errors, data source registry. |
| `cost_intelligence.py` | Documented quantity assumptions, waste allowances, cost calculation. |
| `project_materials.py` | Project materials list, design generation, price refresh, shopping list, report export (Markdown/CSV). |
| `quotations.py` | Real supplier quotation requests, supplier offers, offer comparison and selection. |
| `substitutions.py` | Material substitution rules with cost/performance/installation/maintenance/suitability and structural-review flags. |
| `intelligence.py` | Rule-based question reader (DEMO MODE), product matching and ranking, AI answer builder, natural-language search. |
| `seed_demo.py` | Clearly labelled demonstration catalogue (admin only). Every row is `is_demo=True`, `price_status="demo"`. |
| `routes_catalogue.py` | Product, category, supplier, inventory, pricing, saved products, data sources, admin endpoints. |
| `routes_projects.py` | Project materials, cost, shopping list, export and quotation endpoints. |
| `routes_intelligence.py` | `/intelligence/ask`, `/intelligence/design-materials`, natural search, substitutions, assumptions. |

Other backend files: `backend/bedrock/routers/supply.py`, `backend/bedrock/routers/accounts.py`,
`backend/bedrock/accounts/deps.py`, `backend/tests/test_supply.py`.

### Frontend

| File | Purpose |
|---|---|
| `frontend/supply.html` | BEDROCK SUPPLY single entry with tabs, deep links (`#product=ID`, `#supplier=ID`, `#compare=1,2`, `#materials`, `#ask`, etc.). |
| `frontend/css/supply.css` | Supply visual identity (midnight navy, charcoal, turquoise, gold, orange, soft white), responsive. |
| `frontend/js/supply/supply-page.js` | Entry point: tabs, deep links, account links. |
| `frontend/js/supply/api.js` | API client using the same token keys as `assets/bedrock-core.js`. |
| `frontend/js/supply/state.js` | Compare list, saved list, selected project. |
| `frontend/js/supply/ui.js` | DOM helpers, product card, price/status badges, contact links, add-to-project. |
| `frontend/js/supply/marketplace.js` | Filters, natural-language search, product grid, compare bar. |
| `frontend/js/supply/product-detail.js` | Product detail, specs, price source/date, price history, alternatives, substitutions. |
| `frontend/js/supply/compare.js` | Comparison table with unit/package warnings. |
| `frontend/js/supply/suppliers.js` | Supplier discovery, supplier profile, supplier portal (profile, catalogue, CSV import, stock/price updates, offers). |
| `frontend/js/supply/materials.js` | Project materials dashboard: design generation, manual lines, quantities, waste, product selection, tracking, shopping list, export. |
| `frontend/js/supply/quotations.js` | Customer quotation requests, offer comparison, supplier selection. |
| `frontend/js/supply/ask.js` | AI answer interface: material table, totals, product cards, alternatives, suppliers, substitutions, assumptions. |
| `frontend/js/architect/materials-panel.js` | Sends the structured building model to `/intelligence/design-materials` and shows product recommendations inside BEDROCK Architect. |
| `frontend/css/architect/supply-panel.css` | Styles for the Architect recommendation panel. |

## 4. Modified files

- `backend/app.py` – includes account and supply routers; seeds taxonomy categories at start-up.
- `backend/bedrock/database.py` – imports account and supply models before `create_all`.
- `backend/bedrock/security.py` – token `jti`/`tv`, `ttl`, `token_ok`, `optional_user`.
- `backend/bedrock/schemas.py` – full registration fields, `Login` schema.
- `backend/bedrock/roles.py` – `interior_designer`, `other_professional`.
- `backend/bedrock/navigation.py` – new categories, `BEDROCK Supply` in customer menu.
- `backend/bedrock/routers/auth.py` – full registration delegation, username login, remember-me, token TTL.
- `backend/bedrock/routers/account.py` – `/me` returns the account payload.
- `frontend/index.html` – Supply link, materials panel card, stylesheet.
- `frontend/js/architect/controller.js` – calls `renderProductRecommendations(design, cost)`.
- `frontend/js/dashboards/views.js` – BEDROCK Supply, My projects, My account link cards.
- `frontend/js/landing/ui/login-form.js`, `signup-form.js` – links to `login.html` / `signup.html`.
- `README.md` – run steps, supply overview, links to this document.
- `backend/bedrock/accounts/*` – imports adapted to the bedrock package.

## 5. Database changes

All new tables are added; no existing table or column is changed.

- `product_categories` (slug PK, name, group, description, sort)
- `suppliers` (id, owner_user_id, business_name, kind, description, town, address, service_areas JSON, contact_email, contact_phone, whatsapp, website, delivery_services, delivery_options JSON, verification_status, verification_note, is_demo, timestamps)
- `products` (id, supplier_id, name, brand, category_slug, description, image_url, specs JSON, unit, package_size, price nullable, currency, availability, last_updated, price_status, source, source_url, retrieved_at, delivery_options, warranty, tier, is_demo, timestamps)
- `inventory_records` (product_id PK, quantity_available, status, lead_time_days, note, updated_at)
- `price_history` (id, product_id, price, currency, price_status, source, observed_at, note)
- `exchange_rates` (id, base_currency, quote_currency, rate, source, fetched_at)
- `supply_data_sources` (id, supplier_id, kind, name, url, terms_note, approved, last_retrieved_at, created_at)
- `project_materials` (id, project_id, requirement_key, name, category_slug, quantity, unit, waste_pct, product_id, unit_price, currency, price_status, price_source, price_updated_at, origin, status, delivery_status, notes, timestamps)
- `saved_products` (user_id, product_id, created_at)
- `supply_quotation_requests`, `supply_quotation_items`, `supply_quotation_responses`

`Base.metadata.create_all()` creates them at start-up. A new column on existing tables would still
need a migration (same limitation as before).

## 6. API documentation (interactive at `/docs`)

### Product discovery and details
| Method | Path | Notes |
|---|---|---|
| GET | `/supply/categories` | Starting taxonomy (seeded). |
| GET | `/supply/products` | Filters: `q, category, group, brand, supplier_id, town, availability, min_price, max_price, currency, unit, spec` (`key=value`), `in_stock_only`, `sort` (`relevance`,`price_asc`,`price_desc`,`newest`), `limit`. `town` matches supplier town or service areas. |
| GET | `/supply/products/{id}` | Full product: price metadata, warnings, supplier, price history, inventory, substitutions. |
| GET | `/supply/products/{id}/alternatives` | Economy / standard / premium in the same category and unit. Other units are listed separately, never mixed. |
| GET | `/supply/products/{id}/price-history` | Current price + history observations. |
| GET | `/supply/products/compare?ids=1,2,3` | Side-by-side rows; warns when units or package sizes differ. |
| GET | `/supply/natural-search?q=...` | Plain-language product/supplier search. |

### Suppliers and catalogues
| Method | Path | Auth | Notes |
|---|---|---|---|
| GET | `/supply/suppliers` | Public | Filters: `kind, town, category, q, verified_only`. |
| GET | `/supply/suppliers/{id}` | Public | Profile + catalogue. |
| GET | `/supply/suppliers/{id}/catalogue` | Public | Catalogue, optional `category`. |
| POST | `/supply/suppliers` | Supplier | Registers a business. Always starts `unverified`. |
| GET/PATCH | `/supply/suppliers/mine` | Supplier | Own profile / catalogue. |
| GET/POST | `/supply/suppliers/mine/products` | Supplier | List / add products. |
| PATCH | `/supply/products/{id}` | Supplier (owner) or admin | Update product; price change writes price history. |
| PUT | `/supply/products/{id}/inventory` | Supplier (owner) or admin | Stock quantity, availability status, lead time. |
| POST | `/supply/products/{id}/price-history` | Supplier (owner) or admin | Add a historical observation. |
| POST | `/supply/suppliers/mine/import-csv` | Supplier | `{csv_text, source_name, source_url, retrieved_at, default_price_status}`. Row errors are returned. |
| GET/POST | `/supply/data-sources` | Supplier/admin | Registry. External feeds/APIs are recorded, never claimed as connected; admin only. |
| POST | `/supply/admin/suppliers/{id}/verify` | Admin | `{status: unverified|pending|verified|rejected, note}`. |
| POST | `/supply/admin/categories` | Admin | Add a category. |
| POST | `/supply/admin/seed-demo` | Admin | Load/replace the labelled demonstration catalogue. |
| GET/POST | `/supply/admin/exchange-rates` | Admin (POST) | Explicit rate with source and `fetched_at`. |
| POST/DELETE/GET | `/supply/saved/{product_id}`, `/supply/saved` | Signed-in | Save / unsave / list saved products. |

### Project materials, pricing and quotations
| Method | Path | Notes |
|---|---|---|
| GET/POST | `/projects/{id}/materials` | List / add line. Project members only. |
| PATCH/DELETE | `/projects/{id}/materials/{material_id}` | Quantity, waste, product, price, status, delivery status. |
| POST | `/projects/{id}/materials/from-design` | Body: structured building model. Replaces previous `design` lines. |
| POST | `/projects/{id}/materials/from-design-with-products` | Same, and selects the best matching product per line. |
| POST | `/projects/{id}/materials/from-ask` | Asks `/intelligence/ask` and adds matched products (`origin="ai"`). |
| POST | `/projects/{id}/materials/refresh-prices` | Update lines from current product records. |
| GET | `/projects/{id}/materials/cost?target_currency=USD|ZWG` | Subtotals, waste allowance, total, currency notes. |
| GET | `/projects/{id}/materials/shopping-list` | Lines grouped by supplier. |
| GET | `/projects/{id}/materials/export?format=markdown|csv` | Materials report download. |
| POST | `/supply/quotations` | Customer (customer workspace). Items with product ids and quantities. |
| GET | `/supply/quotations/mine`, `/supply/quotations/{id}` | Customer requests, items, real offers, offer comparison. |
| GET | `/supply/supplier/quotations` | Supplier's requests (no customer identity). |
| POST | `/supply/quotations/{id}/responses` | Supplier submits a real offer. |
| POST | `/supply/quotations/{id}/select/{response_id}` | Customer selects a supplier. |

### Product intelligence
| Method | Path | Notes |
|---|---|---|
| POST | `/intelligence/ask` | `{question, town?, max_price?, project_id?}`. Returns intent, answer text, materials/quantities/prices/totals, product matches, alternatives, suppliers, substitutions, assumptions. With sign-in + `project_id`, matched products are added to the project. |
| POST | `/intelligence/design-materials` | Structured building model → material plan + products + costs. Optional `project_id` + `add_to_project` with sign-in. |
| GET | `/supply/substitutions` | Substitution rules, optional `category`. |
| GET | `/supply/assumptions` | All documented calculation assumptions. |

## 7. Product catalogue demonstration

No supplier or price data is created automatically. An administrator loads the demonstration
catalogue with `POST /supply/admin/seed-demo`:

- 5 demo suppliers (Harare, Bulawayo, Gweru, Mutare, Masvingo) named `DEMO ... (sample)`.
- 34 demo products across cement, bricks, blocks, roofing, steel, timber, tiles, paint, doors,
  windows, cables, pipes, sanitary ware, solar panels/batteries/inverters, lighting.
- Every supplier/product is `is_demo=True` and `price_status="demo"`; source is
  `BEDROCK demonstration catalogue (not verified market data)`. The UI shows a `DEMO DATA` badge
  and the warning "Sample demonstration data, not verified market data."
- Includes two products with no price (`Price unavailable`) and one product with an old last-updated
  date (stale-price warning), to demonstrate honest handling.

To create an administrator locally, run this once in `backend/` (replace the password):

```
.venv/bin/python -c "from bedrock.database import SessionLocal; from bedrock.models import User; from bedrock.security import hash_password; s=SessionLocal(); s.add(User(email='admin@example.com', pw=hash_password('change-this-pass'), role='administrator')); s.commit()"
```

Then sign in and call `POST /supply/admin/seed-demo` (or use `/docs`).

## 8. Supplier management workflow

1. Register or sign in. Add the "Construction Supplier" account type (sign-up page or Settings → Account roles).
2. Open **BEDROCK SUPPLY → Supplier portal** and register the business (name, type, town, service areas, contacts, delivery). Status starts `unverified`.
3. Add products one by one or paste a CSV/time-exported spreadsheet. Every product has a unit of measurement and package size.
4. Update stock/availability and prices from the portal. Price changes are recorded in price history.
5. An administrator verifies the business (`POST /supply/admin/suppliers/{id}/verify`). Only then does the profile show "Verified business".
6. Quotation requests that include the supplier's products appear in the portal. The supplier submits its own offer; customers compare and select.

## 9. AI integration demonstration

- **BEDROCK Architect** (`index.html`): every generated concept sends its structured building model (floor area, footprint, wall area, roof type, roof material, bedrooms, bathrooms, quality, solar, town) to `/intelligence/design-materials`. The new "Materials & product costs (BEDROCK SUPPLY)" card shows material quantities with waste, matching products, unit prices, price status, last-updated dates and estimated totals. A roof-material selector shows how roofing choice changes quantity and products.
- **BEDROCK SUPPLY → Ask BEDROCK** (`supply.html#ask`): try:
  - "What materials do I need to build a three-bedroom house?"
  - "Find affordable roofing sheets in Gweru"
  - "Show me cement suppliers near Bulawayo"
  - "Find solar systems for a three-bedroom house"
  - A simple question such as "What does a quantity surveyor do?" returns no product cards.
- Answers show price source, last updated date, supplier, unit, currency and price status. Missing prices are shown as "Price unavailable". Currency subtotals are only combined with a stored rate and timestamp.
- After loading the demo catalogue, these questions work immediately.

## 10. Automated test results

Command: `cd backend && .venv/bin/python -m pytest -q`

Result: **41 passed** (29 existing + merged account tests, plus 12 new supply/product-intelligence tests).

Coverage of the required test list in `backend/tests/test_supply.py`:
1. Product registration – `test_supplier_registration_and_product_registration`
2. Supplier registration – same test
3. Product search – `test_product_search_category_location_price_and_availability_filters`
4. Category filtering – same test
5. Location filtering – same test
6. Price comparisons – `test_compare_products_and_alternatives`
7. Product availability – search test + `test_csv_ingestion_inventory_saved_and_price_history`
8. Project materials lists – `test_project_materials_list_cost_export_and_isolation`
9. Quantity calculations – `test_design_quantities_are_documented_and_influence_by_dimensions`
10. Cost calculations – project materials test + `test_missing_price_and_stale_price_handling`
11. Currency handling – `test_currency_handling_never_combines_without_rate`
12. Supplier quotations – `test_supplier_quotation_flow_with_real_responses_only`
13. AI product recommendations – `test_ai_ask_materials_products_suppliers_and_simple_questions`, `test_ai_design_materials_and_add_to_project`
14. Missing-price handling – `test_missing_price_and_stale_price_handling`
15. Stale-price warnings – same test

Account tests (merged from full8) also cover registration, login, profiles, settings, onboarding,
password reset, logout, roles and privacy.

## 11. Known limitations

- **DEMO MODE AI**: question reading is keyword/rule-based, not a language model. It handles the
  documented examples and similar wording; it is not a general assistant.
- **Demo catalogue only**: no real supplier data is bundled. Real products appear only after
  suppliers register and add them. The seed catalogue is clearly labelled sample data.
- **No external supplier APIs/feeds are connected.** The data-source registry records them, and
  approval is left to an administrator. No website scraping is done.
- **Spreadsheet import** uses CSV exported from the spreadsheet. Binary `.xlsx` files are not parsed.
- Quantities are preliminary planning figures from documented assumptions; they are **not** a
  professional Bill of Quantities and are not certified.
- Delivery estimates are shown only when a supplier states delivery cost/options; no delivery cost
  calculation engine is included.
- Exchange rates must be entered by an administrator with a source and timestamp. No rate feed is connected.
- The dashboards page is still the existing demo; real sign-in lives on `login.html`,
  `signup.html`, `profile.html`, `settings.html` and `supply.html`. The full8 dashboards account
  menu script is present in `assets/` but not wired into the modular `dashboards.html`.
- Price staleness threshold is 90 days (constant `STALE_PRICE_DAYS`).
- The UI was checked for JavaScript syntax and basic HTTP delivery, but not visually reviewed in a
  real browser by the agent. Please check the layout on desktop and mobile.
- New columns on existing tables would need a migration (the prototype has no Alembic migrations).

## 12. Exact local execution instructions

Backend (PowerShell or bash; bash shown):

```
cd backend
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # set BEDROCK_JWT_SECRET to a long random string
export BEDROCK_JWT_SECRET="put-a-long-random-string-here"   # PowerShell: $env:BEDROCK_JWT_SECRET = "..."
uvicorn app:app --reload             # http://localhost:8000 , docs at http://localhost:8000/docs
# tests (second terminal, with the venv active):
pytest
```

Frontend (second terminal):

```
cd frontend
python -m http.server 5173
```

Open:
- http://localhost:5173/supply.html – BEDROCK SUPPLY marketplace, Ask BEDROCK, project materials, quotations, supplier portal
- http://localhost:5173/index.html – BEDROCK Architect with the new materials/product panel
- http://localhost:5173/signup.html and login.html – real accounts
- http://localhost:5173/dashboards.html – existing dashboards (demo accounts)

Optional demonstration catalogue:
1. Create an administrator row (command in section 7).
2. Sign in at `login.html` (or use `/docs`) and call `POST /supply/admin/seed-demo`.
3. Reload `supply.html` and try "Ask BEDROCK" or the marketplace.
