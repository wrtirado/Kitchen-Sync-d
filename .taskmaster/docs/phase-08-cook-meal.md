# Phase 8 — Cook Meal and Historical Cost

## Product Context

**Product:** Home Food Inventory. Only **Mark Cooked** physically decreases inventory via FIFO. Cooked meals are historical; edits require an auditable **Correct Meal** workflow.

**Depends on:** Phase 3 (FIFO thoroughly tested), Phase 6 (instances/allocations), Phase 7 (shopping reconciliation after cook).

**Highest-risk phase:** releases allocation, mutates multi-lot inventory, locks historical cost, updates shopping.

---

# Overview

Pre-cook editing, atomic Mark Cooked with FIFO issue, cooked-meal history, and Correct Meal. Completes the Purchase → Inventory → Recipe → Planning → Consumption → Shopping loop.

**Deliverable:** End-to-end lifecycle works including actual cooked-meal cost.

---

# Core Features

## Cook Meal

### Before Cooking
User opens planned instance, adjusts snapshot ingredients to what will actually be used (qty add/remove). No Actual change yet.

### On Mark Cooked
Atomic transaction:
1. Validate sufficient **Actual** for each final ingredient (block if short; never silent negative)
2. FIFO issue each ingredient quantity
3. Write inventory transactions linked to meal
4. Capture actual meal cost (sum of lot costs issued)
5. Set status `COOKED`, set `cooked_at`
6. Release allocation (instance no longer `PLANNED`)
7. Recalculate shopping requirements

### Insufficient Actual at Cook Time
Planning may have Shortfall, but cooking must not consume below zero. UI blocks and lists deficient ingredients. User may reduce qty, add purchase, or adjust inventory first.

### Historical Integrity
Cooked meals are locked from casual edit. Original cook event remains auditable.

## Cooked Meal History

View past cooked meals with actual ingredient quantities and actual FIFO cost. Ingredient-level cost via inventory transactions; optional `CookedMealCost` summary entity for totals.

## Correct Meal

Dedicated workflow:
1. Open cooked meal → Correct Meal
2. Show historical ingredients / issued quantities
3. User changes incorrect values
4. Backend reverses/recalculates affected inventory txs safely (atomic)
5. Record correction audit trail
6. Recalculate allocations/shopping if needed (usually cooked stays cooked)

---

# User Experience

## Flow: Cook a Meal

1. Open planned meal
2. Adjust ingredients
3. Mark Cooked → confirm
4. Show automatic changes (qty deltas + actual meal cost)
5. Meal becomes historical; shopping updates

User must not manually issue each ingredient.

## Flow: Correct a Cooked Meal

Auditable correction UI; never silent in-place rewrite without history.

## UX Notes

- Clear confirmation of automatic inventory changes
- Distinguish **estimated planned cost** vs **actual cooked cost**
- Block cook with actionable deficiency list

---

# Technical Architecture

## Models

### CookedMealCost (optional summary)
meal_plan_instance_id, total_actual_cost, finalized_at

Reuse InventoryTransaction with source_type for cook/correct.

## Services

- `cook_meal`
- `correct_cooked_meal`
- Must use central FIFO service; DB transaction + lot locking

## API

- `POST /meal-plan/instances/{id}/cook`
- `POST /meal-plan/instances/{id}/correct`
- History via meal-plan list filters or dedicated cooked-meals endpoints

## Transaction Boundaries

**Cook Meal:** all ingredient issues + status change or full rollback.

**Correct Meal:** all correction txs + totals or none.

## Testing (critical)

- Cook consumes FIFO; allocation released
- Cook rollback when one ingredient insufficient
- Multi-lot issue + cost accuracy
- Concurrent cook safety
- Correction preserves audit history
- Shopping/allocation recalc after cook
- No negative Actual

---

# Development Roadmap

## In Scope

- Pre-cook instance editor
- Mark Cooked + atomic FIFO issue
- Actual cost capture + cooked history view
- Correct Meal workflow
- Shopping and allocation recalculation after cooking

## Out of Scope

Dashboard aggregations (Phase 9), leftovers/servings.

## Acceptance Criteria

1. Recipe instance editable before cooking.
2. Mark Cooked issues final quantities from FIFO inventory.
3. Actual cooked-meal cost preserved historically.
4. Allocations and shopping update after cooking.
5. Insufficient stock blocks cook with clear errors.
6. Incorrect cooked data correctable via auditable workflow.
7. Backend tests cover cook, rollback, correction, concurrency.

---

# Logical Dependency Chain

1. Confirm FIFO test suite solid
2. Cook service + API + UI confirmation
3. History views
4. Correct Meal
5. Wire Phase 7 reconciliation on cook/correct
6. Ready for Phase 9 dashboard projections

Add cooking only after FIFO is thoroughly tested.

---

# Risks and Mitigations

## Rewrite history

**Mitigation:** Lock cooked meals; dedicated correction with audit txs.

## FIFO financial contamination

**Mitigation:** Single FIFO service; Decimal; atomicity; no frontend FIFO.

## Concurrent cooks

**Mitigation:** Locking; reject if stock gone.

## Leftovers illusion

**Mitigation:** Inventory = ingredient inventory, not prepared food. Document tradeoff; don’t model leftovers.

---

# Appendix

## Invariants

1. Cooked instances consume inventory
2. FIFO applied when physical inventory leaves stock
3. Cooked meal cost based on actual lots consumed
4. Cooked meals are historical; require explicit correction
5. Leftovers outside MVP scope

## Suggested Task Master Tag

`phase-8-cook`
