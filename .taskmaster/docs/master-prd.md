# Overview

> **Task Master:** Do not `parse-prd` this file whole — it is too large. Use the phase PRDs in this directory (`phase-01-foundation.md` … `phase-09-dashboard.md`). See `phases-index.md`.

## Product Name

**Working title:** Home Food Inventory

## Product Summary

Home Food Inventory is a private household web application for managing food inventory, purchase costs, recipes, meal planning, grocery shopping, and food waste as one connected system.

The application is intended for two heads of household who jointly manage food for a family.

The product should answer four basic household questions:

1. What food do we actually have?
2. What food is already committed to planned meals?
3. What do we need to buy?
4. What is our food actually costing us?

The core system lifecycle is:

**Purchase → Inventory → Recipe Template → Planned Recipe Instance → Allocation → Cooking → FIFO Consumption → Shopping Recalculation**

Inventory is the source of truth for food physically in the house.

Recipes define reusable starting points but never directly consume inventory. When a recipe is placed on the meal plan, the system creates an editable recipe instance. That instance allocates inventory. The household can modify its ingredients and quantities to reflect what will actually be cooked.

Only when the recipe instance is marked **Cooked** does inventory physically decrease.

Purchase lots must be retained so the application can calculate the actual FIFO cost of food consumed rather than relying on estimated or generic grocery prices.

The system should favor accuracy while hiding accounting complexity from the user.

The guiding product principle is:

> **The household manages food. The application manages the accounting.**

## Problem

Household food information is typically fragmented across grocery receipts, pantry shelves, recipe apps, handwritten shopping lists, meal calendars, and memory.

As a result, households often cannot easily determine:

- what food they currently own;
- where it is stored;
- how much it cost;
- whether planned meals can be made from current inventory;
- which ingredients have already been committed to another meal;
- what must be purchased;
- the true cost of a meal;
- the value of wasted food;
- or how much food inventory is currently sitting in the house.

Existing recipe and grocery-list applications generally treat these areas as separate features.

This product should instead treat food as a single connected inventory and planning system.

## Target Users

### Primary Users

Two trusted heads of household managing food for themselves and their children.

Both users:

- have access to the same household data;
- have equivalent permissions;
- can edit inventory, recipes, meal plans, shopping lists, and grocery trips;
- can mark meals as cooked;
- can perform inventory corrections;
- can view household financial metrics.

The MVP does not require complex roles or permissions.

## Product Goals

The MVP should:

- maintain an accurate representation of ingredient inventory;
- preserve purchase-lot and cost history;
- calculate actual food cost using FIFO;
- connect recipes to inventory;
- reserve inventory for planned meals without physically removing it;
- identify shortages automatically;
- maintain one active household shopping list;
- make post-shopping inventory entry efficient;
- automatically consume inventory when meals are cooked;
- maintain historical cooked-meal cost;
- record waste and other inventory adjustments;
- expose useful household food economics through a simple dashboard;
- minimize manual bookkeeping.

## Product Non-Goals for MVP

The MVP will **not** include:

- leftover inventory tracking;
- serving-count tracking;
- cost-per-serving metrics;
- nutrition tracking;
- recipe substitutions;
- automatic ingredient-density conversions;
- arbitrary conversions between `each`, weight, and volume;
- receipt OCR;
- barcode scanning;
- recipe recommendations;
- "What Can We Make?" intelligence;
- automatic meal-plan generation;
- household grocery budgets;
- minimum-stock/staple replenishment rules;
- advanced waste analytics;
- recipe variants;
- cloud deployment assumptions;
- public sharing;
- multi-household support;
- complex permissions.

These should remain possible future extensions without being allowed to complicate the initial implementation.

# Core Features

## 1. Household Authentication

### What it does

Provides individual accounts for the two heads of household.

### Why it matters

The application may eventually move beyond a local computer. Authentication should therefore exist from the beginning rather than being retrofitted later.

### MVP Behavior

- Two or more individual user accounts may exist.
- All users belong to one household.
- All household members have the same permissions in MVP.
- Authentication uses email/username plus password.
- Passwords must be securely hashed.
- Application data is scoped to the household.
- API routes containing household information require authentication.

No invitation flow, role hierarchy, password recovery email integration, or external identity provider is required in MVP.

---

## 2. Food Item Catalog

### What it does

Defines the household's canonical food items.

Examples:

- Chicken Breast
- Ground Beef
- Black Beans
- White Rice
- Yellow Onion
- Whole Milk
- Cheddar Cheese

### Key Principle

Recipes reference canonical food items rather than individual brands or packages.

For example:

**Food Item:** Chicken Breast

Possible purchase lots:

- Kirkland chicken breast, 5 lb
- Grocery-store chicken breast, 2.7 lb
- Frozen chicken breast, 4 lb

The recipe still references only **Chicken Breast**.

### Food Item Fields

Each food item should include:

- `id`
- `household_id`
- `name`
- `category_id`
- `canonical_unit`
- optional notes
- active/inactive status
- created timestamp
- updated timestamp

### Canonical Units

Every food item has one canonical inventory unit.

Examples:

- Chicken Breast → `lb`
- Milk → `fl_oz`
- Black Beans → `each`
- Onion → `each`
- Rice → `lb`

The canonical unit determines how:

- inventory is stored;
- recipe requirements are normalized;
- allocations are calculated;
- shopping shortages are calculated;
- FIFO consumption is performed.

---

## 3. Units and Unit Conversion

### What it does

Allows compatible measurements to be converted automatically.

### Supported Measurement Families

At minimum:

**Weight**

- oz
- lb

**Volume**

- tsp
- tbsp
- cup
- fl oz
- pint
- quart
- gallon

**Count**

- each

Metric units may be added either in MVP or immediately afterward if implementation is straightforward:

- g
- kg
- ml
- l

### Rules

Conversions are allowed only inside compatible measurement families.

Examples:

- `16 oz → 1 lb`
- `2 cups → 16 fl oz`

Conversions such as these are not automatically supported:

- `1 onion → 1 cup onion`
- `1 cup cheese → 4 oz cheese`
- `1 each avocado → 6 oz avocado`

`each` only converts to `each`.

The system must reject or flag incompatible recipe-to-food-item unit combinations.

---

## 4. Categories

### What it does

Organizes food items for browsing, reporting, and shopping-list grouping.

### Starter Categories

Seed a modest starter list such as:

- Produce
- Meat & Seafood
- Dairy
- Frozen
- Pantry
- Baking
- Bread & Bakery
- Snacks
- Beverages
- Condiments
- Other

### Requirements

Users can:

