# Phase 3 — Purchase Lots and Inventory Engine

## Product Context

**Product:** Home Food Inventory. Inventory (purchase lots) is the source of truth for physical stock. FIFO costing is mandatory. Aggregate views hide lot complexity.

**Depends on:** Phase 2 (FoodItem, categories, locations, units).

**Guiding principle:** The household manages food. The application manages the accounting.

**Important:** Recipes must not exist yet as consumers of inventory. This phase makes inventory visibly useful on its own.

---

# Overview

Build the inventory accounting core: purchase lots, inventory transactions, FIFO issue, aggregate stock/value, manual adjustments, waste/removal, and expiration visibility.

**Deliverable:** Usable food inventory system before recipes are introduced.

---

# Core Features

## 1. Purchase Lots

Preserve individual acquisitions; do not merge history into one balance.

Example: Chicken Breast Aug 2 — 5 lb $14.95; Aug 7 — 8 lb $15.92 → UI shows **13 lb** with lot drill-down.

### Lot Fields
- id, household_id, food_item_id
- grocery_trip_id (nullable — trips land in Phase 4)
- original_quantity, remaining_quantity, canonical_unit
- total_purchase_cost, calculated unit_cost
- purchase_date, optional expiration_date
- storage location, optional store, optional notes, created_at

### Valuation
FIFO required. Oldest eligible inventory consumed first. Lot history never destroyed when quantity hits zero.

## 2. Aggregate Inventory

For every food item:

| Metric | Definition |
|--------|------------|
| **Actual** | `sum(remaining quantity across active lots)` |
| **Allocated** | `sum(active planned ingredient allocations)` — **0 until Phase 6**; still compute via shared function |
| **Available** | `max(Actual - Allocated, 0)` |
| **Shortfall** | `max(Allocated - Actual, 0)` — 0 until Phase 6 |
| **On Shopping List** | Not inventory; Phase 7 |

**Invariant:** Available never negative. Shortfall is explicit. Shopping-list presence ≠ inventory.

## 3. Inventory Transactions

Append-only history for every inventory-changing operation.

### Types (MVP)
- Purchase / receipt into stock
- Manual adjustment (increase/decrease)
- Waste / discard
- (Later phases: cook issue, cook correction)

### Requirements
- Every inventory mutation creates transaction history
- Link to lot, food item, quantity_delta, cost_delta, source_type/source_id, reason, created_by, created_at
- Physical inventory must never silently go negative

## 4. Manual Inventory Adjustment

Correct physical stock without a grocery trip.

Workflow: select food item → quantity delta → reason/note → FIFO consume on decreases → create lot(s) or adjust remaining → write transactions atomically.

## 5. Waste Tracking

Remove food not consumed as intended.

User selects food item, quantity, reason, optional note. FIFO determines cost removed.

**Starter reasons:** Spoiled, Discarded. Distinguish giveaway/corrections from food waste.

Dashboard waste metrics come in Phase 9; this phase records waste correctly.

## 6. Expiration Tracking

Expiration belongs to lots.

MVP: show lots approaching expiration (“Use Soon” threshold). No recommendation engine.

---

# User Experience

## Flow: Browse Inventory

Default: aggregate food-item rows (Actual, Allocated, Available, Shortfall, Value, Location(s)).

Drill-down: lots, expirations, location breakdown, costs, transaction history, adjustment/waste controls.

Users must not need lot-level interaction for normal browsing.

## Flow: Manual Adjust / Waste

Fast paths: Adjust inventory; Remove/Waste. Confirm automatic FIFO effects clearly.

## UX Notes

- Aggregate first
- Clear state language: Actual / Allocated / Available / Shortfall
- Explain automatic quantity/value changes
- Responsive UI

---

# Technical Architecture

## Models

### InventoryLot
(as listed in Core Features)

### InventoryTransaction
id, household_id, food_item_id, inventory_lot_id, transaction_type, quantity_delta, cost_delta, source_type, source_id, reason, created_by, created_at

