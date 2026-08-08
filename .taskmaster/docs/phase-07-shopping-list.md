# Phase 7 — Automatic Shopping List

## Product Context

**Product:** Home Food Inventory. One active household shopping list. Meal-driven lines are a **consequence of Shortfall**, not an independent demand system. Shopping-list presence ≠ inventory. Checkoff ≠ purchase.

**Depends on:** Phase 6 (Shortfall from planned instances) + Phase 4 (grocery trip workflow to receive prefill).

---

# Overview

Derive and maintain the active shopping list from meal-plan shortages (plus manual items), consolidate duplicates, and pre-populate Record Grocery Trip. Purchases feed inventory and recalculate Shortfall.

**Deliverable:** Meal planning automatically produces an actionable grocery list; purchases feed back into inventory.

---

# Core Features

## Active Shopping List

### Sources
- Derived meal-plan shortage lines (from Shortfall)
- Manual shopping items

### Meal-Plan Requirement
For each food item with Shortfall > 0, list required quantity in canonical (or display) unit.

### Example
Shortfall Chicken Breast 2 lb → shopping line “Chicken Breast — 2 lb required”.

### Shopping Line Data
- id, household_id
- food_item_id (prefer canonical; nullable only if future free-text — MVP prefer required)
- source_type (meal-plan derived vs manual)
- required_quantity, unit
- manual_quantity (optional overlay)
- checked, notes
- created_at, updated_at

### Important Principles
- Meal-driven quantity is **derived** and recalculated
- Checking a line does **not** clear Shortfall permanently
- Do not treat On Shopping List as stock

## Partial Shopping Requirements

Buying less than required leaves remaining Shortfall visible.

Example: need 2 lb, buy 1 lb → lot created for 1 lb; Shortfall becomes 1 lb; shopping line updates.

Buying more than required creates full purchased lot qty; Shortfall goes to 0 when Actual covers Allocated.

## Grocery Trip Integration

Prefill Record Grocery Trip from active shopping list lines. User enters actual qty/prices/locations. Submission uses Phase 4 atomic trip service, then reconciliation updates Shortfall/list.

---

# User Experience

## Flow

1. Plan meals → Shortfalls appear on shopping list automatically
2. Optionally add manual items
3. Shop; check off as needed (UX only)
4. Record Grocery Trip prefilled from list
5. Submit purchases → inventory up, shortfalls down, list reconciles

## UX Notes

- Quantity is authoritative; cash estimates only if reliable and labeled estimated
- Consolidate duplicate food items into one line
- Low friction path: shopping list → grocery trip

---

# Technical Architecture

## Models

### ShoppingListItem
(as above)

Prefer one logical active list per household (no multi-list MVP).

## Services

- Reconcile meal-driven shopping requirements from Shortfall
- Manual add/update/delete/check
- Prefill grocery trip DTO from list
- Call reconciliation after domain ops

### When to Recalculate
Synchronous after: inventory purchase, adjustment, planned instance create/edit/cancel, meal cooking, cooked-meal correction (cook arrives Phase 8 — hook now).

MVP: synchronous reconciliation preferred over event bus.

## API

- `GET /shopping-list`
- `POST /shopping-list/manual-items`
- `PATCH /shopping-list/items/{id}`
- `DELETE /shopping-list/items/{id}`
- Grocery trip POST accepts optional prefill / still works standalone

## Testing

- Shortfall → shopping line
- Duplicate consolidation
- Partial purchase leaves remaining shortfall
- Full purchase clears meal-driven requirement
- Checkoff does not permanently clear meal-plan shortage
- Manual items independent of Shortfall
- Reconciliation after plan/inventory changes

---

# Development Roadmap

## In Scope

- One active household shopping list
- Derived meal-plan shortage lines + source tracking
- Duplicate consolidation
- Manual items, qty display, checked state
- Automatic reconciliation
- Integrate prefill into Grocery Trip

## Out of Scope

Staples/min-stock rules, budgets, OCR, multi-list.

## Acceptance Criteria

1. Shortfall automatically appears on the active shopping list.
2. Planning/inventory changes reconcile list quantities.
3. Grocery trip can be pre-populated from the list.
4. Partial purchases leave unresolved Shortfall visible.
5. Checking a line alone does not create inventory or erase requirements.

---

# Logical Dependency Chain

1. ShoppingListItem model + reconcile-from-Shortfall
2. List UI + manual items
3. Wire reconciliation into Phase 3/4/6 mutation paths
4. Prefill grocery trip
5. Closed planning↔purchasing loop (cook still Phase 8)

Derive allocation/Shortfall before shopping. Connect shopping back to grocery trips.

---

# Risks and Mitigations

## List state inconsistency

**Mitigation:** Meal-driven qty derived; recalculate on plan/Actual changes; don’t clear shortage on check alone.

## Independent mutable On Shopping List stock

**Mitigation:** On Shopping List is display of list lines, not inventory.

---

# Appendix

## Invariants

1. Shopping-list presence ≠ inventory
2. Grocery-list checkoff ≠ inventory
3. Shortage represented as Shortfall; list reflects it
4. Partial purchases leave unresolved Shortfall visible

## Suggested Task Master Tag

`phase-7-shopping`