- add categories;
- rename categories;
- reorder categories if desired;
- deactivate categories;
- assign each food item to one category.

Categories should not contain important business logic.

---

## 5. Hierarchical Storage Locations

### What it does

Represents where food is physically stored.

### Example

House

- Pantry
- Refrigerator
- Kitchen Freezer
- Garage
  - Chest Freezer
  - Food Storage Shelves

### Requirements

Locations must use a hierarchical data structure even if most households initially use only one level.

Each location should include:

- `id`
- `household_id`
- `name`
- optional `parent_location_id`
- active/inactive state
- sort order

Seed a small editable starter structure.

Users can:

- create;
- rename;
- move;
- deactivate;
- nest locations.

Purchase lots reference storage locations.

---

## 6. Purchase Lots

### What it does

Preserves individual acquisitions of food rather than merging purchase history into one aggregate balance.

### Example

Chicken Breast:

- Aug 2 — 5 lb — $14.95
- Aug 7 — 8 lb — $15.92

The inventory screen normally shows:

**Chicken Breast — 13 lb**

Lot-level detail is available through drill-down.

### Purchase Lot Fields

Each lot should include:

- `id`
- `household_id`
- `food_item_id`
- `grocery_trip_id`, nullable
- original quantity
- remaining quantity
- canonical unit
- total purchase cost
- calculated unit cost
- purchase date
- optional expiration date
- storage location
- optional store
- optional notes
- created timestamp

### Inventory Valuation

FIFO is the required inventory-costing method.

Oldest eligible inventory is consumed first.

Lot history must never be destroyed when quantity reaches zero.

---

## 7. Aggregate Inventory

### What it does

Shows a simple household-facing summary while purchase lots remain underneath.

For every food item the system calculates:

### Actual

Physical quantity currently in the household.

`Actual = sum(remaining quantity across active lots)`

### Allocated

Quantity committed to future planned recipe instances.

`Allocated = sum(active planned ingredient allocations)`

### Available

Uncommitted physical stock.

`Available = max(Actual - Allocated, 0)`

### Shortfall

Planned requirement exceeding current physical stock.

`Shortfall = max(Allocated - Actual, 0)`

### On Shopping List

Quantity currently represented on the active shopping list.

This is not inventory.

### Example

Chicken Breast:

- Actual: 10 lb
- Allocated: 12 lb
- Available: 0 lb
- Shortfall: 2 lb
- On Shopping List: 2 lb

### Important Invariant

Actual, Allocated, Available, Shortfall, and On Shopping List must **not** be stored as independent inventory balances.

Actual inventory derives from lots and inventory transactions.

Allocation derives from active planned recipe instances.

Available and Shortfall derive from Actual and Allocated.

Shopping requirements derive from unresolved shortfall plus manual shopping-list entries.

---

## 8. Inventory Transactions

### What it does

Provides an auditable history of every inventory change.

### Transaction Types

At minimum:

- PURCHASE
- COOKED_MEAL
- SPOILED
- DISCARDED
- GIVEN_AWAY
- CORRECTION_INCREASE
- CORRECTION_DECREASE
- OTHER_REMOVAL

Future transaction types may include transfers or production.

### Transaction Requirements

Transactions should record:

- household
- food item
- lot when applicable
- quantity
- canonical unit
- transaction type
- timestamp
- cost value
- source entity if applicable
- user
- optional note/reason

Inventory changes should occur through domain/service-layer operations that create transactions.

The application should avoid directly editing remaining inventory quantities without an associated transaction.

---

## 9. Manual Inventory Adjustment

### What it does

Allows household members to reconcile database inventory with physical reality.

### Workflow

From a food item:

**Adjust Inventory**

User enters:

- quantity adjustment;
- increase or decrease;
- reason;
- optional note.

For decreases, FIFO should determine the cost basis and lots affected unless the user explicitly drills into lot-level corrections.

Starter removal reasons:

- Spoiled
- Discarded
- Given away
- Unrecorded consumption / correction
- Other

Waste-related reductions contribute to food-waste metrics.

---

## 10. Expiration Tracking

### What it does

Tracks expiration independently for each purchase lot.

### Rules

- Expiration date is optional.
- Expiration belongs to a purchase lot, not the food-item master record.
- Expiration does not automatically remove food from inventory.
- Users must explicitly record disposal/spoilage.
- Inventory UI should make upcoming expiration visible.

### MVP Use Soon Behavior

Include a simple **Use Soon** section or filter.

A default threshold such as 3 days may be used.

Advanced recipe recommendations based on expiration are post-MVP.

---

## 11. Recipe Templates

### What it does

Stores reusable meal definitions.

A recipe is a **template**, not an inventory transaction.

### Recipe Template Fields

- `id`
- `household_id`
- name
- description
- instructions
- optional tags/category
- optional prep notes
- active/inactive status
- created timestamp
- updated timestamp

Serving count is not required.

### Recipe Ingredients

Each recipe ingredient includes:

- `recipe_id`
- `food_item_id`
- quantity
- unit
- optional notes
- sort order

Every ingredient must reference a canonical food item.

The ingredient's unit must be compatible with that food item's canonical unit.

---

## 12. Recipe Cost Preview

### What it does

Estimates the economic cost of making a recipe based on current inventory.

### Behavior

For each recipe ingredient:

1. Convert requested quantity into the food item's canonical unit.
2. Examine current FIFO inventory.
3. Calculate the value of the quantity available.
4. Identify any shortage.

The recipe page should distinguish:

- **Inventory value available for this recipe**
- **Unfulfilled ingredient quantity**
- **Estimated additional purchase requirement**

Exact cash purchase cost for missing ingredients cannot always be known before shopping.

Where useful, the UI may estimate missing-item value using the most recent purchase unit cost, but such values must be labeled as estimates.

Historical cooked-meal cost must always use actual FIFO inventory cost.

No cost-per-serving calculation is required.

---

## 13. Recipe Instances

### What it does

Creates an editable copy of a recipe template for a specific planned meal.

### Key Principle

**Recipe Template → Recipe Instance**

The instance is independent after creation.

Editing an instance does not change the original recipe template.

### Instance Fields

- `id`
- household
- source recipe template
- meal-plan date
- optional meal type
- status
- copied name
- copied instructions or reference to template
- created timestamp
- cooked timestamp
- created by

### Ingredient Snapshot

When the instance is created, recipe ingredients are cloned into instance ingredients.

Instance ingredients can be:

- added;
- removed;
- quantity-edited;
- unit-edited if compatible;
- reordered;
- annotated.

Example:

Template requires:

- 2 lb Chicken Breast

Actual planned preparation uses:

