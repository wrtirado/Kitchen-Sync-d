# Phase 9 — Dashboard and Operational Polish

## Product Context

**Product:** Home Food Inventory. Dashboard **summarizes existing authoritative data**. Do not create separate dashboard accounting records.

**Depends on:** Phases 1–8 (full closed loop: trips, inventory, recipes, plan, shop, cook, waste).

---

# Overview

Household landing page for food economics + operational state, plus responsive polish, empty states, validation, and common-action shortcuts.

**Deliverable:** Household understands operational and financial state from one landing page. MVP acceptance scenario completable under Docker Compose.

---

# Core Features

## Dashboard Metrics (MVP)

| Metric | Source |
|--------|--------|
| Current Inventory Value | FIFO cost basis of remaining lots |
| Purchases This Month | Acquisition cost via grocery trips / purchase txs |
| Food Consumed Through Cooked Meals This Month | FIFO cost issued to cooked instances |
| Food Waste This Month | FIFO cost of waste txs |
| Planned Meal Cost This Week | Estimated FIFO value of allocations; distinguish stocked vs unresolved shortage |
| Additional Shopping Required for Planned Meals | Unresolved Shortfalls (qty authoritative; cash estimated only if labeled) |
| Planned Meals This Week | Count of active `PLANNED` instances |
| Items Expiring Soon | Lots past/near expiration threshold |

### Dashboard Principle
Projections/queries only. If domain data is wrong, fix domain — don’t special-case dashboard math.

## Operational Polish

- Responsive UI refinement (desktop + mobile)
- Empty states for inventory, recipes, plan, shopping, trips
- Validation message improvements
- Common-action shortcuts: add purchase, adjust, plan meal, edit planned, mark cooked, record waste, open shopping list

---

# User Experience

## Personas Recap

Both household managers need fast visibility into inventory, shortages, trip entry, and understandable costs.

## Landing Experience

Dashboard as default authenticated home. Metrics agree with drill-down inventory/transaction records.

## UX Notes

- Avoid false precision on estimated shopping cash
- Consistent terminology: Actual / Allocated / Available / Shortfall / On Shopping List
- Explain automatic changes elsewhere already built — ensure polish consistency

---

# Technical Architecture

## API

- `GET /dashboard?period=...`

Implementation: aggregation queries over lots, transactions, planned instances, shopping shortfalls. Prefer backend aggregation; do not reimplement inventory formulas in React.

## Testing

- Dashboard totals match fixture domain data
- Period filters
- Estimated vs actual labeling in API payloads
- No divergent “dashboard-only” balances

---

# Development Roadmap

## In Scope

- All MVP dashboard metrics listed above
- Responsive refinement, empty states, validation improvements, shortcuts

## Out of Scope (Future Enhancements — do not build)

Minimum stock/staples, budgets, “What Can We Make?”, expiration-driven recipe recommendations, substitutions/variants, advanced waste analytics, nutrition, leftovers, OCR/barcode, intelligent meal planning, cloud deployment hardening beyond local Compose.

## Acceptance Criteria (MVP Complete)

End-to-end scenario:

1. Two household users can log in.
2. Configure food categories and storage locations.
3. Enter a grocery trip.
4. Purchases create FIFO inventory lots.
5. Aggregate inventory shows physical stock and value.
6. Create recipe from canonical food items.
7. Place recipe on weekly meal plan.
8. Placement creates editable recipe instance.
9. Instance immediately allocates inventory.
10. Insufficient inventory creates Shortfall.
11. Shortfall appears on active shopping list.
12. Later grocery trip partially/fully satisfies shortage.
13. Recipe instance editable before cooking.
14. Mark Cooked issues final quantities from FIFO.
15. Actual cooked-meal cost preserved historically.
16. Allocations and shopping update after cooking.
17. Incorrect cooked-meal data correctable via auditable workflow.
18. Spoiled/discarded inventory recorded and costed.
19. Expiring lots visible.
20. Dashboard metrics agree with underlying records.
21. Entire app runs locally via Docker Compose.

---

# Logical Dependency Chain

1. Verify Phases 1–8 domain correctness
2. Dashboard query endpoint + UI cards
3. Polish empty states / shortcuts / responsive
4. Run full MVP acceptance scenario
5. Stop — do not expand into future enhancements

Build dashboard last.

---

# Risks and Mitigations

## Overbuilding MVP

**Mitigation:** Hold boundary at inventory, recipes, instances, allocation, shopping, trips, cooking, waste, dashboard. Future features consume the core model.

## Dashboard-specific accounting

**Mitigation:** Read-only projections of authoritative txs/lots/instances.

## Estimated planned costs vs actual

**Mitigation:** Label clearly; only cooked meals financially final.

---

# Appendix

## Full-Loop Invariants (reference)

1. Physical inventory never silently negative
2. Every inventory change has transaction history
3. Templates never affect inventory; planned allocates; cooked consumes
4. FIFO only on physical leave; allocation doesn’t reserve lots
5. Cooked cost from actual lots; cooked history requires explicit correction
6. Shopping ≠ inventory; checkoff ≠ purchase; trip submission creates stock
7. Decimal money/qty arithmetic

## Cursor Implementation Guidance

1. One roadmap phase at a time (this is the last MVP phase)
2. Don’t scaffold future features into UI
3. Migrations for model changes; backend tests for domain
4. Financial/inventory calc on backend only
5. DB transactions for multi-step mutations
6. Prefer derived values over redundant persisted balances

## Suggested Task Master Tag

`phase-9-dashboard`
