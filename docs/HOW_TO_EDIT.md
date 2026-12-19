# BEDROCK — How to Edit

Practical guide for extending the codebase safely.

## 1. Run the project locally

Backend:

```bash
cd backend
python -m venv .venv ; source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export BEDROCK_JWT_SECRET="a-long-random-string"
uvicorn app:app --reload                             # http://localhost:8000/docs
.venv/bin/python -m pytest -q                        # 49 tests
```

Frontend (plain ES modules, no build step):

```bash
cd frontend && python -m http.server 3000            # or 5173
# open http://localhost:3000/landing.html, index.html, listings.html, supply.html,
# estimate.html, professionals.html, assistant.html
```

Allowed origins default to `http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:5173`, `http://127.0.0.1:5173`; change `BEDROCK_CORS_ORIGINS` to add more.
Needs internet for Three.js (index.html) and Leaflet (listings.html).

## 2. Code map

- Backend root package: `backend/bedrock/`. Each feature package has `models.py` (tables), `schemas.py` (request bodies), service/engine modules and `routes.py` (APIRouter).
- `backend/app.py` includes routers; add new routers there.
- `backend/bedrock/database.py` imports model modules **before** `create_all`; import any new models module there.
- Frontend pages: one HTML file plus one entry module (`js/<page>/...-page.js` or legacy `js/<page>-page.js`).
- New platform pages share `css/platform.css` and `js/platform/core.js`; legacy pages keep their existing CSS/helpers.

## 3. Add a backend feature

1. Create `backend/bedrock/<feature>/` with `__init__.py`, `models.py` (if tables), `schemas.py`, service and `routes.py`.
2. Define tables with `Base` from `bedrock.base`. Add an additive column to `ADDITIVE_COLUMNS` in `bedrock/migrate.py` if modifying an existing table.
3. Import the new models module in `bedrock/database.py` before `create_all`.
4. Include the router in `backend/app.py`. Place specific paths (e.g. `/mine`, `/calculate`) before parameterised paths (`/{id}`).
5. Use `Depends` from `bedrock.security`: `current_user`, `optional_user`, `require_role(...)`, `require_workspace(...)`, `can_access_project(...)`.
6. Never return secrets; never verify or approve automatically.
7. Add tests in `backend/tests/` and run pytest.

## 4. Change an existing table

- Add the column to the model **and** to `ADDITIVE_COLUMNS` in `bedrock/migrate.py` with a safe default.
- The migration runs at startup and is idempotent. New databases get the column from `create_all`.
- There is no downgrade. Back up databases before upgrading.
- Do not rename or drop columns in this prototype; add a new one and deprecate the old.

## 5. Add or edit a frontend page

- Use `js/platform/core.js` for new pages: `api(path, {method, body, auth})` returns `{ok, status, data}`; `el(tag, attrs, ...children)` inserts text safely; `toast`, `money`, `notice`, `renderAccountLinks`.
- Always insert user/server text with `textContent` or `el(...)`, not `innerHTML`. Existing Architect HTML strings use `esc` from `shared/dom.js` where needed.
- New page top bar pattern: brand, `.top-links` with Architect / Land / Supply / Estimate / Professionals / AI, and `<div id="account">` filled by `renderAccountLinks`.
- Keep pages build-free; load third-party libraries from CDN with a graceful fallback note.
- Check syntax with `node --check <file>`.
- Mobile: use `.form-grid`, `.cards`, `.actions` from `platform.css` and test at narrow widths in the browser.

## 6. Modify the Architect studio

