# BEDROCK — Product Architecture

BEDROCK is a Zimbabwe-first built-environment operating platform. This document describes the architecture after the Master Platform Transformation. It is written for developers who need to extend the system without breaking existing modules or honesty guarantees.

## 1. Product ambition and lifecycle

Discover → Explore Land → Design → Estimate → Verify → Connect → Source → Build → Monitor → Manage → Maintain.

Implemented in this build:
- **Discover / Explore Land:** Land Intelligence with OpenStreetMap + Leaflet and a recorded verification workflow.
- **Design:** Architect studio with extended brief, editable dimensions, saved designs and revisions, comparison and preliminary labels.
- **Estimate:** Line-item preliminary estimation with sources, dates, assumptions, confidence, currency conversion, budget comparison and scenarios.
- **Connect:** Professionals directory and customer-to-professional enquiries.
- **Source / Verify:** BEDROCK SUPPLY with supplier verification, product verification data, enquiries, completed-order ratings, recommendations and quotations.
- **Intelligence across all of the above:** BEDROCK AI.

Planned, not built: Proof, Finance, Monitor/Manage/Maintain modules, Build progress tracking.

## 2. System shape

```
Browser (plain ES modules, no build step)
  ├─ Existing pages: landing.html, index.html (Architect + Land tab), supply.html, dashboards.html,
  │  profile.html, settings.html, onboarding.html, login/signup/reset
  └─ Platform pages: assistant.html, estimate.html, professionals.html, listings.html
        │  fetch JSON + Bearer token (bedrock.token)
        ▼
FastAPI app (backend/app.py)
  ├─ CORS from BEDROCK_CORS_ORIGINS
  ├─ Core routers: auth, account, projects, estimates (legacy), listings, dashboard, enquiries, admin
  ├─ Accounts routers (full8): profile, settings, pro, onboarding, reset, meta
  ├─ Supply routers: catalogue, projects/materials/quotations, intelligence, engagement
  └─ Platform routers: land, designs, estimation, ai, professionals
        ▼
SQLAlchemy 2.x models → SQLite by default, any SQLAlchemy URL supported (e.g. PostgreSQL)
  ├─ create_all() for new tables
  └─ apply_additive_migrations(engine) for new columns on old tables (idempotent)
```

Design rules:
1. **Do not replace working modules.** New capability is added in new packages or additive routes; old endpoints keep their behaviour (e.g. legacy `/estimate`, legacy `/listings/{id}/verify`, legacy `/enquiries`).
2. **No fabricated data as fact.** Demo records are labelled (`is_demo`, `DEMO DATA`), sample rates state they are sample, and verification statuses state exactly what was checked.
3. **Every estimate explains itself.** Each line carries ten fields, totals are sums of lines, and conversions use stored rates with source and date.
4. **Provider independence.** AI providers are configuration, not code dependencies.
5. **Additive database evolution.** No destructive migrations in the prototype.

## 3. Backend packages

| Package / file | Responsibility |
|---|---|
| `bedrock/config.py` | Env settings: `BEDROCK_JWT_SECRET`, `BEDROCK_DB_URL`, `BEDROCK_CORS_ORIGINS`, token lifetime |
| `bedrock/database.py` | Engine/session, imports all model modules, `create_all`, additive migrations |
| `bedrock/models.py` | Core tables (users, projects, listings with new columns, enquiries, quotes) plus supply engagement tables (`SupplierEnquiry`, `SupplierReview`, `SupplierVerificationEvent`) |
| `bedrock/security.py` | Password hashing, JWT, role/workspace/optional-user dependencies, project access |
| `bedrock/migrate.py` | `ADDITIVE_COLUMNS` and `apply_additive_migrations` |
| `bedrock/roles.py`, `towns.py` | Roles/professional categories; town cost factors |
| `bedrock/land/` | Land metadata, `LandDetail`, `ListingDocument`, `ListingVerificationEvent`, verification state machine, routes |
| `bedrock/designs/` | Rule-based brief reader (backend), `Design`, `DesignRevision`, CRUD, revisions, restore |
| `bedrock/estimation/` | Estimation schemas, `Estimate` model, engine (lines, totals, timeline, confidence, scenarios), routes |
| `bedrock/ai/` | Provider configuration/calls, project context, rule-based assistant, service with fallback, conversation persistence, routes |
| `bedrock/professionals/` | Directory constants, privacy-aware discovery/profile service, routes |
| `bedrock/supply/` | Marketplace (see MODULE_MAP section 8) |
| `bedrock/accounts/` | Merged account system |
| `bedrock/routers/` | Core router modules; `supply.py` aggregates supply routers |

