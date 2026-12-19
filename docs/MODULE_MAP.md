# BEDROCK — Module Map

Audit of the codebase after the Master Platform Transformation. Each module lists purpose, functionality, frontend files, backend files, database dependencies, API endpoints, limitations, recommended improvements and testing instructions.

Conventions used below:
- API paths are relative to `window.BEDROCK.API_BASE` (default `http://localhost:8000`).
- "Auth" means a `Authorization: Bearer <token>` header from `localStorage/sessionStorage["bedrock.token"]`.
- Roles: `customer`, `agent`, `supplier`, `administrator`, `professional` (via workspace/categories).
- "DEMO MODE" means rule-based keyword matching, not a language model or CAD kernel.

---

## 1. Authentication and security

- **Purpose:** Register, log in, issue/verify JWT tokens, enforce roles and workspaces, optional-user lookup.
- **Existing functionality:** `POST /auth/register` (simple and full sign-up), `POST /auth/login` (email or identifier), `POST /auth/logout`, `POST /auth/switch` (workspace); token creation/verification and `require_role`, `require_workspace`, `current_user`, `optional_user`, `can_access_project` helpers. Passwords hashed with PBKDF2.
- **Frontend files:** `frontend/login.html`, `frontend/signup.html`, `frontend/reset.html`, `frontend/assets/login.js`, `frontend/assets/signup.js`, `frontend/js/landing/ui/login-form.js`, `frontend/js/landing/ui/signup-form.js`, `frontend/js/platform/core.js`.
- **Backend files:** `backend/bedrock/routers/auth.py`, `backend/bedrock/security.py`, `backend/bedrock/schemas.py`, `backend/bedrock/roles.py`.
- **Database dependencies:** `users`, `pro_roles`, `user_profiles` (via accounts).
- **API endpoints:** `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `POST /auth/switch`.
- **Current limitations:** Tokens are valid for one hour and there is no refresh token. The landing-page demo log-in dialog only validates fields; real sign-in uses `login.html`. No email verification.
- **Recommended improvements:** Refresh tokens, email verification, password policy feedback, rate limiting.
- **Testing instructions:** `cd backend && .venv/bin/python -m pytest -q tests/test_auth.py`. Manual: sign up on `signup.html`, log in, confirm the header shows Dashboard/Profile/Settings/Sign out.

## 2. Accounts, profiles, settings and onboarding

- **Purpose:** Full account system merged from the earlier full8 build: profile, notifications, preferences, privacy, professional profile, onboarding, password reset, support/delete request.
- **Existing functionality:** `accounts/service.py` with `register_full`, profile read/update, notification preferences, onboarding steps, professional profile and role listing, settings meta; routers are mounted in `app.py` through `accounts.routers`.
- **Frontend files:** `frontend/profile.html`, `frontend/settings.html`, `frontend/onboarding.html`, `frontend/assets/profile.js`, `frontend/assets/profile-pro.js`, `frontend/assets/settings/*.js`, `frontend/assets/onboarding*.js`.
- **Backend files:** `backend/bedrock/accounts/{constants,deps,models,service,validators,routes_account,routes_meta,routes_pro,routes_profile,routes_reset,routes_settings}.py`.
- **Database dependencies:** `users` (extra profile columns), `user_profiles`, notification/preferences tables defined in `accounts/models.py`.
- **API endpoints:** `/users/account`, `/users/profile`, `/users/notifications`, `/users/preferences`, `/users/onboarding`, `/users/onboarding/{kind}`, `/users/roles`, `/users/professional-profile`, `/users/public/{username}`, `/users/account/delete-request`, `POST /auth/forgot-password`, `POST /auth/reset-password`.
- **Current limitations:** Forgot-password returns a reset token in the response for development; no mail server is wired.
- **Recommended improvements:** Email delivery for reset links, avatar upload storage, account deletion job.
- **Testing instructions:** `pytest -q tests/test_accounts.py`. Manual: open `profile.html` and `settings.html` while signed in.

## 3. Projects and project members

- **Purpose:** Customer projects that own estimates, designs, project materials and AI context.
- **Existing functionality:** Create/list/get projects, invite or add members, project-scoped material lines (supply), project estimates (estimation), designs linked to projects (architect).
- **Frontend files:** `frontend/js/supply/materials.js`, `frontend/js/estimate/estimate-page.js`, `frontend/js/architect/design-tools.js`, `frontend/dashboards.html` + `frontend/js/dashboards/*.js`.
- **Backend files:** `backend/bedrock/routers/projects.py`, `backend/bedrock/models.py`, `backend/bedrock/security.py` (`can_access_project`), `backend/bedrock/supply/routes_projects.py`.
- **Database dependencies:** `projects`, `project_members`, `estimates`, `project_materials`.
- **API endpoints:** `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}`, `POST /projects/{id}/members/{user_id}`.
- **Current limitations:** Project creation is aimed at customer workspaces; no project archive/delete UI.
- **Recommended improvements:** Project home page combining land, design, estimate, materials and AI conversation; archive/restore.
- **Testing instructions:** `pytest -q tests/test_projects.py`. Manual: from `estimate.html` or `supply.html#materials`, create a project and confirm it appears in both.

## 4. Legacy conceptual estimate (`POST /estimate`)

- **Purpose:** Original single-figure conceptual cost estimate kept for compatibility.
- **Existing functionality:** `bedrock/estimate.py` calculates base area × sample rate + pool/solar + 10% contingency. The older test expects a fixed result (`base=62000`, total 75000×1.1).
- **Frontend files:** none directly; `frontend/js/architect/costing.js` implements the studio's client-side conceptual estimate (sample rates, contingency, material approximations).
- **Backend files:** `backend/bedrock/routers/estimates.py`, `backend/bedrock/estimate.py`, `backend/bedrock/schemas.py`.
- **Database dependencies:** none.
- **API endpoints:** `POST /estimate`.
- **Current limitations:** No line items, no sources or dates. The new `estimation` module is separate and does not replace it.
- **Recommended improvements:** Keep as a thin wrapper over `estimation.engine` only if callers agree; otherwise leave unchanged.
- **Testing instructions:** `pytest -q tests/test_estimate.py`.

## 5. Listings (legacy property router + Land Intelligence)

- **Purpose:** Public search for land and houses, listing creation by agents/administrators and verification.
- **Existing functionality:** Public `GET /listings` returns only verified or `is_demo` records; filters: kind, town, province, neighbourhood, category, road_access, water, electricity, min/max price, min/max size, min bedrooms, verified_only, map box; `GET /listings/{id}` is visible to owner/admin even when unverified; `POST /listings` creates a listing with status `submitted` (not public); legacy `POST /listings/{id}/verify` still works and records a quick-verification event; `/mine` lists the agent's own listings.
- **Frontend files:** `frontend/listings.html`, `frontend/js/listings-page.js`, `frontend/js/listings/listing-card.js`, `frontend/js/listings/map-view.js` (Leaflet + OSM), `frontend/js/architect/land-tab.js` (inside `index.html` Land tab), `frontend/js/land/*`.
- **Backend files:** `backend/bedrock/routers/listings.py`, `backend/bedrock/land/{constants,models,service,routes}.py`, `backend/bedrock/routers/admin.py` (`/seed-demo`).
- **Database dependencies:** `listings` (+ additive columns), `land_details`, `listing_documents`, `listing_verification_events`.
- **API endpoints:** `GET /listings`, `GET /listings/mine`, `GET /listings/{id}`, `POST /listings`, `POST /listings/{id}/verify`; Land Intelligence: `GET /land/meta`, `POST /land/listings/{id}/submit`, `POST /land/listings/{id}/documents`, `GET /land/listings/{id}/verification`, `POST /land/admin/listings/{id}/status`.
- **Current limitations:** No file uploads (documents are links/titles). No boundary polygons. Province/town metadata is a fixed list. Public keyword search is client-side only. Legacy add-listing form on `index.html` Land tab writes to browser storage only.
- **Recommended improvements:** Server-side keyword search, document upload storage, saved searches, admin verification dashboard, expiry job for outdated listings.
- **Testing instructions:** `pytest -q tests/test_listings.py tests/test_platform.py -k "land or migration"`. Manual: `listings.html`, search, open a demo listing, sign in as agent, add a listing, sign in as administrator and call `/land/admin/listings/{id}/status` with `verified_within_scope`, `what_checked` and `evidence`, then confirm the detail page shows scope, reviewer, time and evidence.

## 6. Dashboards and navigation

- **Purpose:** Role-aware menus, dashboard data for customer/professional/agent/supplier/admin views.
- **Existing functionality:** `GET /dashboard` returns menus from `navigation.py`; `frontend/dashboards.html` renders panels (overview, projects, enquiries, professional tools) using `js/dashboards/*`.
- **Frontend files:** `frontend/dashboards.html`, `frontend/js/dashboards-page.js`, `frontend/js/dashboards/{data,state,shell,views}.js`.
- **Backend files:** `backend/bedrock/routers/dashboard.py`, `backend/bedrock/navigation.py`.
- **Database dependencies:** users, projects, enquiries, listings.
- **API endpoints:** `GET /dashboard`.
- **Current limitations:** Dashboards page still partly uses its own demo state; new platform modules are reachable from the top bars instead.
- **Recommended improvements:** Consolidate dashboard views to use live APIs and add links to AI, Estimate, Land and Professionals.
- **Testing instructions:** `pytest -q tests/test_dashboards.py`.

## 7. Enquiries and professional quotations (legacy)

- **Purpose:** Customers send quotation requests to professionals; professionals answer without seeing customer identity.
- **Existing functionality:** `POST /enquiries` (customer workspace, optional `to_user_id`), `/enquiries/mine`, `/enquiries/{id}/quotes`; professional side `/pro/enquiries`, `POST /pro/enquiries/{id}/quote`. Category and `to_user_id` validity checked. The Professionals page uses `POST /enquiries` from a signed-in customer.
- **Frontend files:** `frontend/professionals.html`, `frontend/js/professionals/professionals-page.js`, `frontend/js/dashboards/views.js` (enquiries view), `frontend/assets/dashboard-enquiries.js`.
- **Backend files:** `backend/bedrock/routers/enquiries.py`, `backend/bedrock/schemas.py` (`EnquiryIn`, `QuoteIn`), `backend/bedrock/models.py` (`Enquiry`, `Quote`).
- **Database dependencies:** `enquiries`, `quotes`, `pro_roles`.
- **API endpoints:** `POST /enquiries`, `GET /enquiries/mine`, `GET /enquiries/{id}/quotes`, `GET /pro/enquiries`, `POST /pro/enquiries/{id}/quote`.
- **Current limitations:** No UI for professionals to reply from the Professionals page; that lives in the dashboard/professional workspace. No messaging thread beyond one quote per reply.
- **Recommended improvements:** A professional workspace page for enquiries and quotes; notifications.
- **Testing instructions:** covered by `tests/test_dashboards.py` and the quotation flow. Manual: sign in as a customer on `professionals.html`, open a profile, send a request.

## 8. BEDROCK SUPPLY — catalogue, suppliers, pricing, project materials, quotations, intelligence

- **Purpose:** Construction marketplace: supplier profiles and catalogues, price intelligence, project material lists, quotation requests and supplier offers.
- **Existing functionality:**
  - Categories, product search with filters and Units rule (prices never added across different units), product detail, alternatives by economy/standard/premium within the same category and unit, smart substitutions, price history.
  - Suppliers: register/update own business, catalogue CRUD, inventory update, CSV import, saved products, verification endpoint with what was checked/evidence/timeline.
  - Pricing: price display with status, stale flag, currency handling, admin exchange rates; currencies are only combined through a stored rate.
  - Project materials: manual lines, generate from design/ask, refresh prices, cost summary, shopping list, CSV/Markdown export, status/delivery fields.
  - Quotations: customer requests, supplier offers, customer selects one, complete selected offer, then review.
  - Engagement: product/supplier enquiries with supplier reply and close; ratings only from completed selected offers; explainable recommendation engine (`/supply/recommendations`, `/supply/products/{id}/recommendations`) scoring price, tier, availability, location, delivery, application and freshness with reasons/warnings.
  - Intelligence: `/intelligence/ask`, `/intelligence/design-materials`, `/supply/natural-search`, `/supply/substitutions`, `/supply/assumptions`.
  - Seed demo: administrator-only `/supply/admin/seed-demo`; every row `is_demo=True`, `price_status="demo"`.
- **Frontend files:** `frontend/supply.html`, `frontend/js/supply/{supply-page,state,api,ui,marketplace,product-detail,compare,suppliers,materials,ask,quotations}.js`, `frontend/css/supply.css`, `frontend/js/architect/materials-panel.js`, `frontend/js/supply/ask.js` inside Architect.
- **Backend files:** `backend/bedrock/supply/{categories,models,schemas,suppliers,products,pricing,inventory,ingestion,intelligence,seed_demo,substitutions,recommendations,engagement,quotations,routes_catalogue,routes_projects,routes_intelligence,routes_engagement}.py`, `backend/bedrock/routers/supply.py`, `backend/bedrock/models.py` (`SupplierEnquiry`, `SupplierReview`, `SupplierVerificationEvent`).
- **Database dependencies:** `suppliers`, `products`, `product_categories`, `inventory_records`, `price_history`, `exchange_rates`, `data_sources`, `saved_products`, `project_materials`, `supply_quotation_requests/items/responses`, `supply_enquiries`, `supplier_reviews`, `supplier_verification_events`. Additive columns: `products.min_order_qty`, `supply_quotation_responses.completed_at`.
- **API endpoints:** see section 8 list below.
- **Current limitations:** No image upload (URLs only). Supplier portal does not edit every product field (name, category, specs) after creation; only price, availability and minimum order at creation. No email notifications for enquiries or offers. Ratings are a simple average. Recommendation scores are heuristics. Demo catalogue is optional and never auto-loaded.
- **Recommended improvements:** Full product edit form, image upload, email/WhatsApp notifications, supplier response SLAs, saved-search alerts, richer quality signals.
- **Testing instructions:** `pytest -q tests/test_supply.py tests/test_platform.py -k "supply or recommendation or review or enquiry"`. Manual: register supplier in `supply.html#supplier-portal`, add product with minimum order, open product detail, send enquiry, reply as supplier, create quotation request, select offer, mark completed, review.

### Supply endpoints (prefix as shown)

| Area | Endpoints |
|---|---|
| Catalogue | `GET /supply/categories`, `POST /supply/admin/categories`, `GET /supply/products`, `GET /supply/products/compare`, `GET /supply/products/{id}`, `GET /supply/products/{id}/alternatives`, `GET /supply/products/{id}/price-history`, `PATCH /supply/products/{id}`, `PUT /supply/products/{id}/inventory`, `POST /supply/products/{id}/price-history` |
| Suppliers | `GET /supply/suppliers`, `GET /supply/suppliers/mine`, `POST /supply/suppliers`, `PATCH /supply/suppliers/mine`, `GET /supply/suppliers/{id}`, `GET /supply/suppliers/{id}/catalogue`, `GET /supply/suppliers/{id}/verification`, `POST /supply/admin/suppliers/{id}/verify`, `GET/POST/DELETE /supply/saved`, `POST /supply/suppliers/mine/import-csv`, `GET/POST /supply/suppliers/mine/products` |
| Pricing | `GET /supply/exchange-rates`, `POST /supply/admin/exchange-rates`, `GET/POST /supply/data-sources`, `POST /supply/admin/seed-demo` |
| Engagement | `POST /supply/enquiries`, `GET /supply/enquiries/mine`, `POST /supply/enquiries/{id}/close`, `GET /supply/supplier/enquiries`, `POST /supply/supplier/enquiries/{id}/reply`, `POST /supply/quotations/{rid}/responses/{id}/complete`, `POST /supply/quotations/{rid}/responses/{id}/review`, `GET /supply/suppliers/{id}/reviews`, `GET /supply/recommendations`, `GET /supply/products/{id}/recommendations` |
| Project materials | `GET/POST /projects/{id}/materials`, `POST /projects/{id}/materials/from-design`, `POST /projects/{id}/materials/from-design-with-products`, `POST /projects/{id}/materials/from-ask`, `POST /projects/{id}/materials/refresh-prices`, `GET /projects/{id}/materials/cost`, `GET /projects/{id}/materials/shopping-list`, `GET /projects/{id}/materials/export`, `PATCH/DELETE /projects/{id}/materials/{mid}` |
| Quotations | `POST /supply/quotations`, `GET /supply/quotations/mine`, `GET /supply/quotations/{id}`, `POST /supply/quotations/{id}/responses`, `GET /supply/supplier/quotations`, `POST /supply/quotations/{id}/select/{rid}` |
| Intelligence | `POST /intelligence/ask`, `POST /intelligence/design-materials`, `GET /supply/natural-search`, `GET /supply/substitutions`, `GET /supply/assumptions` |

## 9. BEDROCK AI

- **Purpose:** Shared, provider-independent assistant that understands project context and answers built-environment questions while labelling every kind of information.
- **Existing functionality:**
  - Rule-based assistant (DEMO MODE, not a language model) with intents: budget analysis, land questions, professionals, next steps, maintenance, timeline, terminology, project summary, supply reuse.
  - Provider layer (`providers.py`): `rule_based` (default), `openai`, `openai_compatible`, `anthropic`, `gemini`; env config with optional per-provider overrides; HTTP via `urllib`; never returns API keys in `describe()`; failures fall back to the rule-based engine and the response says so.
  - Context (`context.py`): access-checked projects, saved design, latest estimate, project materials, budget, listing.
  - Persistence: conversations and messages with `meta` (mode, provider, intent, sources, data).
  - Every answer returns `sources` with type labels: `verified_database`, `calculated_estimate`, `ai_generated`, `external_information`, `unverified_assumption`.
  - Rules forbid inventing ownership, stock, prices, qualifications or approvals; external model is given the same instruction and its answer is labelled AI-generated.
- **Frontend files:** `frontend/assistant.html`, `frontend/js/assistant/assistant-page.js`, `frontend/css/platform.css`. Link to the Architect's supply ask remains `frontend/js/supply/ask.js`.
- **Backend files:** `backend/bedrock/ai/{providers,context,assistant,service,schemas,routes,models}.py`.
- **Database dependencies:** `ai_conversations`, `ai_messages`.
- **API endpoints:** `POST /ai/ask`, `GET /ai/providers`, `GET /ai/context`, `GET /ai/conversations`, `GET /ai/conversations/{id}`, `DELETE /ai/conversations/{id}`.
- **Environment variables:** `BEDROCK_AI_PROVIDER`, `BEDROCK_AI_MODEL`, `BEDROCK_AI_API_KEY`, `BEDROCK_AI_BASE_URL`, `BEDROCK_AI_FALLBACK`, `BEDROCK_AI_TIMEOUT`, `BEDROCK_AI_MAX_TOKENS`, plus optional `BEDROCK_AI_<PROVIDER>_MODEL/API_KEY/BASE_URL`.
- **Current limitations:** Rule-based answers are pattern-matched and limited to known intents. Conversations require sign-in. No streaming responses. External provider responses are not stored with the prompt. No tool/function calling.
- **Recommended improvements:** Streaming, cited project excerpts from the database, more intents, provider health telemetry, AI-assisted brief to backend brief endpoint.
- **Testing instructions:** `pytest -q tests/test_platform.py -k "ai"`. Manual: open `assistant.html`, ask “What is the estimated cost of this project?” with and without a `project_id`; check provider mode card from `/ai/providers`; set no API key and confirm fallback notice.

## 10. BEDROCK Land Intelligence (verification workflow)

- **Purpose:** Zimbabwe-first land and property discovery with an honest verification workflow.
- **Existing functionality:** Province/town/category/status metadata; listing detail with road access, water, electricity, sewer, drainage, environmental notes, zoning + source, seller/agent, nearby infrastructure and photos; documents; verification events; workflow statuses `unverified → submitted → documents_received → information_checked → professional_review_required → verified_within_scope | rejected | expired`. Status `verified_within_scope` requires `what_checked` and `evidence`; public listing includes `verification` object (label, what_checked, scope, evidence, checked_by, checked_at, timeline, note) and documents. Uploading a document moves to `documents_received` only. Unverified non-demo listings are visible only to owner/admin.
- **Frontend files:** `frontend/listings.html`, `frontend/js/listings-page.js`, `frontend/js/listings/listing-card.js`, `frontend/js/listings/map-view.js`.
- **Backend files:** `backend/bedrock/land/{constants,models,service,routes}.py`, `backend/bedrock/schemas.py` (`ListingIn`, `DocumentIn`, `LandStatusIn`), `backend/bedrock/routers/listings.py`.
- **Database dependencies:** `listings` (+ columns), `land_details`, `listing_documents`, `listing_verification_events`.
- **API endpoints:** see section 5; Land Intelligence endpoints under `/land`.
- **Current limitations:** Leaflet/OSM loaded from unpkg (needs internet). No map clustering. No server-side admin UI for status changes (API only). Documents are metadata links, not uploaded files. Town centres are approximate reference points only.
- **Recommended improvements:** Admin review screen, polygon drawing/import with survey data, saved searches, listing expiry reminders, image upload.
- **Testing instructions:** `pytest -q tests/test_platform.py -k "land or migration"`. Manual: see section 5.

## 11. BEDROCK Architect

- **Purpose:** Turn a natural-language building request into a structured brief and three preliminary, editable concepts with 2D/3D views, revisions and comparison.
- **Existing functionality:**
  - Extended rule-based brief parser (DEMO MODE) covering beds, baths, garage, pool, solar, balcony, closet, entertainment, budget, town, quality, style, roof and wall preferences, open plan, requirements, room counts, site constraints, accessibility, energy, material preferences, assumptions and label.
  - Extended structured brief endpoint `POST /architect/brief` (backend rule-based parser).
  - Three procedural concepts (Linear Pavilion, Stacked House, Wing House) with room data shared by 2D SVG plan, 3D Three.js model, floor buttons and costing.
  - Editable room dimensions (`customLayout`) update plan, 3D, area and cost; reset to generated plan; edit commands regenerate affected layouts.
  - 2D plan shows room dimensions plus indicative door and window positions.
  - Save design / save new revision / list saved designs / load / restore revision / delete via `/designs`; designs can link to a project.
  - Compare the three concepts (area, footprint, base, extras, contingency, total, budget status) and open a prefilled full estimate in `estimate.html`.
  - Preliminary labels throughout: not a construction drawing, not structurally checked, no regulatory approval; related material recommendations via BEDROCK SUPPLY.
- **Frontend files:** `frontend/index.html`, `frontend/js/index-page.js`, `frontend/js/architect/{brief-parser,layouts,concepts,costing,state,controller,summary-panel,plan-2d,viewer-3d,site-guidance,location-panel,edit-commands,clarifying-questions,design-tools,materials-panel}.js`, `frontend/css/architect/*`, `frontend/js/tabs.js`.
- **Backend files:** `backend/bedrock/designs/{brief,schemas,models,routes}.py`.
- **Database dependencies:** `designs`, `design_revisions`.
- **API endpoints:** `POST /architect/brief`, `POST /designs`, `GET /designs/mine`, `GET/PATCH/DELETE /designs/{id}`, `POST /designs/{id}/revisions`, `POST /designs/{id}/restore/{revision_id}`.
- **Current limitations:** Procedural room-box geometry, not a CAD/BIM kernel. Stairs, roofs and openings are illustrative; windows/doors are indicative only. Plan editing is dimension-based on template grids; no drag-and-drop. Commercial buildings rejected. 3D relies on Three.js from a CDN. Saved layout is validated lightly.
- **Recommended improvements:** A real wall/opening graph with door/window placement, drag editing, roof geometry from roof type, plan export (SVG/PDF/DXF), structural grid, multi-floor stair voids, proper geometry kernel.
- **Testing instructions:** `pytest -q tests/test_platform.py -k "design or brief"`. Manual: open `index.html`, generate concepts from the sample brief, change a room dimension, view 2D and 3D, save design, edit again, restore a revision, open the estimate link. JS syntax: `node --check frontend/js/architect/*.js`.

## 12. BEDROCK Estimation

- **Purpose:** Preliminary line-item cost estimation with visible sources, assumptions, confidence, currency handling and scenario comparison.
- **Existing functionality:** `calculate_estimate` returns line items (group, item description, quantity, unit, unit price, total price, currency, source, source date, assumptions, confidence, verification status), subtotals by currency and optional combined total using stored exchange rates, budget comparison (status, variance, note), timeline with phases/basis/note, overall confidence with priced-line counts, by-group subtotals, exclusions, documented assumptions, sources, label. Material quantities from building inputs; labour (include flag, quality-based sample rate), transport (percent or fixed), equipment (percent), professional fees (percent), contingency (percent, editable), extras (pool/garage), supplier products used when available and marked as supplier product source with price status (stale warning if stale). `compare_scenarios` returns basic/standard/premium. Saved estimates per project.
- **Frontend files:** `frontend/estimate.html`, `frontend/js/estimate/estimate-page.js`.
- **Backend files:** `backend/bedrock/estimation/{schemas,models,engine,routes}.py`.
- **Database dependencies:** `estimates` (inputs and result JSON), reads `products`, `suppliers`, `product_categories`, `exchange_rates`.
- **API endpoints:** `POST /estimates/calculate`, `POST /estimates/compare`, `GET/POST /projects/{id}/estimates`, `GET/DELETE /estimates/{id}`.
- **Current limitations:** Sample benchmark rates are demonstration values (low confidence when no supplier price, `not_a_verified_market_price` source). No certified Bill of Quantities, no regional rate tables beyond multipliers, no tax/VAT lines, no supplier-specific delivery per line, no labour productivity model. Saved estimates store a snapshot; they do not re-price automatically.
- **Recommended improvements:** Rate library per town/supplier, editable line items with recalculation, VAT and statutory fees, WBS export, comparison of saved estimates, BoQ disclaimer workflow.
- **Testing instructions:** `pytest -q tests/test_platform.py -k "estimate"`. Manual: `estimate.html`; change quality/area/contingency and recalculate; compare scenarios; save to a project; confirm every line shows all ten fields.

## 13. BEDROCK Professionals

- **Purpose:** Public directory of built-environment professionals with privacy-aware contact and recorded verification steps.
- **Existing functionality:** `GET /professionals/meta` (categories, specialisations, availability), `GET /professionals` with filters (q, category, town, specialisation, availability, verified_only) and privacy-aware output (verification is only what an administrator recorded; public profile hides contact fields unless configured public; portfolio restricted to signed-in members), `GET /professionals/{user_id}`. Professional category verification comes from existing `pro_roles` via `POST /pro-roles/{user_id}/{category}/verify` (administrator only). Customer quotation request from the profile page uses legacy `POST /enquiries`.
- **Frontend files:** `frontend/professionals.html`, `frontend/js/professionals/professionals-page.js`; profile editing uses `frontend/profile.html` + `frontend/assets/profile-pro.js`.
- **Backend files:** `backend/bedrock/professionals/{constants,service,routes}.py`, `backend/bedrock/routers/admin.py`, `backend/bedrock/routers/accounts.py`, `backend/bedrock/accounts/routes_pro.py`.
- **Database dependencies:** `users`, `user_profiles`, `pro_roles`, `enquiries`.
- **API endpoints:** `GET /professionals/meta`, `GET /professionals`, `GET /professionals/{user_id}`, `POST /pro-roles/{user_id}/{category}/verify`, `POST /enquiries`.
- **Current limitations:** The original Phase 7 text is truncated after "Specialisations"; profile/portfolio/qualification/experience/service-area/specialisation and verification are supported through existing account/pro-role data, but there is no separate professionals table, no portfolio upload, no professional ratings, and no in-page professional reply UI. Specialisation list is fixed.
- **Recommended improvements:** Dedicated professional profile model with portfolio media, qualification evidence documents, availability calendar, reviews from completed enquiries, verification checklist per category, professional reply workspace.
- **Testing instructions:** `pytest -q tests/test_platform.py -k "professional"`. Manual: `professionals.html`, filter by category/town, open a profile, send a request while signed in as a customer, and call the admin verify endpoint then reload to see the changed verification text.

## 14. Platform frontend shell

- **Purpose:** Shared frontend helpers and navigation for the new pages.
- **Existing functionality:** `platform/core.js`: `$`, `el`, `api`, `errorText`, `token`, `isSignedIn`, `toast`, `money`, `dateText`, `notice`, `select`, `sourceLabels`, `renderAccountLinks`, `base`. `platform.css`: shared visual system and responsive layouts for Assistant, Estimate, Professionals and Land; `listings.html` adds page-local layout styles.
- **Frontend files:** `frontend/css/platform.css`, `frontend/js/platform/core.js`, `frontend/assistant.html`, `frontend/estimate.html`, `frontend/professionals.html`, `frontend/listings.html`, `frontend/assistant.html`; top nav on `supply.html` and `index.html` links the new pages.
- **Backend files:** none.
- **Database dependencies:** none.
- **API endpoints:** none.
- **Current limitations:** Two visual systems coexist: new pages use `platform.css`; existing Architect, Supply, landing and dashboards keep their own CSS. Account header duplication exists between `supply-page.js` and `core.js`.
- **Recommended improvements:** Unify account navigation and one shared stylesheet over time; add automated accessibility checks.
- **Testing instructions:** `node --check` each module; load each page with the backend and confirm no console errors.

## 15. Database, migrations and seed

- **Purpose:** Create tables, apply additive migrations for older databases and seed demo data only on request.
- **Existing functionality:** `database.py` imports all model modules, runs `create_all`, then `apply_additive_migrations(engine)` (idempotent list in `migrate.py`: listings status/category/province/neighbourhood/currency/verified_scope/verified_at/verified_by; products.min_order_qty; supply_quotation_responses.completed_at). `seed.py` and `supply/seed_demo.py` create clearly labelled demo data; API seed endpoints require administrator.
- **Frontend files:** n/a.
- **Backend files:** `backend/bedrock/{database,base,models,migrate,seed}.py`, `backend/bedrock/supply/{models,seed_demo}.py`, `backend/bedrock/land/models.py`, `backend/bedrock/designs/models.py`, `backend/bedrock/estimation/models.py`, `backend/bedrock/ai/models.py`, `backend/bedrock/accounts/models.py`.
- **Database dependencies:** all tables.
- **API endpoints:** `POST /seed-demo`, `POST /admin/seed-demo`, `POST /supply/admin/seed-demo` (administrator only).
- **Current limitations:** No Alembic. Additive migrations only add columns; they cannot rename or drop. Back up the database before upgrading. Demo data never auto-loads.
- **Recommended improvements:** Alembic with versioned migrations, backup command, data integrity checks.
- **Testing instructions:** `pytest -q tests/test_platform.py -k migration` (creates an old-shape table, runs migrations twice, verifies added columns and preserved rows).

## 16. Tests

- **Purpose:** Backend regression coverage.
- **Existing functionality:** `backend/tests/` has `conftest.py` (temporary SQLite DB, TestClient, helper factories) and `test_auth.py`, `test_accounts.py`, `test_projects.py`, `test_estimate.py`, `test_listings.py`, `test_dashboards.py`, `test_supply.py`, `test_platform.py` (land workflow, estimation, AI rule-based/context/conversations, AI provider success/fallback/no key leak, design brief/revisions, professional directory/privacy, supply enquiries/reviews/recommendations/verification, migrations). Last run: 49 passed, 9 warnings.
- **Frontend files:** no automated frontend tests.
- **Backend files:** `backend/tests/*`.
- **Database dependencies:** temporary SQLite per test session/function as configured in `conftest.py`.
- **API endpoints:** exercised through FastAPI `TestClient`.
- **Current limitations:** No frontend unit tests or browser tests. External AI provider calls are mocked.
- **Recommended improvements:** Playwright smoke tests for each page; contract tests for new endpoints; coverage reporting.
- **Testing instructions:** `cd backend && .venv/bin/python -m pytest -q`.