- Brief fields: `js/architect/brief-parser.js` (client, rule-based) and `backend/bedrock/designs/brief.py` (server, rule-based) should stay conceptually aligned. Legacy keys (`beds, baths, garage, pool, solar, balcony, closet, entertain, budget, loc, quality`) are required by layouts, costing and edit commands.
- All panels must read the layout through `estimateCost(design)`; costing uses `design.customLayout || design.concept.layout(design.brief)`. Do not compute a separate layout for the 2D plan or 3D model.
- Design state fields on each design: `concept, brief, roof, customLayout, customRoomEdits, savedId, savedName, revisions`.
- Changing the room programme (bedrooms, bathrooms, garage, area) must clear `design.customLayout` (see `edit-commands.js` `regenerate()`), otherwise the custom layout no longer matches the brief.
- Controller render cycle: `render()` in `js/architect/controller.js`; it calls summary, plan, 3D, site guidance, materials panel and design tools. `initArchitect()` wires `initDesignTools({ onRender, onLocation })`.
- Saved designs: `POST /designs`, `PATCH /designs/{id}` (increments version and stores a snapshot), `POST /designs/{id}/revisions`, `POST /designs/{id}/restore/{revision_id}`, `GET /designs/mine`, `DELETE /designs/{id}`.
- Keep preliminary labels: never call the output a construction drawing, structurally safe or approved.

## 7. Modify estimation

- Engine: `backend/bedrock/estimation/engine.py`. Rates are constants (`SAMPLE_MATERIAL_RATES`, `LABOUR_RATE_PER_M2`, `QUALITY_FACTOR`, `ASSUMPTIONS`, `EXCLUSIONS`). If you add a material or cost group, use `_line(...)` so every line keeps the ten required fields.
- Never add totals across currencies without a stored exchange rate; use existing pricing helpers/currency logic.
- Mark sample rates with a source that says it is not a verified market price, and confidence low/medium as appropriate.
- Scenarios use `compare_scenarios`; both endpoints share the same engine.
- The legacy `/estimate` endpoint is separate. Do not change it to call the new engine without updating `tests/test_estimate.py` and its callers.

## 8. Modify Land Intelligence or listings

- Verification state changes go through `land.service.set_status` (admin route only). `verified_within_scope` must keep requiring `what_checked` and `evidence`.
- Adding a new list value (e.g. road access option) means updating `land/constants.py`, `schemas.py` Literal types, `land/service.py` validation and frontend selects.
- Search joins `LandDetail` once with a list of conditions; keep it that way to avoid ambiguous column errors.
- Map: `js/listings/map-view.js` wraps Leaflet; `js/listings/listing-card.js` builds cards. Do not draw invented boundaries.
- Legacy Google Maps helper `js/listings/google-maps.js` is no longer imported by the new page; leave it unless you confirm nothing else imports it.

## 9. Modify AI

- Provider env docs are at the top of `backend/bedrock/ai/providers.py`.
- New rule intents go in `assistant.py` and must return answer text plus `sources` with one of the five allowed types.
- `service.call_provider` is module-level and patched in tests; keep that name.
- `describe()` must never include API keys.
- New context sources must be access-checked in `context.py` using `can_access_project`.
- The external prompt must keep the "do not invent" instructions.

## 10. Modify Supply

- Tables for enquiries, reviews and supplier verification live in `bedrock/models.py`; other supply tables live in `supply/models.py`. Keep imports consistent.
- `product_out` and `supplier_out` are used everywhere; add fields there so all pages receive them.
- Ratings: only `engagement.add_review` after `complete_response` on a selected offer. Do not add other review paths.
- Recommendations: adjust weights in `recommendations.explain` and keep reasons/warnings explainable.
- Supplier verification changes go through `verify_supplier` (admin route) to record events with what was checked/evidence.

## 11. Tests and checks before finishing

```bash
cd backend && .venv/bin/python -m pytest -q
cd .. && for f in $(find frontend/js -name '*.js'); do node --check "$f" || echo "FAIL $f"; done
```

Cover new workflow rules with tests in `backend/tests/` (use the TestClient fixtures in `conftest.py`). Keep the suite fast and offline; mock external AI calls.

## 12. Documentation

Update `docs/MODULE_MAP.md`, `docs/FEATURE_STATUS.md` and `docs/VALIDATION_AND_VERIFICATION.md` when you add modules, endpoints, tables, pages or checks. Record anything you could not verify (for example UI not viewed in a browser).
