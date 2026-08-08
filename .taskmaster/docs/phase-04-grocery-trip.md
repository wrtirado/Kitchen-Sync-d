# Phase 4 — Record Grocery Trip

## Product Context

**Product:** Home Food Inventory. Grocery Trip submission creates purchase inventory. Checking items on a shopping list does **not** create inventory.

**Depends on:** Phase 3 (lots, FIFO, inventory UI, food items, locations).

**Note:** Phase 7 will pre-populate trip lines from the shopping list. This phase must work **without** that prefill (manual/empty starting rows OK).

---

# Overview

Low-friction workflow to enter a real grocery run and convert it into purchase lots + inventory transactions atomically.

**Deliverable:** A real grocery run can be efficiently entered and converted into purchase lots.

---

# Core Features

## Record Grocery Trip

### Workflow
1. Open **Record Grocery Trip**
2. Enter store / purchase date / notes (as needed)
3. Enter line items: food item, actual qty, actual total price, storage location, optional expiration
4. Add unexpected purchases
5. Create unknown food items inline if necessary
6. Submit → inventory updates immediately

### On Submission (atomic)
- Create `GroceryTrip` record
- Create one `InventoryLot` per purchased line
- Create purchase inventory transactions
- Compute unit_cost from total cost ÷ quantity (canonical)
- Convert entered units to food item canonical unit via conversion service
- All-or-nothing transaction

### Food Item Creation
Inline create for unknown items during trip entry (name, category, canonical unit) without leaving the flow.

### Shopping Requirement vs Purchase Quantity
When shopping list exists later: buying more/less than required must still create lots for **actual** purchased qty. Remaining shortfall handling is Phase 7.

Primary UX objective: **Entering a normal grocery trip should require as little repeated data entry as possible.**

## Grocery Trip History

List/detail of past trips with linked lots.

---

# User Experience

## Flow: Record a Grocery Trip

As in Core Features. Prefill from shopping list is Phase 7 — leave an extension point (e.g. accept optional prefill payload) without requiring shopping-list domain.

## UX Notes

- Minimal navigation to “Add purchase”
- Confirm submission summary (items, totals)
- Mobile-friendly form (kitchen/shopping use)
- Avoid forcing lot-level thinking; user enters purchase lines

---

# Technical Architecture

## Models

### GroceryTrip
id, household_id, store, purchase_date, notes, created_by, created_at

### InventoryLot
Link `grocery_trip_id` on create (was nullable in Phase 3).

## Services

- `record_grocery_trip` domain service owns the atomic multi-lot create
- Reuses unit conversion + inventory transaction writers from Phase 3

## API

- `GET /grocery-trips`
- `POST /grocery-trips`
- `GET /grocery-trips/{id}`

## Transaction Boundaries

**Record Grocery Trip:** either all lots/transactions created or none.

## Testing

- Trip creates N lots with correct remaining/original qty and unit_cost
- Unit conversion on entry
- Inline food item creation mid-trip
- Rollback on partial failure
- Inventory aggregates update after trip
- Household scoping

---

# Development Roadmap

## In Scope

- Grocery-trip entry workflow UI
- Architecture for pre-populated rows (empty or stub OK)
- Actual qty/cost entry, location, optional expiration
- Unexpected items + inline FoodItem creation
- Atomic submission + trip history

## Out of Scope

Shopping-list-driven prefill (Phase 7), meal planning, cooking.

## Acceptance Criteria

1. User records a grocery trip with multiple lines.
2. Submission creates FIFO-ready purchase lots and transactions.
3. Aggregate inventory reflects new Actual and value.
4. Failed submission leaves no partial lots.
5. Trip history is viewable.

---

# Logical Dependency Chain

1. GroceryTrip model + API
2. Domain submit service on top of Phase 3 lot/tx writers
3. Entry UI + inline food item create
4. History UI
5. Extension point ready for Phase 7 prefill

Add grocery trip before meal planning so inventory can be populated efficiently.

---

# Risks and Mitigations

## Inventory accuracy vs user burden

**Mitigation:** Automate lot/tx creation from trip; minimize re-entry; later shopping prefill reduces work further.

## Checkoff ≠ inventory

**Mitigation:** Only trip submission creates stock. Document in UI copy if checkboxes appear later.

---

# Appendix

## Invariants

- Grocery Trip submission creates purchase inventory
- Grocery-list checkoff does not create inventory (future)
- Monetary/qty Decimal arithmetic

## Suggested Task Master Tag

`phase-4-grocery`
