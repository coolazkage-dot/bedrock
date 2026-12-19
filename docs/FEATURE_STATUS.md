# BEDROCK — Feature Status

Status legend: **Done** = implemented and covered by backend tests; **Done (UI not visually reviewed)** = implemented, syntax-checked but not viewed in a browser; **Partial** = core works with listed gaps; **Demo** = rule-based/sample implementation clearly labelled; **Not built**.

Note: the Phase 7 request text supplied for this transformation is cut off after the word "Specialisations". Phases 1–6 and the listed Phase 7 items are covered below; any Phase 7 requirements after that point were not received.

## Phase 1 — Codebase audit and documents

| Item | Status | Notes |
|---|---|---|
| Audit backend, frontend, modules, models, routes, schemas, auth, accounts, supply, architect, JS/CSS, tests, docs | Done | See `docs/MODULE_MAP.md` and `docs/PRODUCT_ARCHITECTURE.md` |
| `docs/MODULE_MAP.md` | Done | Every module has the nine required sections |
| `docs/PRODUCT_ARCHITECTURE.md` | Done | System shape, data model, honesty rules, flows, config |
| `docs/FEATURE_STATUS.md` | Done | This file |
| `docs/DEVELOPMENT_ROADMAP.md` | Done | |
| `docs/HOW_TO_EDIT.md` | Done | |
| `docs/VALIDATION_AND_VERIFICATION.md` | Done | |
| Keep working modules; no duplicate features; no deleted functionality | Done | Old `/estimate`, `/enquiries`, `/listings/{id}/verify`, notification/seed endpoints, old supply UI and Architect flows remain |

## Phase 2 — BEDROCK AI

| Feature | Status | Notes |
|---|---|---|
| Shared intelligence layer understanding project context | Done | Access-checked projects, design, estimate, materials, budget, listing |
| Provider-independent integration (providers, models, endpoints, keys via env) | Done | `rule_based`, `openai`, `openai_compatible`, `anthropic`, `gemini`; no hardcoded keys |
| Fallback behaviour | Done | Provider failure falls back to rule-based engine and says so; tested |
| No key leakage | Done | `GET /ai/providers` never returns keys; tested |
| Rule-based answers are clearly DEMO MODE, not "advanced AI" | Done | `mode: rule_based_demo`, label in response and UI |
| Distinguish AI-generated / verified DB / calculated / external / assumption | Done | `sources[].type` with five labels; UI badges |
| Must not invent ownership, stock, prices, qualifications, approvals | Done | Prompt rules + context only from DB + refusal wording |
| Topics: concepts, property, land, briefs, terminology, materials, cost, planning, suppliers, progress, maintenance, infrastructure | Partial / Demo | Rule engine has intents for budget, land, professionals, next steps, maintenance, timeline, terminology, project summary, supply reuse; other topics fall back to labelled rule-based guidance or external provider |
| Project context maintained | Done | Conversation linked to optional `project_id`; `/ai/context` preview |
| Frontend assistant page | Done (UI not visually reviewed) | `assistant.html` |
| Supports the example questions | Partial | Cost, materials, suppliers, cheaper alternatives, professionals, next step, budget overrun covered; "What can I build on this land?" gives general, non-approval guidance |

## Phase 3 — BEDROCK Land Intelligence

| Feature | Status | Notes |
|---|---|---|
| Interactive Zimbabwe map with OSM-compatible technology | Done (UI not visually reviewed) | Leaflet 1.9.4 + OpenStreetMap tiles; fallback notice without CDN |
| Search by province, city/town, neighbourhood | Done | Server filters; fixed town list |
| Listings (land and houses) | Done | Public search returns verified + labelled demo |
| Residential, commercial, agricultural, industrial (and mixed-use) | Done | `category` filter and field |
| Land size, asking price, currency, coordinates | Done | USD/ZWG stored; price per m² shown |
| Road accessibility; nearby infrastructure; water; electricity; drainage/environment; zoning where available | Done | Detail fields, zoning source field, notes |
| Listing photographs; seller/agent information; property documents | Done | URLs/lists; documents are metadata links |
| Verification statuses (8) | Done | Constants, checks and transitions |
| Verified listing shows what/whom/when/evidence | Done | Public detail + `/land/listings/{id}/verification` |
| Uploading a document does not verify | Done | Moves to `documents_received`; tested |
| No invented boundaries, roads, ownership | Done | Only town-centre coordinates; explicit notes; no polygons |
| "Use this plot in Architect" flow | Done (UI not visually reviewed) | Listing → `sessionStorage` → `index.html` |

## Phase 4 — BEDROCK Architect

