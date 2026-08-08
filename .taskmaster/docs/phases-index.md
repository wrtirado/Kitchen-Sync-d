# Phase PRD Index

Source of truth: `master-prd.md` (~2660 lines). Too large for a single Task Master `parse-prd` run.

## Split strategy

Use the master PRD’s own **Development Roadmap** (Phases 1–9). Each phase file is self-contained for `parse-prd`, includes only the features/models/APIs/UX/risks needed for that phase, and assumes prior phases are done.

| File | Tag suggestion | Scope | Depends on |
|------|----------------|-------|------------|
| `phase-01-foundation.md` | `phase-1-foundation` | Docker, stack, auth, shell | — |
| `phase-02-food-catalog.md` | `phase-2-catalog` | Food items, units, categories, locations | Phase 1 |
| `phase-03-inventory-engine.md` | `phase-3-inventory` | Lots, FIFO, aggregates, adjust/waste, expiration | Phase 2 |
| `phase-04-grocery-trip.md` | `phase-4-grocery` | Record grocery trip → purchase lots | Phase 3 |
| `phase-05-recipe-templates.md` | `phase-5-recipes` | Recipe templates + cost/missing preview | Phase 3 |
| `phase-06-meal-planner.md` | `phase-6-planner` | Recipe instances, weekly plan, allocation | Phase 5 |
| `phase-07-shopping-list.md` | `phase-7-shopping` | Derived shopping list + trip prefill | Phases 4 + 6 |
| `phase-08-cook-meal.md` | `phase-8-cook` | Mark cooked, FIFO issue, history, correct | Phases 3 + 6 + 7 |
| `phase-09-dashboard.md` | `phase-9-dashboard` | Dashboard metrics + polish | Phase 8 |

## Recommended Task Master workflow

```bash
# Parse one phase at a time into an isolated tag
task-master parse-prd .taskmaster/docs/phase-01-foundation.md --tag phase-1-foundation -n 8
task-master parse-prd .taskmaster/docs/phase-02-food-catalog.md --tag phase-2-catalog -n 10
# ...etc

# Or append into master after foundation exists:
task-master parse-prd .taskmaster/docs/phase-02-food-catalog.md --append -n 10
```

Keep `-n` modest (8–12) for large phases (3, 6, 8). Analyze complexity + expand after each parse.

## Do not parse

- `master-prd.md` — reference only
- `phases-index.md` — this file