- 1.4 lb Chicken Breast

The recipe instance is updated to 1.4 lb.

The template remains 2 lb.

---

## 14. Weekly Meal Planner

### What it does

Provides the household with a weekly calendar of planned recipe instances.

### Meal Types

Initial options:

- Breakfast
- Lunch
- Dinner

Meal type may be nullable or customizable later.

### Workflow

1. User opens weekly meal planner.
2. User selects a date/meal slot.
3. User selects a recipe template.
4. System clones the template into a recipe instance.
5. Instance immediately allocates its ingredient quantities.
6. Inventory availability recalculates.
7. Any shortfall updates the shopping list.
8. User may edit the planned recipe instance at any time before cooking.

### Removing a Planned Meal

Removing/canceling the recipe instance:

- removes its allocations;
- does not affect Actual inventory;
- recalculates Available and Shortfall;
- recalculates the shopping list.

---

## 15. Inventory Allocation

### What it does

Reserves quantities for planned meals without physically consuming inventory.

### Rules

Allocation starts immediately when a recipe instance enters the meal plan.

Allocations occur at the aggregate food-item level.

Allocations do not reserve individual purchase lots.

FIFO lot assignment occurs only upon physical consumption.

If an instance ingredient changes, allocation immediately changes.

### Example

Actual chicken: 5 lb

Monday meal allocation: 3 lb
Thursday meal allocation: 4 lb

Results:

- Actual: 5 lb
- Allocated: 7 lb
- Available: 0 lb
- Shortfall: 2 lb

The 2 lb shortfall appears on the active shopping list.

---

## 16. Cook Meal

### What it does

Converts a planned recipe instance into a historical cooked meal and issues its ingredients from inventory.

### Before Cooking

The user can modify the instance to match what was actually used.

### On `Mark Cooked`

The backend must perform one atomic database transaction:

1. validate the recipe instance;
2. save final ingredient quantities;
3. verify compatible units;
4. release active allocations for this instance;
5. identify FIFO lots for each ingredient;
6. create inventory issue transactions;
7. reduce lot remaining quantities;
8. capture actual FIFO ingredient cost;
9. calculate total actual meal cost;
10. mark the instance `COOKED`;
11. save cooked timestamp;
12. trigger recalculation of inventory and shopping requirements.

### Historical Integrity

After cooking, the meal becomes effectively immutable.

Users should not casually edit cooked ingredient records.

Provide a dedicated **Correct Meal** workflow.

A correction should create compensating inventory/cost transactions or safely reverse and reapply the original cook transaction.

Historical transactions should remain auditable.

---

## 17. Cooked Meal History

### What it does

Provides a record of meals actually prepared and what they cost.

Each cooked meal should show:

- meal name
- date cooked
- recipe template source
- final ingredient quantities
- actual FIFO ingredient costs
- total meal cost
- user who marked it cooked
- correction history if applicable

No servings or leftovers are tracked.

Once a meal is cooked, all ingredient quantities used are considered removed from ingredient inventory.

---

## 18. Active Shopping List

### What it does

Maintains one household shopping list.

### Sources

A shopping-list entry can originate from:

- meal-plan shortfall;
- manual entry;
- future restock logic.

### Meal-Plan Requirement

For each food item:

`Required Shortfall = max(Allocated - Actual, 0)`

Shortfalls should automatically create or update the relevant shopping-list requirement.

Duplicate requirements must be consolidated by food item.

### Example

Three recipes require onions.

The shopping list should show one combined onion requirement rather than three independent lines.

### Shopping Line Data

Possible fields:

- food item
- required quantity
- canonical unit
- source
- manual quantity adjustment if applicable
- checked state
- notes

### Important Principle

The shopping list is not inventory.

Checking an item off does not create inventory.

Purchases enter inventory only through the Record Grocery Trip workflow.

---

## 19. Partial Shopping Requirements

### What it does

Keeps unresolved shortages visible after a partial purchase.

### Example

Meal plan requires:

5 lb Chicken Breast

Grocery trip records:

3 lb Chicken Breast

After the purchase is posted:

- Actual increases by 3 lb.
- Shortfall is recalculated.
- Remaining 2 lb stays on the active shopping list if still required.

The system must derive unresolved meal-plan shopping needs from the current state rather than permanently clearing them because an item was previously checked.

---

## 20. Record Grocery Trip

### What it does

Provides a dedicated workflow for turning physical purchases into inventory.

### Workflow

1. User starts **Record Grocery Trip**.
2. Existing shopping-list items are pre-populated.
3. User enters actual purchased quantities.
4. User enters actual total price for each item.
5. User selects storage location.
6. User optionally enters expiration date.
7. User may enter store and purchase date.
8. User may add unexpected items not originally on the list.
9. User may mark expected items as not purchased.
10. User reviews the trip.
11. User submits the trip.

### Food Item Creation

If an unexpected purchase references a food item that does not exist, the user must be able to create the food item **inline without leaving the grocery-trip flow**.

Inline creation should request only essential data:

- food name
- category
- canonical unit

Additional attributes can be edited later.

### On Submission

The backend performs an atomic transaction:

- create grocery-trip record;
- create purchase lots;
- create purchase inventory transactions;
- calculate lot unit costs;
- update inventory;
- recalculate allocations/availability/shortfalls;
- refresh active shopping requirements.

### Shopping Requirement vs. Purchase Quantity

The planned amount is advisory.

Example:

Required: 2.3 lb
Actual purchase: 4.1 lb
Actual price: $10.21

Inventory receives the full 4.1 lb.

---

## 21. Waste Tracking

### What it does

Records food removed from inventory because it was not consumed as intended.

### Workflow

User selects:

- food item;
- quantity;
- reason;
- optional note.

FIFO determines which inventory cost is removed.

### Waste Reasons

Starter reasons:

- Spoiled
- Discarded

Other inventory removals such as given away or corrections should remain distinguishable from food waste.

### Metrics

Dashboard should calculate total waste value for the current month.

Advanced waste analysis is future scope.

---

## 22. Dashboard

### What it does

Provides the household with a high-level view of food economics and current operational state.

### MVP Dashboard Metrics

#### Current Inventory Value

FIFO cost basis of all remaining inventory lots.

#### Purchases This Month

Total actual acquisition cost recorded through grocery trips and other purchase transactions.

#### Food Consumed Through Cooked Meals This Month

Actual FIFO cost of inventory issued to cooked recipe instances.

#### Food Waste This Month

FIFO cost of inventory removed through waste transactions.

#### Planned Meal Cost This Week

Estimated FIFO value of inventory allocated to current planned recipe instances.