### 3.1 Router composition order in `app.py`

1. Core: `auth, account, projects, estimates, listings, dashboard, enquiries, admin`
2. Accounts: `accounts.routers`
3. Supply: `supply.routers`
4. Platform: `land_routes, design_routes, estimation_routes, ai_routes, professional_routes`
5. Startup: `ensure_categories(db)` ensures taxonomy only (never supplier or price data).

Route paths do not collide: supply engagement uses the `/supply` prefix; professional enquiries use the legacy `/enquiries`; `/designs/mine` is declared before `/designs/{id}`; `/estimates/calculate` before `/estimates/{id}`; `/listings/mine` before `/listings/{id}`.

## 4. Data model summary

New tables:
- `land_details` (1:1 with listings), `listing_documents`, `listing_verification_events`
- `designs`, `design_revisions`
- `estimates` (stores inputs and result JSON snapshot)
- `ai_conversations`, `ai_messages`
- `supply_enquiries`, `supplier_reviews`, `supplier_verification_events` (in `bedrock/models.py`)

Additive columns (`migrate.py`):
- `listings`: `status`, `category`, `province`, `neighbourhood`, `currency`, `verified_scope`, `verified_at`, `verified_by`
- `products`: `min_order_qty`
- `supply_quotation_responses`: `completed_at`

## 5. Honesty and labelling architecture

| Concept | Representation |
|---|---|
| AI provider response | `mode: "ai_provider"`, provider/model returned, answer labelled AI-generated, sources include `ai_generated` |
| Rule-based answer | `mode: "rule_based_demo"`, provider `rule_based`, explicit DEMO MODE notice; never described as a language model |
| Verified database info | source `verified_database`; listing/supplier verification only when an admin event exists |
| Calculation | source `calculated_estimate`; estimate line fields; sample rates say `not a verified market price` |
| External info | source `external_information` (e.g. exchange rate record or OSM attribution) |
| Assumption | source `unverified_assumption`; brief defaults listed; estimate assumptions dictionary |
| Demo data | `is_demo=True` on listings, suppliers, products; `price_status="demo"`; UI badge `DEMO DATA` |

AI rules:
- `providers.describe()` never returns `api_key`.
- If the configured provider fails, `service.ask` falls back to the rule-based engine and records `fallback_used`/note.
- The external prompt includes a strict instruction not to invent ownership, stock, prices, qualifications or approvals; context is access-checked and trimmed.
- No claim of legal ownership, structural safety or regulatory approval is produced.

Verification workflow (land):

`unverified → submitted → documents_received → information_checked → professional_review_required → verified_within_scope | rejected | expired`

- Only administrators call `/land/admin/listings/{id}/status`.
- `verified_within_scope` requires non-empty `what_checked` and `evidence`.
- Document upload moves to `documents_received` only and records an event.
- Public detail returns scope, evidence, reviewer email/name, time and timeline.

Supplier verification:
- `unverified | pending | verified | rejected` with `what_checked`, `evidence`, `checked_by`, `checked_at`, timeline.
- Ratings exist only from completed selected quotation responses; one review per completed order; customer identity is not public.

## 6. Frontend architecture

- No bundler. Each HTML page loads `config.js` and one ES module entry.
- Existing Architect (`index.html`) uses `js/architect/controller.js` render cycle from `state.js`; all panels derive from `state.designs[current].customLayout || concept.layout(brief)`, so room edits, 2D plan, 3D model, costs, comparison and material model stay consistent.
- New platform pages use `css/platform.css` and `js/platform/core.js` (API, DOM helpers, account links, toast, money, source labels).
- Supply pages keep their own `js/supply/{api,ui,state}.js`; new features were added inside that structure.
- Land page: Leaflet 1.9.4 + OSM tiles loaded from unpkg; the module falls back to a notice if Leaflet is unavailable.
- Cross-page handoff: "Use this plot in Architect" stores `{id, town, size_m2, title}` in `sessionStorage["bedrock.plot"]`; `js/index-page.js` consumes it, calls `usePlot(town, area)`, switches to the Architect tab and renders. Architect's Design tools link to `estimate.html` with prefill query parameters (`town`, `floor_area_m2`, `bedrooms`, `bathrooms`, `quality`, `garage`, `roof_type`, `roof_material`, `walls`, `pool`, `solar`, `budget`, `name`, optional `project_id`).
- Mobile: platform pages use responsive grids and wrap controls; `platform.css` switches to single-column at 900 px.

