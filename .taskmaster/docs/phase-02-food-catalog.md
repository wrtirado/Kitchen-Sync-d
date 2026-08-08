# Phase 2 — Food Catalog and Household Configuration

## Product Context

**Product:** Home Food Inventory. Inventory is the source of truth for food physically in the house. Recipes later reference **canonical food items**, not brands/packages.

**Depends on:** Phase 1 (auth, Docker, shell, Household/User).

**Guiding principle:** The household manages food. The application manages the accounting.

**Global non-goals:** density conversions between `each`/weight/volume, leftover tracking, OCR, multi-household, complex permissions.

---

# Overview

Define the household vocabulary: food items, categories, hierarchical storage locations, and compatible unit conversions. After this phase the household can configure structure needed for inventory (Phase 3).

**Deliverable:** Household can configure food vocabulary and physical storage structure.

---

# Core Features

## 1. Food Item Catalog

Canonical food items (e.g. Chicken Breast, Ground Beef, White Rice).

Recipes (later) and lots reference the canonical item; brands live on purchase lots.

### Fields
- id, household_id, name, category_id, canonical_unit
- optional notes, active/inactive, created/updated timestamps
- Unique name scoped to household where appropriate

### Canonical Unit
Every food item has one canonical inventory unit (`lb`, `fl_oz`, `each`, etc.). It drives how inventory, recipes, allocations, shopping, and FIFO are normalized later.

## 2. Units and Unit Conversion

Convert only inside compatible measurement families.

**Weight:** oz, lb (+ optional g, kg)

**Volume:** tsp, tbsp, cup, fl oz, pint, quart, gallon (+ optional ml, l)

**Count:** each → each only

Reject incompatible conversions (onion→cup, cup cheese→oz, each avocado→oz). Flag incompatible recipe/food-item unit combos when recipes arrive.

## 3. Categories

Organize items for browsing, reporting, shopping grouping. No important business logic in categories.

**Starter seed:** Produce, Meat & Seafood, Dairy, Frozen, Pantry, Baking, Bread & Bakery, Snacks, Beverages, Condiments, Other

Users can add, rename, reorder (optional), deactivate, assign each food item to one category.

## 4. Hierarchical Storage Locations

Physical storage tree (even if most households use one level).

Example: House → Pantry / Refrigerator / Kitchen Freezer / Garage → Chest Freezer, Shelves

### Fields
- id, household_id, name, optional parent_location_id, active, sort_order

Seed a small editable starter structure. Users create/rename/move/deactivate/nest. Purchase lots (Phase 3) reference locations.

---

# User Experience

## Flow: Initial Household Setup

1. Sign in
2. Starter categories and locations already exist
3. Edit locations to match the house
4. Create food items as needed (inventory entry comes in Phase 3/4)

No large configuration gate before usability.

## Screens

- Food item list + detail/create/edit
- Category management
- Location management (tree-friendly)
- Unit validation feedback on food-item create/edit

## UX Notes

- Aggregate-first language for later inventory; this phase is catalog only
- Responsive UI
- Consistent terminology prep: Actual / Allocated / Available / Shortfall (display may wait until Phase 3/6)

---

# Technical Architecture

## Models

### FoodCategory
id, household_id, name, sort_order, active

### StorageLocation
id, household_id, parent_location_id, name, sort_order, active

### FoodItem
id, household_id, name, category_id, canonical_unit, notes, active, created_at, updated_at

## Services

- Unit conversion service (family-compatible only)
- Seed service for starter categories/locations (per household on create or migration seed)

## API

### Food Items
- `GET/POST /food-items`
- `GET/PATCH /food-items/{id}`

### Categories
- `GET/POST /categories`
- `PATCH /categories/{id}`

### Locations
- `GET/POST /locations`
- `PATCH /locations/{id}`

## Testing

- Unit conversion within family
- Reject cross-family and `each`↔weight/volume
- Category/location CRUD + hierarchy move
- Food item CRUD + household scoping
- Seed data present for new household

---

# Development Roadmap

## In Scope

- FoodItem, Category, StorageLocation models + CRUD
- Starter category & location seeds
- Unit definitions + compatible conversion service
- Food-item list/detail screens
- Category/location management UI

## Out of Scope

Purchase lots, FIFO, grocery trips, recipes, allocations, shopping.

## Acceptance Criteria

1. Users configure categories and nested storage locations.
2. Users create food items with canonical units and categories.
3. Incompatible unit conversions are rejected.
4. Seeds load for a fresh household without manual SQL.

---

# Logical Dependency Chain

1. Categories + locations (referenced by food items / future lots)
2. Unit conversion service
3. FoodItem CRUD + UI
4. Ready for Phase 3 inventory engine

Do not start meal planning or dashboard before vocabulary is stable.

---

# Risks and Mitigations

## Unit conversion complexity

**Risk:** Attempting density/yield conversions.

**Mitigation:** Compatible families only; `each` isolated; clear rejection messages.

## Premature inventory UI

**Risk:** Building full inventory screens here.

**Mitigation:** Catalog/config only; inventory browsing is Phase 3.

---

# Appendix

## Key Principle

Recipes reference canonical food items, not individual brands or packages.

## Suggested Task Master Tag

`phase-2-catalog`