Any estimate must distinguish stocked cost from unresolved shortage.

#### Additional Shopping Required for Planned Meals

Current unresolved meal-plan shortages.

Quantity is authoritative.

Cash cost may be estimated from recent purchase prices but must be labeled estimated unless backed by an actual purchase.

#### Planned Meals This Week

Count of active planned recipe instances.

#### Items Expiring Soon

Purchase lots reaching their expiration threshold.

### Dashboard Principle

The dashboard should summarize existing authoritative data.

Do not create separate dashboard accounting records.

# User Experience

## User Personas

### Household Manager A

Regularly manages meal plans, recipes, grocery shopping, and food-cost decisions.

Needs:

- fast visibility into inventory;
- reliable meal-planning shortages;
- simple grocery-trip entry;
- understandable cost data.

### Household Manager B

Shares responsibility for shopping, cooking, and inventory.

Needs:

- immediate awareness of what the other person has already planned;
- ability to adjust recipes;
- fast cooking workflow;
- trustworthy shared shopping list.

Both personas have equal permissions.

---

## Key User Flow 1: Initial Household Setup

1. User signs in.
2. Starter categories and storage locations already exist.
3. User edits locations to match the house.
4. User begins entering inventory manually or through a grocery trip.
5. New food items are created as needed.

The app should not require a large configuration process before becoming usable.

---

## Key User Flow 2: Record a Grocery Trip

1. Open **Record Grocery Trip**.
2. Shopping-list items appear automatically.
3. Enter actual quantities purchased.
4. Enter actual total prices.
5. Assign storage locations.
6. Enter optional expiration dates.
7. Add unexpected purchases.
8. Create unknown food items inline if necessary.
9. Submit.
10. Inventory updates immediately.

Primary UX objective:

**Entering a normal grocery trip should require as little repeated data entry as possible.**

---

## Key User Flow 3: Browse Inventory

Inventory page defaults to aggregate food-item rows.

Example:

**Chicken Breast**

- Actual: 10 lb
- Allocated: 4 lb
- Available: 6 lb
- Shortfall: 0 lb
- Value: $24.72
- Location(s): Garage Freezer

Selecting the item opens:

- individual lots;
- expiration dates;
- location breakdown;
- purchase costs;
- inventory transaction history;
- adjustment controls.

The user should never be forced into lot-level interaction for normal use.

---

## Key User Flow 4: Create a Recipe

1. Create recipe.
2. Enter name and optional description/instructions.
3. Add ingredients.
4. Search/select canonical food item.
5. Enter quantity and compatible unit.
6. Save.

Recipe page displays current estimated cost and missing inventory.

---

## Key User Flow 5: Plan a Meal

1. Open weekly planner.
2. Choose meal slot/date.
3. Select recipe template.
4. System creates editable recipe instance.
5. Ingredient allocations occur immediately.
6. Shopping shortfalls update automatically.
7. User can modify the planned ingredients.

No Actual inventory is consumed.

---

## Key User Flow 6: Cook a Meal

1. Open planned meal.
2. Review cloned ingredient list.
3. Adjust quantities to reflect what is actually being used.
4. Add/remove ingredients if needed.
5. Select **Mark Cooked**.
6. Confirm.
7. FIFO inventory is consumed.
8. Actual inventory and costs update.
9. Meal becomes historical.
10. Shopping requirements recalculate.

The user should not manually issue each ingredient.

---

## Key User Flow 7: Correct a Cooked Meal

1. Open cooked meal.
2. Select **Correct Meal**.
3. Application shows historical ingredients and actual issued quantities.
4. User changes incorrect value(s).
5. Backend reverses/recalculates affected inventory transactions safely.
6. Historical correction is recorded.

The original cook event must remain auditable.

---

## Key User Flow 8: Record Waste

1. Select food item.
2. Choose **Remove / Waste**.
3. Enter quantity.
4. Choose reason.
5. Save.
6. FIFO inventory quantity and value decrease.
7. Waste dashboard updates.

---

## UI/UX Considerations

### Low Friction

Common actions should require minimal navigation:

- Add purchase
- Adjust inventory
- Plan meal
- Edit planned meal
- Mark meal cooked
- Record waste
- Check shopping list

### Aggregate First

Users should see human-friendly aggregate inventory by default.

Purchase-lot and transaction detail should be secondary drill-down information.

### Mobile-Friendly Responsive UI

Even though the first deployment runs on a computer via Docker, grocery shopping and kitchen usage strongly favor mobile access.

The React UI should therefore be responsive from the beginning.

### Clear State Language

Use the following terminology consistently:

- **Actual**
- **Allocated**
- **Available**
- **Shortfall**
- **On Shopping List**

Do not use ambiguous terms such as "On Order."

### Explain Automatic Changes

Whenever an action changes inventory automatically, provide clear confirmation.

Example:

**Meal cooked**

- Chicken Breast: -1.4 lb
- Black Beans: -2 each
- Actual meal cost: $8.74

### Avoid False Precision

Do not invent precise cash estimates for missing grocery requirements when no reliable price is known.

# Technical Architecture

## Technology Stack

### Frontend

- React
- TypeScript
- Vite
- React Router
- TanStack Query for API/server state
- lightweight component library or utility CSS approach
- responsive desktop/mobile layout

### Backend

- Python
- FastAPI
- SQLAlchemy 2.x
- Pydantic
- Alembic migrations

### Database

- PostgreSQL

### Local Deployment

- Docker
- Docker Compose

Recommended containers:

- `frontend`
- `api`
- `db`

Optional development tooling may include:

- Adminer/pgAdmin only if useful for development;
- backend test container or test profile.

The application should not depend on host-specific local state outside mounted volumes and environment configuration.

---

## Backend Architectural Principle

Use a domain/service layer for inventory-affecting operations.

Controllers/API routes should not directly manipulate lot balances.

Central services should own operations such as:

- record grocery trip;
- adjust inventory;
- create planned recipe instance;
- update planned recipe instance;
- cook meal;
- correct cooked meal;
- record waste;
- recalculate shopping requirements.

This is critical because inventory, allocations, shopping requirements, and costs are tightly related.

---

## Recommended Core Data Models

### Household

- id
- name
- created_at

### User

- id
- household_id
- email/username
- password_hash
- active
- created_at

### FoodCategory

- id
- household_id
- name
- sort_order
- active

### StorageLocation

- id
- household_id
- parent_location_id
- name
- sort_order
- active

### FoodItem

- id
- household_id
- name
- category_id
- canonical_unit
- notes
- active
- created_at
- updated_at

Unique name constraints should be scoped to household where appropriate.

### GroceryTrip