### GroceryTrip
May be stubbed/minimal for manual purchases, or lots created with null `grocery_trip_id` until Phase 4.

## Services (domain layer — mandatory)

- FIFO service
- Inventory aggregate/query service (single shared implementation)
- Adjust inventory
- Record waste

Controllers must not mutate lot balances directly.

## FIFO Algorithm

1. Fetch lots with `remaining_quantity > 0`
2. Order by purchase_date ASC, tie-break created_at/id
3. Consume oldest until satisfied
4. One transaction per lot touched
5. Cost from each lot’s unit_cost
6. Update remaining quantities
7. Return total cost + lot breakdown
8. Entire op in a DB transaction; row-level locking against concurrent double-consume

## Derived Queries

```text
actual(F)     = SUM(lot.remaining_quantity)
allocated(F)  = SUM(planned ingredients)  # 0 until Phase 6
available(F)  = MAX(actual - allocated, 0)
shortfall(F)  = MAX(allocated - actual, 0)
value(F)      = SUM(remaining × unit_cost)
```

## Money / Quantity

PostgreSQL `NUMERIC` + Python `Decimal`. Never float for money. Do not premature-round internal costs.

Suggested: `NUMERIC(14,4)` qty/unit cost; display money `NUMERIC(14,2)` where appropriate.

## API

- `GET /inventory`
- `GET /inventory/{food_item_id}`
- `POST /inventory/adjustments`
- `GET /inventory/{food_item_id}/transactions`
- Waste endpoint may be a typed adjustment or dedicated `POST /inventory/waste`

## Transaction Boundaries

Inventory adjustment and waste: FIFO + history must remain consistent atomically.

## Testing (critical)

- FIFO one lot / multi lot / partial consumption
- Inventory value after issue
- Available clamped at 0; Shortfall math
- Waste FIFO costing
- Concurrent issue safety
- Unit conversion compatibility on adjust entry
- Never negative Actual

---

# Development Roadmap

## In Scope

- InventoryLot, InventoryTransaction (+ optional minimal GroceryTrip stub)
- FIFO service
- Aggregate + value calculations
- Manual adjustment + waste/removal reasons
- Inventory list UI, drill-down, lot/transaction history
- Expiration date handling + use-soon visibility

## Out of Scope

Full grocery-trip workflow (Phase 4), recipes, meal plan, shopping list, cook, dashboard cards.

## Acceptance Criteria

1. Purchase lots can be created (manual/null trip ok) and appear in aggregate inventory with correct value.
2. Drill-down shows lots, costs, expirations, transactions.
3. Manual decrease/waste uses FIFO and writes transactions.
4. Actual never goes negative.
5. Expiring lots are visible.
6. Backend tests cover FIFO and aggregate invariants.

---

# Logical Dependency Chain

1. Lot + transaction models
2. FIFO + aggregates (tested)
3. Adjust/waste services
4. Inventory UI
5. Ready for Phase 4 grocery trip entry and Phase 5 recipes

Build inventory before recipes. Make inventory visibly useful early.

---

# Risks and Mitigations

## Double-counted balances

**Risk:** Persisting Actual/Allocated/Available as mutable fields.

**Mitigation:** Persist lots + planned ingredients later; derive aggregates.

## FIFO financial errors

**Risk:** Duplicated/incorrect FIFO.

**Mitigation:** One service, Decimal, atomic txs, comprehensive tests, never in React.

## Concurrent household actions

**Risk:** Two cooks/adjusts consume same stock.

**Mitigation:** Transactional issue + row locks; clean rejection if insufficient.

---

# Appendix

## Core Invariants (this phase)

1. Physical inventory never silently negative
2. Every inventory change → transaction history
3. FIFO only when physical inventory leaves stock
4. Expiration belongs to lots
5. Available never negative
6. Monetary calc uses decimal arithmetic

## Suggested Task Master Tag

`phase-3-inventory`
