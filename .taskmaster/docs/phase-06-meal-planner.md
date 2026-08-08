# Phase 6 — Recipe Instances and Weekly Meal Planner

## Product Context

**Product:** Home Food Inventory. Planning creates an editable **recipe instance**. Instances **allocate** inventory; they do **not** consume Actual until cooked (Phase 8).

**Depends on:** Phase 5 (templates) + Phase 3 (aggregate inventory formulas).

**Key principle:** A recipe template never directly affects inventory. Planned instances allocate; cooked instances consume.

---

# Overview

Weekly meal planner that clones templates into independent recipe instances, supports editing/cancellation, and drives Actual / Allocated / Available / Shortfall.

**Deliverable:** Planning future meals immediately affects inventory availability without consuming physical stock.

---

# Core Features

## Recipe Instances (MealPlanInstance)

Created when a recipe is placed on the meal plan. Editable independently of the template.

### Instance Fields
- id, household_id, recipe_id
- planned_date, meal_type
- name_snapshot
- status: `PLANNED` | `COOKED` | `CANCELLED`
- cooked_at, created_by, created_at, updated_at

### Ingredient Snapshot (MealPlanIngredient)
- id, meal_plan_instance_id, food_item_id
- quantity, unit, quantity_canonical, notes, sort_order
- Authoritative allocation source while status = `PLANNED`

Cloning copies template ingredients into the snapshot; later template edits do not mutate existing instances.

## Weekly Meal Planner

### Meal Types
Breakfast, Lunch, Dinner, Snack (or PRD-equivalent set).

### Workflow
1. Open weekly planner
2. Choose meal slot/date
3. Select recipe template
4. System creates editable instance + allocations immediately
5. Shortfalls update automatically
6. User may modify planned ingredients

### Removing / Cancelling
Cancelling or removing a planned meal releases its allocations and recalculates Available/Shortfall.

## Inventory Allocation

### Rules
- Allocation does **not** reserve individual lots
- Allocated = sum of canonical ingredient qty across all `PLANNED` instances
- Available = max(Actual − Allocated, 0)
- Shortfall = max(Allocated − Actual, 0)
- Physical Actual unchanged on plan/edit/cancel

### Example
Actual 5 lb chicken; plan 3 lb → Allocated 3, Available 2, Shortfall 0. Plan another 4 lb → Allocated 7, Available 0, Shortfall 2.

---

# User Experience

## Flow: Plan a Meal

As above. No Actual consumption. Confirm allocation impact when useful.

## Inventory Display

Inventory and planner UIs must show Actual / Allocated / Available / Shortfall consistently after planning changes.

## UX Notes

- Explain that planning reserves conceptually but doesn’t remove stock
- Fast edit of planned meal ingredients
- Responsive week view

---

# Technical Architecture

## Models

### MealPlanInstance
(as above)

### MealPlanIngredient
(as above)

## Services

- create instance from template (clone snapshot)
- update planned ingredients (recompute quantity_canonical)
- cancel/delete planned instance
- shared aggregate inventory queries must include Allocated/Shortfall for real

Shopping reconciliation hooks (Phase 7) should be callable/no-op stubs if needed.

## API

- `GET /meal-plan?week=YYYY-MM-DD`
- `POST /meal-plan/instances`
- `GET/PATCH/DELETE /meal-plan/instances/{id}`

Cook/correct endpoints belong in Phase 8.

## Testing

- Clone independence from template
- Allocation math multi-instance
- Available clamp / Shortfall
- Edit ingredients updates Allocated
- Cancel releases allocation
- No inventory transactions on plan/edit/cancel
- Unit → quantity_canonical conversion

---

# Development Roadmap

## In Scope

- MealPlanInstance + MealPlanIngredient models
- Weekly planner UI
- Create instance from template; edit independently; meal types; cancellation
- Aggregate allocation calculations + display of Actual/Allocated/Available/Shortfall

## Out of Scope

Shopping list generation (Phase 7), Mark Cooked (Phase 8), dashboard.

## Acceptance Criteria

1. Placing a recipe on the week plan creates an editable instance.
2. Allocations update Actual/Allocated/Available/Shortfall without changing lot remaining quantities.
3. Insufficient stock creates Shortfall (not negative Available).
4. Editing or cancelling planned meals updates allocations correctly.
5. Templates remain unchanged by instance edits.

---

# Logical Dependency Chain

1. Instance + snapshot models
2. Create/clone service
3. Allocation wired into inventory aggregates
4. Weekly planner UI + edit/cancel
5. Ready for Phase 7 shopping-from-shortfall

Introduce instances before treating allocation as a shopping demand system.

---

# Risks and Mitigations

## Allocation double-counting

**Mitigation:** Derive Allocated from planned ingredients only; never persist Available/Shortfall as source of truth.

## Template coupling

**Mitigation:** Snapshot on plan; instance is independent.

## Planned cost is estimate only

**Mitigation:** Distinguish estimated planned cost vs actual cooked cost (Phase 8).

---

# Appendix

## Invariants

1. Recipe template never directly affects inventory
2. Planned instances allocate but do not consume
3. Allocation does not reserve individual lots
4. Available never negative; shortage is Shortfall

## Suggested Task Master Tag

`phase-6-planner`
