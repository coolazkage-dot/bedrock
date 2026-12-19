# BEDROCK — Development Roadmap

This roadmap starts from the state after the Master Platform Transformation. Phases 1–7 of the transformation are largely complete; the items below close gaps and move toward Southern African expansion.

## Completed in this transformation

1. Audit and six Phase 1 documents.
2. BEDROCK AI: provider-independent layer, fallback, context, labelled sources, conversations, assistant page.
3. Land Intelligence: OSM/Leaflet search page, filters, verification workflow with events, documents, scope/evidence display, "Use this plot in Architect".
4. Architect: extended brief, editable room dimensions, indicative openings, saved designs/revisions/restore/delete, comparison, estimate link, preliminary labels.
5. Estimation: line-item engine with ten fields per line, all cost groups, timeline, currency handling, budget comparison, scenarios, saved estimates, estimate page.
6. Supply upgrades: minimum order quantity, enquiries with replies, completed-order ratings, supplier verification record, explainable recommendations, UI updates.
7. Professionals: directory, filters, public profile with privacy rules, verification wording, quotation request.
8. Additive DB migrations and tests (49 passing).

## Near-term priorities

### P1 — Close honesty and usability gaps
- Admin review screen for land verification (status changes with checklist and evidence upload), replacing API-only workflow.
- Server-side keyword search for listings and pagination.
- Document/image upload storage (local or object storage) replacing URL-only fields for land documents and product images.
- Professional workspace page for enquiries/quotes; allow professionals to reply to customer requests from the new UI.
- Saved estimate line editing or a re-price with current rates action.
- Product edit form in supplier portal for all fields (name, category, specs, minimum order).

### P2 — Deeper product capability
- Architect: wall/opening graph with door and window placement, roof geometry per roof type, drag editing, multi-floor stair voids, plan export (SVG/PDF/DXF).
- Estimation: editable line items, VAT/statutory fees, town/supplier rate library, side-by-side saved-estimate comparison, BoQ export with disclaimers.
- Land: polygon boundaries only from licensed survey data, saved searches, listing expiry reminders.
- Supply: supplier price lists, delivery cost per town, email/WhatsApp notifications for enquiries and offers, richer review breakdown.
- AI: streaming responses, intent coverage for all listed topics, provider health reporting, prompt/answer audit log.

### P3 — Platform and operations
- Replace additive migrations with Alembic versioned migrations and a backup command.
- Unified navigation, account header and CSS system across old and new pages.
- Dashboards driven entirely by live APIs, with a project home page combining land, design, estimate, materials, AI and professionals.
- Playwright smoke tests for every page; CI running pytest + node --check.

## Later phases (not built)

- **Proof / Verify:** professional sign-off workflows, document authentication, inspection records.
- **Finance:** quotes to contracts, payment milestones, cash-flow tracking.
- **Build / Monitor:** progress updates, site diaries, photo logs, milestone tracking.
- **Manage / Maintain:** maintenance schedules, service reminders, asset register.
- **Southern Africa expansion:** multi-country towns, currencies, provinces and regulatory checklists behind a country configuration; keep Zimbabwe as the default.

## Constraints to keep

- Never present sample rates, demo records, rule-based answers or unverified listings as verified fact.
- Never invent ownership, stock, prices, qualifications or approvals.
- Keep existing endpoints working; add new routes or additive fields instead of breaking callers.
- Keep the frontend build-free (plain ES modules) unless the project explicitly adopts a build step.