| Feature | Status | Notes |
|---|---|---|
| Natural-language request to structured brief | Done (rule-based DEMO) | Client + `POST /architect/brief`; includes requirements, rooms, style, site constraints, accessibility, energy, material preferences, budget, assumptions |
| Editable floor plans and room dimensions | Partial | Room width/depth editing on template grid; no drag-and-drop or wall/opening editing |
| 2D visualisation | Done | SVG plan with dimensions, indicative door and window marks |
| 3D visualisation | Done | Existing Three.js viewer driven by same layout |
| Building components, doors, windows, roof types, structural components | Partial / Demo | Roof types and room boxes; doors/windows indicative counts and marks only; no structural design |
| Material selection | Done | Roof cover selector + supply product matches; brief material preferences |
| Design revisions | Done | Saved designs, PATCH increments version, revisions list, restore |
| Design comparisons | Done | Three-concept comparison table in Design tools |
| Preliminary material schedules | Done | Indicative materials in info panel; full schedule through Supply/Estimate |
| Geometry/CAD engine where practical | Partial | Procedural metre-grid templates with editable dimensions, not a CAD kernel |
| Clearly labelled preliminary concepts; no structural/compliance claims | Done | Labels in page, info panel, saved design response |
| Associated with a project | Done | Optional `project_id` on saved designs |
| Commercial/multi-use | Not built | Rejected with a message; houses only |

## Phase 5 — BEDROCK Estimation

| Feature | Status | Notes |
|---|---|---|
| Materials, labour, transport, equipment, professional fees, contingency | Done | Separate groups and toggles/percentages |
| Preliminary timelines | Done | Weeks, phases, basis, note |
| Currency conversion | Done | Only via stored exchange rates with source/date; otherwise subtotals by currency |
| Budget comparisons | Done | Status, variance, variance %; non-comparable case noted |
| Economy/standard/premium options | Done | Engine + compare endpoint + UI compare |
| Each line has 10 required fields | Done | Description, qty, unit, unit price, total, currency, source, source date, assumptions, confidence/verification status; tested |
| Users change assumptions and recalculate | Done | Contingency, rates, percentages, flags, quality, area, currency; UI recalculates |
| Compare materials and suppliers | Partial | Engine uses available supplier product per requirement and records price status; no side-by-side supplier line comparison yet |
| Not presented as certified BoQ | Done | Labelled everywhere; exclusions and sample-rate disclaimers |
| Editable saved estimates | Partial | Estimates are saved snapshots per project; no edit-in-place of saved lines |

## Phase 6 — BEDROCK SUPPLY

| Feature | Status | Notes |
|---|---|---|
| Supplier registration and profiles | Done | Existing + verification record and rating |
| Product catalogue, photos, descriptions, specs, brands, categories | Done | Photo URL field; supplier portal form |
| Stock availability, locations, prices, currency | Done | Availability + inventory; currency rules preserved |
| Minimum order quantities | Done | New column + schema + UI display and form field |
| Delivery information | Done | Supplier and product delivery fields |
| Quotations; compare responses | Done | Request → offers → select → complete → review |
| Product comparisons | Done | Existing compare view; min order added to cards |
| Price history | Done | Existing history + price dates and status shown |
| Saved products | Done | Existing endpoints/UI |
| Supplier ratings from genuine completed transactions | Done | Review allowed only once after selected offer marked completed; tested |
| Customer enquiries | Done | Product/supplier enquiry, supplier reply, close; supplier portal section |
| Procurement lists / project material requirements | Done | Existing materials + shopping list + export |
| Suppliers manage own inventory and prices | Done | Existing update stock/price; min order at creation |
| Product recommendation engine with reasons | Done | Price, tier, availability, location, delivery, application, specs, freshness; `/supply/recommendations` |
| Never call demo products real inventory; no stale price as current | Done | Demo/stale badges and warnings preserved and included in scoring |
| Supplier verification workflow | Done | Status, what checked, evidence, by whom, when, timeline; admin only |
| Product image upload | Not built | URLs only |

## Phase 7 — Professional network

| Feature | Status | Notes |
|---|---|---|
| Professional directory (13 categories + other) | Done | Architects, civil/structural engineers, quantity surveyors, land surveyors, contractors, builders, electricians, plumbers, interior designers, project managers, property agents, other |
| Professional profiles | Done (reuses account/professional profile) | Public profile view; editing via existing profile page |
| Portfolios | Partial | Existing profile portfolio data surfaced; restricted to members when configured; no upload |
| Qualifications | Partial | Self-submitted list surfaced; not independently checked unless a verification step is recorded |
| Experience | Done | Years and bio self-reported; labelled |
| Service locations | Done | City/province and service areas filter |
| Specialisations | Done | Filter and profile display |
| Verification | Done | Per-category admin verification steps from `pro_roles`, shown with explicit "verified steps recorded" wording; registration alone shown as unverified |
| Quotation request from profile | Done (UI not visually reviewed) | Uses legacy `POST /enquiries`; customers only |
| Professional replies in new UI | Not built | Exists in legacy dashboard flow only |
| Requirements after "Specialisations" in the supplied text | Unknown | Request was truncated; not implemented |

## Non-functional requirements

| Requirement | Status |
|---|---|
| Do not rewrite/delete working modules | Done — additive changes; legacy `listings-page.js` dependencies (`google-maps.js`) remain on disk though the new page uses Leaflet |
| Do not fabricate data | Done — demo/sample labels; no automatic seeding |
| Mobile-friendly | Done by responsive CSS; not visually reviewed on devices |
| Tests | Done — 49 backend tests pass; no frontend automated tests |
| DB persistence | Done — new tables + additive columns; no Alembic |
| Docs | Done — six Phase 1 docs + existing `PRODUCT_INTELLIGENCE.md` + README update |
| Package/deliverable ZIP | Done — regenerated after final checks |
