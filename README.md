# BEDROCK (prototype)

DEMO MODE. Brief parsing is rule-based keyword matching, not an AI model. All prices are SAMPLE rates, not verified market data.

## Project layout

```
backend/                      FastAPI + SQLAlchemy
  app.py                      entry point: builds the app and includes the routers (uvicorn app:app)
  bedrock/
    config.py                 settings from environment variables
    roles.py  towns.py        roles/categories and the town cost factors
    base.py  models.py        database tables
    database.py               engine, session, get_db dependency
    security.py               passwords, tokens, role/workspace checks
    schemas.py                request bodies (validation)
    estimate.py               conceptual cost estimate
    seed.py  navigation.py    demo listings, dashboard menus
    routers/                  one file per feature: auth, account, projects, estimates,
                              listings, dashboard, enquiries, admin
  tests/                      conftest.py + one test file per feature

frontend/                     no build step; plain ES modules
  index.html                  BEDROCK Architect + Land tab         -> js/index-page.js
  landing.html                landing page, log in, SIGN UP        -> js/landing-page.js
  dashboards.html             customer / professional dashboards   -> js/dashboards-page.js
  listings.html               property search + Google Map         -> js/listings-page.js
  config.js                   API address and Google Maps key
  css/                        one folder/file per page, split by topic
  js/
    shared/                   helpers used by several pages (dom, format, towns, map, api, categories)
    architect/                brief parser, layouts, concepts, costing, 3D viewer, 2D plan, panels, controller
    land/                     demo listings, filters/map/compare view, seller form, checklist
    landing/scene/            animated background: sky, skyline, terrain, construction, overlays
    landing/ui/               sheet, tooltips, settings, context menu, login, sign-up
    listings/  dashboards/    helpers for those two pages
```

Each `js/*-page.js` file is the entry point of one page: read it first, it lists the pieces in order.

## Sign up

`landing.html` has a **SIGN UP** button next to LOG IN (and a "Create an account" link inside the log-in dialog).
Choose "Find land, design or build a property" (customer) or "Work as a ... professional" and pick a profession.
The form calls `POST /auth/register` on the backend. The backend must be running and the page must be served from
an allowed origin (default `http://localhost:5173`, see `BEDROCK_CORS_ORIGINS`).

The standalone account pages (`login.html`, `signup.html`, `profile.html`, and `settings.html`) use the account API. Some dashboard and landing-page interactions remain demo/simulated; do not assume every screen is connected to a live account session. See `docs/FEATURE_STATUS.md` for the current boundary.

## Run the frontend
The pages use ES modules, which browsers do not load from `file://`. Serve the folder:
```
cd frontend && python -m http.server 5173
```
then open http://localhost:5173/landing.html (or `index.html`, `dashboards.html`, `listings.html`).
Needs internet for Three.js (cdnjs) and fonts.

## Run the backend (Windows PowerShell)
From the project root:
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
$env:BEDROCK_JWT_SECRET = "replace-this-with-a-long-random-local-secret"
cd .\backend
..\.venv\Scripts\python.exe -m uvicorn app:app --reload
```
Open `http://127.0.0.1:8000/docs`. In a second PowerShell terminal, serve the frontend:
```powershell
cd .\frontend
py -m http.server 5173
```
Open `http://localhost:5173/landing.html`. Keep both terminals running. For repeatable sessions, set the same `BEDROCK_JWT_SECRET` each time; changing it invalidates existing login tokens. Run tests from `backend` with `..\.venv\Scripts\python.exe -m pytest -q`.
API docs: http://localhost:8000/docs

## Property for sale (land and houses)
- Backend: `/listings` (public search by type, town, price, bedrooms, map box), `POST /listings` (agents/administrators only), `POST /listings/{id}/verify` (administrator only), `/admin/seed-demo`.
- New listings stay hidden until an administrator verifies them. Demo records are always labelled DEMO DATA.
- Google Maps needs your own API key in `frontend/config.js` (Maps JavaScript API, billing enabled, restricted to your site). Without a key the list and Google Maps links still work.
- Real listings must come from agents or sellers who register, or from a data partner whose terms allow it. Do not copy listings from other websites without permission.
- To try it: start the backend, create an administrator row in the database, log in, call `/admin/seed-demo`, then open `listings.html` as above.

## Two dashboards
- Backend: users register as customer or professional (builder, architect, engineer, quantity surveyor, agent, developer, project manager, supplier). `/auth/switch` moves eligible users between workspaces, `/dashboard` returns the menu for the current workspace, `/enquiries` and `/pro/enquiries` carry quotation requests (professionals never see customer identity), and only administrators can set verification steps.
- Frontend: `dashboards.html` is a demo of both dashboards with sample accounts. It simulates sign-in in the page. Real permission checks live in the backend.

## Not built yet
Alembic migrations, Proof/Finance/Monitor/Manage modules, real cadastral boundaries and province/district GeoJSON, server-side file uploads for land documents and product images, an admin review dashboard UI, automated frontend tests.
Limitations: the 3D model is a parametric room-box model, not BIM/CAD. Town positions and map markers are approximate. Door and window positions are indicative only. Plan edits are dimension-based on template grids; room-programme edits are also made via text commands.

## Master Platform Transformation (current build)

The prototype is now a modular Zimbabwe-first built-environment platform. See the six audit and guide documents:

