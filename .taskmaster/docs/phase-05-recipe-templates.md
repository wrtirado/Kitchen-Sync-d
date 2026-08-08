# Phase 5 — Recipe Templates

## Product Context

**Product:** Home Food Inventory. **Recipe templates never allocate or consume inventory.** They are reusable definitions referencing canonical food items.

**Depends on:** Phase 3 (authoritative inventory + unit conversion). Phase 4 helpful for stocked inventory but not strictly required for template CRUD.

**Guiding principle:** Templates are starting points only. Planning clones them into instances (Phase 6).

---

# Overview

CRUD for reusable recipes tied to canonical food items, with estimated cost and missing-ingredient preview based on current inventory.

**Deliverable:** Users maintain reusable recipes tied directly to canonical food items.

---

# Core Features

## Recipe Templates

### Fields
- id, household_id, name, description, instructions
- active, created_at, updated_at

### Ingredients
- id, recipe_id, food_item_id, quantity, unit, notes, sort_order
- Must reference FoodItem (no free-text ingredients that participate in inventory calc in MVP)
- Unit must be convertible to the food item’s canonical unit

## Recipe Cost Preview

Estimate cost from current FIFO inventory composition / recent unit costs.

Show missing ingredients vs Actual (and later Available — Phase 6). Clearly label estimates as **estimated**, not actual cooked cost.

### Behavior
- Sum estimated costs for ingredients that can be priced from stock
- Identify ingredients with insufficient Actual
- Do not invent precise cash for unknown prices (avoid false precision)

---

# User Experience

## Flow: Create a Recipe

1. Create recipe → name / description / instructions
2. Add ingredients → search canonical food item → qty + compatible unit
3. Save
4. Detail page shows estimated cost + missing inventory preview

## Screens

- Recipe list
- Recipe detail/edit
- Ingredient editor with food-item search and unit validation errors

## UX Notes

- Reject incompatible units clearly
- Do not imply templates reserve inventory

---

# Technical Architecture

## Models

### Recipe
(as above)

### RecipeIngredient
(as above)

## Services

- Recipe CRUD
- Cost/missing preview query using inventory aggregates + lot costs (read-only; no mutations)

## API

- `GET/POST /recipes`
- `GET/PATCH /recipes/{id}`
- `DELETE /recipes/{id}` or deactivate
- Ingredient nested routes or included in recipe payload

## Testing

- Ingredient unit compatibility with food canonical unit
- Cost preview with stocked vs missing items
- Template create/update never creates inventory transactions
- Household scoping

---

# Development Roadmap

## In Scope

- Recipe + RecipeIngredient CRUD
- Food-item ingredient search
- Quantity/unit validation
- Recipe list/detail/edit UI
- Current inventory cost preview + missing-ingredient preview

## Out of Scope

Meal plan instances, allocation, cooking, shopping from recipes.

## Acceptance Criteria

1. User creates a recipe from canonical food items.
2. Incompatible units are rejected.
3. Detail view shows estimated cost and missing ingredients.
4. Saving a recipe does not change Actual inventory.

---

# Logical Dependency Chain

1. Recipe models + validation via unit service
2. CRUD API + UI
3. Read-only cost/missing preview
4. Ready for Phase 6 instance cloning

Add templates only after inventory is authoritative.

---

# Risks and Mitigations

## Free-text ingredients

**Risk:** Ingredients that can’t join inventory math.

**Mitigation:** MVP requires FoodItem references.

## Estimated vs actual cost confusion

**Mitigation:** Label previews as estimated; actual cost only at cook (Phase 8).

---

# Appendix

## Definitions

**Recipe Template:** Reusable meal definition. Does not allocate or consume inventory.

## Suggested Task Master Tag

`phase-5-recipes`