- id
- household_id
- store
- purchase_date
- notes
- created_by
- created_at

### InventoryLot

- id
- household_id
- food_item_id
- grocery_trip_id
- location_id
- original_quantity
- remaining_quantity
- canonical_unit
- total_cost
- unit_cost
- purchase_date
- expiration_date
- notes
- created_at

### InventoryTransaction

- id
- household_id
- food_item_id
- inventory_lot_id
- transaction_type
- quantity_delta
- cost_delta
- source_type
- source_id
- reason
- created_by
- created_at

### Recipe

- id
- household_id
- name
- description
- instructions
- active
- created_at
- updated_at

### RecipeIngredient

- id
- recipe_id
- food_item_id
- quantity
- unit
- notes
- sort_order

### MealPlanInstance

- id
- household_id
- recipe_id
- planned_date
- meal_type
- name_snapshot
- status
- cooked_at
- created_by
- created_at
- updated_at

Suggested statuses:

- PLANNED
- COOKED
- CANCELLED

### MealPlanIngredient

- id
- meal_plan_instance_id
- food_item_id
- quantity
- unit
- quantity_canonical
- notes
- sort_order

This is the authoritative allocation source while the instance is `PLANNED`.

### CookedMealCost

Could be represented through inventory transactions alone, but a summary entity may improve querying:

- meal_plan_instance_id
- total_actual_cost
- finalized_at

Ingredient-level actual cost remains traceable through inventory transactions.

### ShoppingListItem

- id
- household_id
- food_item_id nullable for future free-text support
- source_type
- required_quantity
- unit
- manual_quantity
- checked
- notes
- created_at
- updated_at

For MVP, strongly prefer canonical food-item-backed lines.

---

## Derived Inventory Queries

The backend should expose computed inventory summaries.

For food item `F`:

`actual(F) = SUM(inventory_lot.remaining_quantity)`

`allocated(F) = SUM(planned_instance_ingredient.quantity_canonical WHERE instance.status = PLANNED)`

`available(F) = MAX(actual(F) - allocated(F), 0)`

`shortfall(F) = MAX(allocated(F) - actual(F), 0)`

These calculations should live in one shared domain/query implementation rather than being duplicated across endpoints.

---

## FIFO Algorithm

For a requested canonical quantity:

1. fetch eligible lots where `remaining_quantity > 0`;
2. order by purchase date ascending;
3. tie-break by creation timestamp/id;
4. consume oldest lot until request is satisfied;
5. create one inventory transaction per lot touched;
6. calculate cost from each lot's unit cost;
7. update remaining quantities;
8. return total cost and lot breakdown.

All FIFO issue operations must execute in a database transaction.

Row-level locking or equivalent safeguards should prevent concurrent cooking/adjustment operations from consuming the same inventory twice.

---

## Insufficient Actual Inventory at Cooking Time

Planning may intentionally produce Shortfall.

However, a meal should not silently consume inventory below zero.

Before cooking:

- calculate actual required ingredient quantities;
- verify sufficient physical inventory exists.

If inventory is insufficient, the UI should block completion and identify the deficient ingredient.

The user can then:

- reduce the instance ingredient quantity;
- record missing inventory;
- enter a purchase;
- perform an inventory correction.

Negative physical inventory should not be allowed.

---

## Shopping Requirement Recalculation

Meal-driven shopping requirements should be derived from Shortfall.

Whenever any of the following changes:

- inventory purchase;
- inventory adjustment;
- planned instance creation;
- planned ingredient edit;
- planned instance cancellation;
- meal cooking;
- cooked-meal correction;

the application's meal-driven shopping requirements must reflect the new Shortfall.

This may be implemented:

- synchronously after domain operations; or
- through a deterministic reconciliation function.

For MVP, synchronous reconciliation is preferred over event-driven infrastructure.

---

## API Design

Suggested REST endpoints:

### Authentication

- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`

### Food Items

- `GET /food-items`
- `POST /food-items`
- `GET /food-items/{id}`
- `PATCH /food-items/{id}`

### Categories

- `GET /categories`
- `POST /categories`
- `PATCH /categories/{id}`

### Locations

- `GET /locations`
- `POST /locations`
- `PATCH /locations/{id}`

### Inventory

- `GET /inventory`
- `GET /inventory/{food_item_id}`
- `POST /inventory/adjustments`
- `GET /inventory/{food_item_id}/transactions`

### Grocery Trips

- `GET /grocery-trips`
- `POST /grocery-trips`
- `GET /grocery-trips/{id}`

### Recipes

- `GET /recipes`
- `POST /recipes`
- `GET /recipes/{id}`
- `PATCH /recipes/{id}`
- `DELETE /recipes/{id}` or deactivate

### Meal Plan

- `GET /meal-plan?week=YYYY-MM-DD`
- `POST /meal-plan/instances`
- `GET /meal-plan/instances/{id}`
- `PATCH /meal-plan/instances/{id}`
- `DELETE /meal-plan/instances/{id}`
- `POST /meal-plan/instances/{id}/cook`
- `POST /meal-plan/instances/{id}/correct`

### Shopping List

- `GET /shopping-list`
- `POST /shopping-list/manual-items`
- `PATCH /shopping-list/items/{id}`
- `DELETE /shopping-list/items/{id}`

### Dashboard

- `GET /dashboard?period=...`

API schemas should separate persistence models from client-facing representations.

---

## Transaction Boundaries

The following operations must be atomic:

### Record Grocery Trip

Either all purchase lots/transactions are created or none are.

### Cook Meal

Either all ingredient issues succeed and the meal becomes cooked, or the entire operation rolls back.

### Correct Meal

Either correction transactions and meal totals all succeed, or none do.

### Inventory Adjustment

FIFO consumption and adjustment history must remain consistent.

---

## Monetary Data

Never use floating-point values for money.

Use PostgreSQL `NUMERIC` and Python `Decimal`.

Quantities should also use precision-safe decimal types.

Examples:

- `NUMERIC(14,4)` for quantity
- `NUMERIC(14,4)` or higher for unit cost
- `NUMERIC(14,2)` for displayed money totals where appropriate

Do not round internal cost calculations prematurely.

---

## Time and Date Handling

- Store timestamps in UTC.
- Store meal-plan dates as dates where time-of-day is unnecessary.
- Purchase date should be a date.
- Expiration should be a date.
- Convert timestamps to the user's local timezone in the frontend.

---

## Testing Requirements

Backend tests must prioritize inventory invariants.

At minimum test:

- FIFO across one lot;
- FIFO across several lots;
- partial lot consumption;
- inventory value after issue;
- allocation calculation;
- Available clamped at zero;
- Shortfall calculation;
- shopping-list recalculation;
- recipe-instance edits affecting allocation;
- cancellation releasing allocation;
- grocery purchase reducing shortfall;
- partial grocery purchase leaving remaining shortfall;
- cook operation consuming FIFO inventory;
- cook rollback when one ingredient is insufficient;
- waste FIFO costing;
- cooked-meal correction;
- concurrent inventory issue safety;
- unit conversion compatibility;
- `each` incompatibility with weight/volume.

The core accounting domain should be testable independently of the UI.

# Development Roadmap

## Phase 1 — Application Foundation

Build:

- repository structure;
- React + TypeScript frontend;
- FastAPI backend;
- PostgreSQL database;
- Docker Compose environment;
- Alembic migrations;
- environment configuration;
- health checks;
- authentication;
- Household and User models;
- shared API/client setup;
- basic navigation shell.

Deliverable:

A user can run the entire application locally with Docker, sign in, and reach the application shell.

---

## Phase 2 — Food Catalog and Household Configuration

Build:

- FoodItem model and CRUD;
- Category model and CRUD;
- starter category seed data;
- StorageLocation hierarchy;
- starter location seed data;
- unit definitions;
- compatible unit-conversion service;
- food-item list and detail screens;
- category/location management UI.

Deliverable:

The household can configure the vocabulary and physical structure required for inventory.

---

## Phase 3 — Purchase Lots and Inventory Engine

Build:

- GroceryTrip model;
- InventoryLot model;
- InventoryTransaction model;
- FIFO service;
- aggregate inventory calculations;
- inventory-value calculations;
- manual inventory adjustment;
- waste/removal reasons;
- inventory list UI;
- food-item inventory drill-down;
- lot history;
- transaction history;
- expiration date handling.

Deliverable:

The application functions as a usable food inventory system before recipes are introduced.

---

## Phase 4 — Record Grocery Trip

Build:

- grocery-trip entry workflow;
- pre-populated item rows architecture;
- actual quantity and cost entry;
- location selection;
- optional expiration;
- unexpected item entry;
- inline FoodItem creation;
- grocery-trip submission transaction;
- grocery-trip history.

Deliverable:

A real grocery run can be efficiently entered and converted into purchase lots.

---

## Phase 5 — Recipe Templates

Build:

- Recipe CRUD;
- RecipeIngredient CRUD;
- food-item ingredient search;
- quantity/unit validation;
- recipe editing UI;
- recipe list/detail UI;
- current inventory cost preview;
- missing-ingredient preview.

Deliverable:

Users can maintain reusable recipes tied directly to canonical food items.

---

## Phase 6 — Recipe Instances and Weekly Meal Planner

Build:

- MealPlanInstance model;
- MealPlanIngredient snapshot model;
- weekly planner;
- create instance from recipe template;
- edit instance independently;
- meal types;
- instance cancellation;
- aggregate allocation calculations;
- Actual / Allocated / Available / Shortfall display.

Deliverable:

Planning future meals immediately affects inventory availability without consuming physical stock.

---

## Phase 7 — Automatic Shopping List

Build:

- one active household shopping list;
- derived meal-plan shortage lines;
- duplicate consolidation;
- shopping-list source tracking;
- manual shopping items;
- quantity display;
- checked state;
- automatic reconciliation after inventory/planning changes.

Integrate shopping list into Grocery Trip so planned items are pre-populated during post-shopping entry.

Deliverable:

Meal planning automatically produces an actionable grocery list and purchases feed back into inventory.

---

## Phase 8 — Cook Meal and Historical Cost

Build:

- pre-cook instance editor;
- Mark Cooked action;
- FIFO ingredient issue;
- atomic cook transaction;
- actual cost capture;
- cooked-meal history;
- immutable historical meal view;
- Correct Meal workflow;
- shopping and allocation recalculation after cooking.

Deliverable:

The complete Purchase → Inventory → Recipe → Planning → Consumption → Shopping loop works end to end.

---

## Phase 9 — Dashboard and Operational Polish

Build:

- current inventory value;
- monthly purchases;
- monthly cooked-food cost;
- monthly food waste;
- planned meal cost;
- unresolved shopping requirements;
- planned-meal count;
- expiring-soon list;
- responsive UI refinement;
- empty states;
- validation improvements;
- common-action shortcuts.

Deliverable:

The household can understand both the operational and financial state of its food from one landing page.

---

## Future Enhancements

After the MVP is stable, consider:

### Minimum Inventory / Staples

Allow desired minimum quantities and generate restock requirements separately from meal-plan shortages.

### Budget Tracking

Weekly/monthly food budgets and expected grocery spend.

### What Can We Make?

Compare recipes to Available inventory and rank by:

- complete availability;
- fewest missing ingredients;
- inventory utilization;
- estimated cost.

### Expiration-Driven Recommendations

Recommend recipes using lots approaching expiration.

### Recipe Variants and Ingredient Substitutions

Support acceptable alternative food items and recipe families.

### Food Waste Analytics

Report:

- waste by food;
- waste by category;
- waste trend;
- repeated overbuying.

### Inventory Utilization Analytics

Identify:

- long-held inventory;
- repeatedly purchased but rarely consumed foods;
- high-value dormant inventory;
- bulk purchases with poor turnover.

### Nutrition

Nutrition metadata and meal-level aggregation.

### Leftover Tracking

Prepared-food inventory may eventually exist as a separate inventory concept.

It should not be retrofitted by treating leftovers as raw ingredients.

### Receipt OCR / Barcode Support

Use scanning only after manual grocery-trip entry is proven and stable.

### Intelligent Meal Planning

Potential future recommendations:

- low-cost meals;
- maximum inventory utilization;
- expiration-aware planning;
- budget-constrained grocery selection;
- high-protein/low-cost meals.

### Cloud Deployment

Future hosted deployment should preserve:

- household data isolation;
- secure authentication;
- database backups;
- HTTPS;
- secret management;
- deployment migrations.

# Logical Dependency Chain

## 1. Establish Domain Vocabulary First

Implement:

- Household
- User
- FoodItem
- Unit
- Category
- StorageLocation

These concepts are referenced by nearly everything else.

Do not start with dashboard or meal-planning UI before the inventory vocabulary is stable.

---

## 2. Build Inventory Before Recipes

Inventory is the accounting foundation.

Implement and test:

- purchase lots;
- inventory transactions;
- FIFO;
- quantity conversion;
- aggregate stock;
- inventory value.

Without this foundation, recipe-cost calculations will become temporary implementations that later need replacement.

---

## 3. Make Inventory Visibly Useful Early

After the foundation exists, build an inventory UI immediately.

The first genuinely usable milestone should allow:

- food-item creation;
- purchase entry;
- aggregate inventory browsing;
- lot drill-down;
- manual adjustment.

This provides visible progress before building more sophisticated planning logic.

---

## 4. Add Grocery Trip Before Meal Planning

The product needs a low-friction way to populate inventory.

The Record Grocery Trip workflow should therefore exist before the shopping list is automatically generated.

Initially it can operate without shopping-list pre-population.

Later the active shopping list plugs into the already-working grocery-trip workflow.

---

## 5. Add Recipe Templates After Inventory Is Authoritative

Recipes must reference FoodItem records and use the unit-conversion service.

Do not allow arbitrary free-text ingredients in MVP if those ingredients are expected to participate in inventory calculations.

---

## 6. Introduce Recipe Instances Before Allocation

Recipe templates alone should never affect inventory.

Create the template-to-instance cloning model first.

Then make active instances contribute to allocation.

This prevents future coupling between saved recipes and planned meals.

---

## 7. Derive Allocation Before Shopping

Once planned recipe instances can calculate:

- Actual
- Allocated
- Available
- Shortfall

the shopping-list engine becomes straightforward.

Shopping is a consequence of Shortfall, not an independent demand system.

---

## 8. Connect Shopping Back to Grocery Trips

The active shopping list should pre-populate the existing Record Grocery Trip experience.

Purchased quantities create inventory.

Inventory changes recalculate Shortfall.

This closes the planning/purchasing feedback loop.

---

## 9. Add Cooking Only After FIFO Is Thoroughly Tested

Cooking is one of the highest-risk operations because it:

- releases allocation;
- mutates physical inventory;
- crosses multiple lots;
- establishes historical meal cost;
- changes shopping requirements.

The cook service should be built on an already-tested FIFO domain layer.

---

## 10. Build Dashboard Last

Dashboard metrics should be projections of authoritative underlying transactions.

Do not build dashboard-specific accounting logic.

If core domain data is correct, dashboard implementation should mainly be query/aggregation work.

# Risks and Mitigations

## Risk 1 — Inventory Accuracy Creates Too Much User Work

### Concern

The household wants high inventory accuracy, but household food consumption is inherently messy.

Manual logging of every ingredient could make the system burdensome.

### Mitigation

Automate the highest-volume adjustments:

- grocery trip creates inventory;
- meal cooking consumes ingredients;
- planned meals allocate ingredients;
- shopping shortages recalculate automatically.

Provide fast correction tools for exceptions.

Measure success partly by how few manual inventory transactions are required.

---

## Risk 2 — Unit Conversion Complexity Expands Uncontrollably

### Concern

Food units frequently cross count, weight, and volume boundaries.

Attempting automatic conversions such as onions-to-cups or cheese-cups-to-ounces requires ingredient-specific density/yield data.

### Mitigation

MVP allows only mathematically compatible unit families.

`each` is isolated.

Reject incompatible combinations clearly.

Ingredient-specific conversion rules can be added later if real usage proves necessary.

---

## Risk 3 — Allocation and Inventory Get Double-Counted

### Concern

Actual, Allocated, Available, Shortfall, and Shopping List could accidentally become independent mutable quantities.

That would create reconciliation bugs.

### Mitigation

Persist the minimum necessary facts.

Derive:

- Actual from lots;
- Allocated from planned instances;
- Available and Shortfall mathematically;
- meal-driven shopping requirements from Shortfall.

Document these as domain invariants and cover them with automated tests.

---

## Risk 4 — Shopping List State Becomes Inconsistent

### Concern

A checkbox-oriented shopping list can conflict with meal-plan requirements after partial purchases or plan changes.

### Mitigation

Treat meal-driven shopping quantity as a derived requirement.

Recalculate it whenever planning or Actual inventory changes.

Do not permanently clear a meal-plan shortage merely because a line was checked.

---

## Risk 5 — Cooked Meals Rewrite History

### Concern

If users can freely edit cooked recipe instances, historical inventory and financial data can silently change.

### Mitigation

Lock cooked meals.

Require a dedicated correction operation.

Corrections must preserve an auditable transaction history.

---

## Risk 6 — FIFO Logic Produces Financial Errors

### Concern

FIFO affects:

- inventory value;
- cooked meal cost;
- waste value;
- corrections.

A defect here contaminates most financial reporting.

### Mitigation

Centralize FIFO logic in one service.

Use Decimal values.

Add comprehensive automated tests.

Use atomic database transactions.

Never duplicate FIFO calculations in frontend code.

---

## Risk 7 — Concurrent Household Actions

### Concern

Two household members could perform inventory-affecting actions at roughly the same time.

Example:

Both users cook meals consuming the same remaining chicken.

### Mitigation

Perform issue operations transactionally.

Use database-level locking when selecting/modifying inventory lots.

Reject the second transaction cleanly if physical inventory is no longer sufficient.

---

## Risk 8 — Overbuilding the MVP

### Concern

The original product vision supports many valuable features, but adding leftovers, nutrition, recommendations, budgeting, staples, substitutions, OCR, or recipe intelligence too early could delay the core closed-loop system.

### Mitigation

Hold the MVP boundary firmly around:

- inventory;
- recipes;
- planned instances;
- allocation;
- shopping;
- grocery trips;
- cooking;
- waste;
- dashboard.

Future features should consume the core data model rather than reshape it.

---

## Risk 9 — Leftovers Reduce Apparent Household Inventory Accuracy

### Concern

When a meal is cooked, raw ingredients leave ingredient inventory even if some prepared food remains physically in the refrigerator.

Therefore the application does not represent every edible calorie physically present in the house.

### Mitigation

This is an intentional MVP tradeoff.

Document explicitly that:

**Inventory means ingredient inventory, not prepared-food inventory.**

If leftover tracking is later introduced, model prepared food as a separate concept rather than altering historical ingredient transactions.

---

## Risk 10 — Recipe Costs for Planned Meals Are Only Estimates

### Concern

Actual FIFO cost at cooking time may differ from the cost preview when a meal was planned because purchases, adjustments, or other meals may change inventory composition.

### Mitigation

Clearly distinguish:

- **Estimated planned meal cost**
- **Actual cooked meal cost**

Only cooked meals are financially final.

# Appendix

## A. Core Domain Definitions

### Actual

Physical ingredient stock presently represented by purchase lots.

### Allocated

Ingredient quantities required by active planned recipe instances.

### Available

`max(Actual - Allocated, 0)`

### Shortfall

`max(Allocated - Actual, 0)`

### On Shopping List

Quantity represented on the household's single active shopping list.

### Recipe Template

Reusable definition of a meal.

Does not allocate or consume inventory.

### Recipe Instance

Editable clone of a recipe associated with a planned meal.

While planned, its ingredients create allocations.

### Cooked Meal

Finalized recipe instance whose actual ingredient quantities have been issued from inventory.

### Purchase Lot

A specific acquisition of a canonical food item with its own quantity, price, date, location, and optional expiration.

### FIFO

First In, First Out inventory-costing method.

Oldest purchase lots are consumed first.

---

## B. Core Inventory Equations

For food item `F`:

```text
Actual(F)
    = sum(remaining quantity of all inventory lots for F)