## 7. Key flows

### Land verification
1. Agent/admin creates listing (`POST /listings`) → status `submitted`, hidden from public search.
2. Owner attaches documents (`POST /land/listings/{id}/documents`) → `documents_received`.
3. Admin records checks and evidence (`POST /land/admin/listings/{id}/status`) → e.g. `information_checked`.
4. Admin sets `verified_within_scope` with `what_checked`, `scope`, `evidence`.
5. Listing appears in public search with scope, evidence, reviewer, time and timeline. Legacy quick verify still records a generic event.

### Architect to estimate
1. Brief text → client `parseBrief` (rule-based) → chips, assumptions, 3 concepts.
2. Room dimension edits mutate a cloned layout in `design.customLayout`.
3. Save via `POST /designs` (or PATCH for a new revision); restore via `/designs/{id}/restore/{revision_id}`.
4. "Open full estimate" builds query parameters from the selected concept; `estimate.html` calls `/estimates/calculate`; save calls `/projects/{id}/estimates`.

### Estimate calculation
1. `EstimateRequest` validates inputs (floor area, town, quality, roof, walls, garage, pool, solar, flags, percentages, optional overrides, budget, target currency).
2. Engine builds material requirements and quantities (with waste), tries a matching supplier product per requirement; otherwise sample benchmark rate flagged low confidence.
3. Adds labour/transport/equipment/professional fees/contingency/extras per flags and percentages; totals per currency; combines only when a stored exchange rate exists for `target_currency`.
4. Budget comparison notes non-comparability across currencies.
5. Response lines: `group, item_description, quantity, unit, unit_price, total_price, currency, source, source_date, assumptions, confidence, verification_status`.

### Supply enquiry and rating
1. Customer sends `POST /supply/enquiries` (product and/or supplier; must give email or phone; cannot enquire to own business).
2. Supplier reads `/supply/supplier/enquiries` and replies `/supplier/enquiries/{id}/reply`; customer or supplier closes.
3. Quotation: request → supplier offers → customer selects → selected offer `complete` → customer may `review` once → rating aggregates.

### Recommendations
`GET /supply/recommendations` scores same-unit products (category/requirement key), with weights: price 30, tier 15, availability 15, location 15, delivery 10, application 10, freshness 5, demo penalty −5, out-of-stock −50, over-budget −10; returns reasons and warnings per product plus a disclaimer note.

## 8. Configuration

| Variable | Use |
|---|---|
| `BEDROCK_JWT_SECRET` | JWT signing key (set in `.env`; otherwise generated per process) |
| `BEDROCK_DB_URL` | SQLAlchemy URL, default `sqlite:///./bedrock.db` |
| `BEDROCK_CORS_ORIGINS` | Comma-separated allowed origins; default includes localhost/127.0.0.1 on 5173 and 3000 |
| `BEDROCK_AI_PROVIDER` | `rule_based` (default), `openai`, `openai_compatible`, `anthropic`, `gemini` |
| `BEDROCK_AI_MODEL` | Model name for the primary provider |
| `BEDROCK_AI_API_KEY` | Provider key; never returned by API |
| `BEDROCK_AI_BASE_URL` | Required for `openai_compatible`; optional override otherwise |
| `BEDROCK_AI_FALLBACK` | Comma-separated fallback providers, default `rule_based` |
| `BEDROCK_AI_TIMEOUT`, `BEDROCK_AI_MAX_TOKENS` | Request timeout (25 s) and answer token cap (700) |
| `BEDROCK_AI_<PROVIDER>_{MODEL,API_KEY,BASE_URL}` | Optional per-provider values |

Frontend `config.js`: `window.BEDROCK = { API_BASE, GOOGLE_MAPS_API_KEY }`. The new Land page does not use Google Maps; the old key is only needed by legacy `js/listings/google-maps.js`, which the current listings page no longer imports.
