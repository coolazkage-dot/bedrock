# BEDROCK — Validation and Verification

How to run checks, what they cover, and what still needs manual or browser verification.

## 1. Automated checks available

| Check | Command | Scope | Last result in this workspace |
|---|---|---|---|
| Backend test suite | `cd backend && .venv/bin/python -m pytest -q` | All API modules, workflow rules, honesty rules, migrations | 49 passed, 9 warnings |
| JavaScript syntax | `for f in $(find frontend/js -name '*.js'); do node --check "$f" || echo "FAIL $f"; done` (run from repo root) | Parse/syntax of every frontend module | All changed/new modules passed `node --check` |
| Brief/cost smoke test | `node --input-type=module -e '...'` importing `brief-parser.js`, `costing.js`, `concepts.js` | Sample brief parsing, budget extraction, generated vs custom layout cost | Passed (sample brief: 4 beds, 2 baths, double garage, pool, solar, Gweru, budget 85000; 257 m² generated → 272 m² edited) |
| Full backend import | `cd backend && .venv/bin/python -c "import app"` | App assembles routers and starts migrations | Covered by pytest imports |
| Compile check (optional) | `cd backend && .venv/bin/python -m compileall -q bedrock` | Python syntax | Not run after docs-only edits |

## 2. What the backend tests cover

`backend/tests/test_platform.py` (new in this transformation):
1. **Land workflow:** agent creates listing (submitted, hidden from public search), attaches document (documents_received, not verified), admin sets `verified_within_scope` only with `what_checked` + `evidence`, public detail exposes scope, evidence, reviewer, time and timeline; unverified listing not visible publicly.
2. **Estimation:** every line has description, quantity, unit, unit price, total, currency, source, source date, assumptions, confidence/verification status; totals are sums; budget comparison; scenario comparison; saved estimate under a project.
3. **AI rule-based:** answer mode is rule-based DEMO, never claims external AI; context uses access-checked project data; sources carry valid type labels; conversations are stored and listed.
4. **AI providers:** mocked provider success returns AI-generated answer with mode/provider; provider failure falls back to rule-based; `/ai/providers` never leaks the API key.
5. **Designs:** backend brief parser returns structured fields and assumptions/label; create design, patch creates revision, restore recovers an earlier revision.
6. **Professionals:** directory filters and meta; privacy-aware public profile; verification wording only from recorded steps; customer enquiry reaches professional without exposing customer identity.
7. **Supply upgrades:** min order quantity field persists; enquiry created, supplier replies, closed; review rejected before completion, accepted once after selected offer is completed; rating aggregates; recommendations return scores with reasons/warnings and reject other units; supplier verification records what/checked/evidence/timeline; admin-only verify.
8. **Migrations:** old-shape tables receive additive columns, rows survive, second run is idempotent.

Existing test files still pass: `test_auth.py`, `test_accounts.py`, `test_projects.py`, `test_estimate.py`, `test_listings.py`, `test_dashboards.py`, `test_supply.py`.

Warnings (9) are existing deprecation/passlib-style notices, not failures.

## 3. Manual verification checklist (requires running backend + static frontend)

Start backend (see HOW_TO_EDIT.md) and serve `frontend` on an allowed origin (e.g. `python -m http.server 3000` or 5173). Then:

### Assistant (`assistant.html`)
- [ ] Sign in; ask “What is the estimated cost of this project?” with a project selected.
- [ ] Confirm each answer shows mode, sources with type badges, and data/empty states.
- [ ] Confirm conversation list loads, reopens and deletes.
- [ ] With no provider key, confirm rule-based DEMO notice is shown.
- [ ] Confirm “Fallback” notice appears if an external provider is configured but fails.

### Estimate (`estimate.html`)
- [ ] Change area, quality, contingency and toggles; recalculate; totals change consistently.
- [ ] Every line shows all ten fields; source dates and confidence show.
- [ ] Compare economy/standard/premium; “Calculate <quality> line items” updates the main form.
- [ ] Save to a project (creates a project if none); saved id message and AI link appear.
- [ ] Open with prefilled query parameters from Architect's "Open full estimate".

### Land (`listings.html`)
- [ ] Leaflet map loads OSM tiles; markers match results; clicking a card focuses the marker; popup “View details” opens the detail.
- [ ] Filters (province, town, category, keyword, price, size, road, water, electricity, verified only) narrow results.
- [ ] Verified listing shows scope, what was checked, evidence, reviewer, time and history; demo rows show DEMO DATA.
- [ ] Sign in as agent: create a listing; it opens with status submitted and “not public until verified”.
- [ ] Attach a document: status changes to documents received and the text says it is not verified.
- [ ] “Use this plot in Architect” opens `index.html` on the Architect tab with the town and plot area applied (site guidance mentions the plot area).

### Architect (`index.html`)
- [ ] Sample brief produces three concepts, chips and assumptions list.
- [ ] Change the brief to the Gweru example; check style, flat roof, pool, solar, garage, budget and accessibility chips.
- [ ] Change a room width in Design tools; 2D plan, 3D model, area, cost and comparison update; Reset restores the generated plan.
- [ ] 2D plan shows room dimensions and indicative door/window marks.
- [ ] Save design (signed in), change a dimension, save again, see revisions, restore the earlier one.
- [ ] Edit commands that add/remove a bedroom or bathroom reset custom room dimensions.
- [ ] “Open full estimate for this concept” opens `estimate.html` prefilled.

### Supply (`supply.html`)
- [ ] Marketplace recommendation panel returns ranked products with score, reasons and warnings.
- [ ] Product detail shows minimum order quantity, price date/status, supplier rating if any, enquiry form, recommendations.
- [ ] Send a product enquiry; as supplier account, reply in Supplier portal → Customer enquiries; status becomes replied.
- [ ] Supplier profile shows verification record/timeline and reviews.
- [ ] Quotation flow: request → supplier offer → select → “Mark order completed” → review form → supplier rating updates.
- [ ] Catalogue card shows minimum order; supplier product form accepts minimum order.

### Professionals (`professionals.html`)
- [ ] Filters and counts work; card labels show “Registered account only” versus recorded verified steps.
- [ ] Profile shows contact/privacy rules, portfolio restriction notice, qualifications labelled self-submitted.
- [ ] Signed in as customer: send quotation request; message confirms request id.

## 4. What has NOT been verified

- **No browser visual review** of any page (old or new) in this environment. Layout, mobile breakpoints, Leaflet rendering and Three.js rendering were not seen on screen. Only syntax checks and logic smoke tests were run for frontend modules.
- **No live end-to-end server run** during this pass beyond the pytest suite (which uses an in-process TestClient and temporary SQLite database). Live uvicorn + curl checks were not repeated after the frontend work.
- **External AI providers** were tested with a mocked call, not real provider endpoints.
- **Leaflet/Three.js CDN loading** was not verified; both pages show fallbacks/notes if libraries are unavailable.
- **No frontend automated tests** exist yet.
- Phase 7 request text after "Specialisations" is unknown, so nothing beyond the listed items was verified against it.

## 5. Honesty checks to keep in every change

- A listing becomes `verified_within_scope` only through the admin status endpoint with `what_checked` and `evidence`. Never auto-verify from a document upload or listing creation.
- Reviews are accepted only from the customer of a completed, selected quotation response, once.
- AI provider key never appears in API responses, logs or docs.
- Demo data never auto-loads; sample rates always say they are sample and not verified market prices.
- New SQL must be additive; back up any existing database before upgrade.