Allocated(F)
    = sum(canonical ingredient quantity for F
          across all PLANNED recipe instances)

Available(F)
    = max(Actual(F) - Allocated(F), 0)

Shortfall(F)
    = max(Allocated(F) - Actual(F), 0)

InventoryValue(F)
    = sum(remaining lot quantity × lot unit cost)
```

---

## C. Core System Invariants

1. Physical inventory may never silently become negative.
2. Every inventory-changing operation creates inventory transaction history.
3. A recipe template never directly affects inventory.
4. Planned recipe instances allocate but do not consume.
5. Cooked recipe instances consume inventory.
6. FIFO is applied only when physical inventory leaves stock.
7. Allocation does not reserve individual lots.
8. Cooked meal cost is based on actual lots consumed.
9. Expiration belongs to inventory lots.
10. `each` cannot automatically convert to weight or volume.
11. Available is never negative.
12. A shortage is represented explicitly as Shortfall.
13. Shopping-list presence does not equal inventory.
14. Grocery-list checkoff does not create inventory.
15. Grocery Trip submission creates purchase inventory.
16. Partial purchases leave unresolved Shortfall visible.
17. Cooked meals are historical records and require explicit correction.
18. Leftovers are outside MVP inventory scope.
19. Servings are outside MVP calculation scope.
20. Monetary calculations use decimal arithmetic rather than floating point.

---

## D. Example End-to-End Scenario

### Purchase

The household buys:

**Chicken Breast**

- 5 lb
- $14.95
- $2.99/lb
- Garage Freezer

A purchase lot is created.

Inventory:

- Actual: 5 lb
- Allocated: 0 lb
- Available: 5 lb
- Shortfall: 0 lb

### Plan Monday Meal

Chicken Tacos template requires:

- 3 lb Chicken Breast

A recipe instance is created.

Inventory:

- Actual: 5 lb
- Allocated: 3 lb
- Available: 2 lb
- Shortfall: 0 lb

### Plan Thursday Meal

Chicken Curry template requires:

- 4 lb Chicken Breast

Inventory:

- Actual: 5 lb
- Allocated: 7 lb
- Available: 0 lb
- Shortfall: 2 lb

Shopping List:

- Chicken Breast — 2 lb required

### Grocery Trip

Shopping requirement:

2 lb

Actual purchase:

- 3.5 lb
- $8.72

A second purchase lot is created.

Inventory:

- Actual: 8.5 lb
- Allocated: 7 lb
- Available: 1.5 lb
- Shortfall: 0 lb

Shopping requirement disappears.

### Cook Monday

Before cooking, the user adjusts the instance:

3 lb → 2.6 lb Chicken Breast

The meal is marked Cooked.

Allocation falls by 2.6 lb.

FIFO removes 2.6 lb from the oldest lot.

Inventory:

- Actual: 5.9 lb
- Allocated: 4 lb
- Available: 1.9 lb
- Shortfall: 0 lb

Historical Monday meal receives actual chicken cost:

`2.6 × $2.99 = $7.774`

Internal precision is retained and display formatting rounds appropriately.

### Waste

Later, 0.5 lb of chicken spoils.

The household records:

- Chicken Breast
- 0.5 lb
- Spoiled

FIFO removes the appropriate inventory and assigns its cost to food waste.

Dashboard updates automatically.

---

## E. Recommended Repository Structure

```text
/
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   ├── inventory/
│   │   │   ├── grocery-trips/
│   │   │   ├── recipes/
│   │   │   ├── meal-plan/
│   │   │   └── shopping/
│   │   ├── routes/
│   │   ├── types/
│   │   └── utils/
│   └── ...
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── fifo.py
│   │   │   ├── inventory.py
│   │   │   ├── grocery_trips.py
│   │   │   ├── meal_planning.py
│   │   │   ├── cooking.py
│   │   │   └── shopping.py
│   │   └── queries/
│   ├── tests/
│   └── alembic/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## F. Cursor Implementation Guidance