- [docs/MODULE_MAP.md](docs/MODULE_MAP.md) — every module with purpose, files, tables, endpoints, limitations, improvements, tests
- [docs/PRODUCT_ARCHITECTURE.md](docs/PRODUCT_ARCHITECTURE.md) — architecture, data model, honesty rules, flows, configuration
- [docs/FEATURE_STATUS.md](docs/FEATURE_STATUS.md) — what is done, partial, demo or not built (notes the Phase 7 text cut-off after “Specialisations”)
- [docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md)
- [docs/HOW_TO_EDIT.md](docs/HOW_TO_EDIT.md)
- [docs/VALIDATION_AND_VERIFICATION.md](docs/VALIDATION_AND_VERIFICATION.md)

Added in this build:

- **BEDROCK AI** (`assistant.html`, `backend/bedrock/ai/`): provider-independent (`rule_based`, `openai`, `openai_compatible`, `anthropic`, `gemini`) via `BEDROCK_AI_*` env vars, fallback to the labelled rule-based DEMO engine, access-checked project context, conversations, and sources typed as `verified_database`, `calculated_estimate`, `ai_generated`, `external_information` or `unverified_assumption`. No keys are hardcoded or returned.
- **BEDROCK Land Intelligence** (`listings.html`, `backend/bedrock/land/`): OpenStreetMap + Leaflet map, filters by province, town, neighbourhood, category, price, size, road access, water, electricity and verification, plus the verification workflow (`unverified → submitted → documents_received → information_checked → professional_review_required → verified_within_scope | rejected | expired`). Verified listings show what was checked, by whom, when and the evidence. Uploading a document never verifies a listing.
- **BEDROCK Architect upgrades** (`index.html`, `backend/bedrock/designs/`): extended rule-based brief (style, roof/wall preferences, accessibility, energy, site constraints, requirements, assumptions), editable room dimensions, indicative doors/windows on the 2D plan, saved designs/revisions/restore/delete, concept comparison and a prefilled link to the full estimate.
- **BEDROCK Estimation** (`estimate.html`, `backend/bedrock/estimation/`): line items with description, quantity, unit, unit price, total, currency, source, source date, assumptions and confidence; labour, transport, equipment, professional fees, contingency, timeline, currency conversion via stored rates only, budget comparison and economy/standard/premium scenarios. Preliminary only, not a certified BoQ.
- **BEDROCK SUPPLY upgrades**: minimum order quantities, customer enquiries with supplier replies, supplier ratings only from completed selected quotation orders, supplier verification record (what checked, evidence, by whom, when, timeline), and an explainable product recommendation engine. UI updated on `supply.html`.
- **BEDROCK Professionals** (`professionals.html`, `backend/bedrock/professionals/`): directory, filters, public profiles with privacy rules, self-submitted qualifications/portfolio clearly labelled, verification steps only as recorded by an administrator, and a customer quotation request form.
- **Additive database migrations** (`backend/bedrock/migrate.py`) and **8 new platform tests** in `backend/tests/test_platform.py`.

Quick start for the new pages:

```bash
cd backend && python -m pytest -q        # 57 passed in this revision
uvicorn app:app --reload                             # http://localhost:8000/docs
cd ../frontend && python -m http.server 3000
# open /assistant.html /estimate.html /professionals.html /listings.html /supply.html /index.html
```

Leaflet (listings) and Three.js (Architect) load from CDNs, so those pages need internet; the list, details and OpenStreetMap links on `listings.html` still work without Leaflet.

## Combined build: accounts + BEDROCK SUPPLY

This workspace combines the modular build with the full8 account system and adds BEDROCK SUPPLY
(product intelligence, Zimbabwean supplier marketplace, project materials, quotations, cost intelligence).

See [docs/PRODUCT_INTELLIGENCE.md](docs/PRODUCT_INTELLIGENCE.md) for the audit, new modules,
database changes, API documentation, workflows, test results, known limitations and run steps.

The combined platform test suite currently contains 57 tests (run the command in the Windows section above, or `python -m pytest -q` from `backend` on macOS/Linux). The SUPPLY page is `http://localhost:5173/supply.html`; Architect is `http://localhost:5173/index.html`.

New entry points: `supply.html`, `js/supply/*`, `css/supply.css`, `js/architect/materials-panel.js`,
`backend/bedrock/supply/*`, `backend/bedrock/accounts/*` (merged from full8),
`backend/tests/test_supply.py`, `backend/tests/test_accounts.py`.

Demonstration data is never created automatically. An administrator calls `POST /supply/admin/seed-demo`
to load a clearly labelled demo catalogue (all rows `is_demo=True`, `price_status="demo"`).

## Hosted deployment

A Render Blueprint is provided in `render.yaml`. It deploys the FastAPI API, a managed PostgreSQL database, and the static frontend. Follow [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) before applying it. Review the plan costs shown by Render. The API disables interactive docs in production, requires explicit JWT/CORS/host configuration, and exposes `/health/live` and `/health/ready` for health checks.

The production Blueprint uses managed PostgreSQL with provider-managed encryption at rest. SQLCipher is an optional local SQLite feature (`backend/requirements-sqlcipher.txt`), not a production PostgreSQL setting. Never set the database key or JWT secret in frontend files.

Create the first administrator from the deployed API service shell using `python scripts/create_admin.py admin@your-domain.example`. Public registration cannot create administrator accounts.

**Deployment status:** Render configuration is prepared, but deployment is not complete until the repository is pushed, the Blueprint is applied, service health is checked, an administrator is created, SMTP is configured and verified, and the live customer journey is browser-tested. See the remaining production gaps in `docs/DEPLOYMENT.md`.
