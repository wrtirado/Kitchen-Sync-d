# Phase 1 — Application Foundation

## Product Context

**Product:** Home Food Inventory — private household web app for food inventory, costs, recipes, meal planning, shopping, and waste as one connected system.

**Users:** Two trusted heads of household with equal permissions.

**Guiding principle:** The household manages food. The application manages the accounting.

**Core lifecycle (full MVP):** Purchase → Inventory → Recipe Template → Planned Recipe Instance → Allocation → Cooking → FIFO Consumption → Shopping Recalculation

This phase builds only the runnable foundation. Later phases add domain features.

**MVP non-goals (global — do not build):** leftovers, servings, nutrition, OCR/barcode, recommendations, multi-household, complex roles, cloud deployment assumptions.

---

# Overview

Stand up the local full-stack application so two household users can authenticate and reach a navigable shell. No inventory domain yet.

**Deliverable:** Run the entire app locally with Docker Compose, sign in, and reach the application shell.

---

# Core Features

## Household Authentication

- Individual accounts for household members (two or more allowed).
- All users belong to one household; equal permissions in MVP.
- Email/username + password; passwords securely hashed.
- All household data scoped to `household_id`.
- Authenticated API routes for household data.
- No invitation flow, role hierarchy, password-recovery email, or external IdP in MVP.

## Application Shell

- Basic authenticated navigation shell for future feature areas (inventory, recipes, meal plan, shopping, grocery trips, dashboard).
- Do not scaffold fake feature UIs beyond placeholders/empty routes if needed for nav.

## Local Deployment

- Docker + Docker Compose with containers: `frontend`, `api`, `db`.
- Health checks for API and DB.
- Environment configuration via `.env` / `.env.example`.
- No host-specific state outside mounted volumes and env config.

---

# User Experience

## Personas

Equal-permission household managers who will later share inventory, planning, and shopping.

## Flow: First Run

1. `docker compose up`
2. User signs in (or creates seed users via migration/seed).
3. Lands in authenticated application shell.
4. Can sign out.

No large onboarding/config wizard.

## UX Notes

- Responsive layout from day one (mobile-friendly even though first deploy is local Docker).
- Keep shell minimal; do not invent inventory screens yet.

---

# Technical Architecture

## Stack

**Frontend:** React, TypeScript, Vite, React Router, TanStack Query, lightweight CSS/component approach.

**Backend:** Python, FastAPI, SQLAlchemy 2.x, Pydantic, Alembic.

**Database:** PostgreSQL.

**Deploy:** Docker Compose (`frontend`, `api`, `db`).

## Models (this phase)

### Household
- id, name, created_at

### User
- id, household_id, email/username, password_hash, active, created_at

## API (this phase)

- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- Health endpoint(s)

## Backend Principles (establish now)

- Domain/service layer for future inventory-affecting ops (controllers must not mutate balances directly later).
- Separate persistence models from client-facing API schemas.
- Monetary/quantity types will use `NUMERIC` / `Decimal` — establish patterns even if unused yet.
- Timestamps in UTC.

## Repo Structure (target)

```text
/
├── frontend/
│   └── src/ (api, components, features/auth, routes, types, utils)
├── backend/
│   └── app/ (api, core, db, models, schemas, services)
│   └── alembic/
│   └── tests/
├── docker-compose.yml
├── .env.example
└── README.md
```

## Testing (this phase)

- Auth login/logout/me
- Password hashing
- Household scoping basics
- Health checks / compose smoke test

---

# Development Roadmap

## In Scope

- Repository structure
- React + TypeScript frontend
- FastAPI backend
- PostgreSQL + Alembic migrations
- Docker Compose environment
- Environment configuration
- Health checks
- Authentication
- Household and User models
- Shared API/client setup
- Basic navigation shell

## Out of Scope

Everything domain-related: food items, inventory, recipes, shopping, dashboard metrics.

## Acceptance Criteria

1. `docker compose up` brings up frontend, API, and Postgres.
2. At least two users can log in to the same household.
3. Authenticated shell is reachable; unauthenticated API access to protected routes fails.
4. Alembic migrations apply cleanly on fresh DB.
5. `.env.example` documents required configuration.

---

# Logical Dependency Chain

1. Compose + Postgres
2. Alembic + Household/User models
3. Auth endpoints + password hashing
4. Frontend API client + login
5. Authenticated shell/nav

Foundation must exist before Phase 2 catalog work.

---

# Risks and Mitigations

## Overbuilding shell / premature features

**Risk:** Scaffolding full feature UIs or premature domain models.

**Mitigation:** Placeholders only. Add migrations/models when a phase needs them.

## Auth retrofit later

**Risk:** Skipping auth because local-only.

**Mitigation:** Auth exists from Phase 1; data always household-scoped.

---

# Appendix

## Cursor Rules for This Phase

1. Implement only this phase.
2. Add a migration for every model change.
3. Keep API contracts typed and explicit.
4. Do not add leftover/serving/OCR/recommendation logic.

## Suggested Task Master Tag

`phase-1-foundation`