When handing this PRD to Cursor, development should follow these rules:

1. Implement one roadmap phase at a time.
2. Do not scaffold future features into current UI unless necessary for the data model.
3. Add migrations for every database-model change.
4. Add backend tests for domain behavior before relying on frontend testing.
5. Keep financial and inventory calculations on the backend.
6. Do not duplicate inventory formulas in React.
7. Use database transactions for every multi-step inventory mutation.
8. Prefer derived values over redundant persisted balances.
9. Keep API contracts typed and explicit.
10. Preserve historical transaction data.
11. Do not add leftover or serving logic unless the PRD is intentionally revised.
12. Do not substitute simpler average-cost accounting for FIFO.
13. Do not allow negative Actual inventory as an implementation shortcut.
14. Optimize the household workflow before adding analytical sophistication.

---

## G. MVP Acceptance Criteria

The MVP is complete when the following real-world scenario can be performed successfully:

1. Two household users can log in.
2. Users can configure food categories and storage locations.
3. A grocery trip can be entered.
4. Purchases create FIFO inventory lots.
5. Aggregate inventory accurately shows physical stock and value.
6. A recipe can be created from canonical food items.
7. A recipe can be placed on a weekly meal plan.
8. Placing the recipe creates an editable recipe instance.
9. The instance immediately allocates inventory.
10. Insufficient inventory creates Shortfall.
11. Shortfall automatically appears on the active shopping list.
12. A later grocery trip can partially or fully satisfy that shortage.
13. The recipe instance can be edited before cooking.
14. Marking it Cooked automatically issues final ingredient quantities from FIFO inventory.
15. Actual cooked-meal cost is preserved historically.
16. Allocations and shopping requirements update after cooking.
17. Incorrect cooked-meal data can be corrected through an auditable workflow.
18. Spoiled/discarded inventory can be recorded and costed.
19. Expiring lots are visible.
20. Dashboard metrics agree with underlying inventory and transaction records.
21. The entire application runs locally through Docker Compose.
