# Kitchen-Sync-d / Home Food Inventory

Private household web app for managing food inventory, purchase costs, recipes, meal planning, grocery shopping, and food waste as one connected system.

## Prerequisites

- Docker
- Docker Compose v2

No host Python/Node installs are required to run the stack.

## Quick start

```bash
# 1. Configure environment (merge carefully if you already have Task Master keys in `.env`)
cp .env.example .env

# 2. Boot the stack
docker compose up --build
```

Startup flow:

```text
compose → load .env → start db (healthy) → start api (healthy) → start frontend
```

## Service URLs

| Service  | URL |
|----------|-----|
| Frontend | http://localhost:5174 |
| API      | http://localhost:8001 |
| API health | http://localhost:8001/health |
| Postgres | localhost:5433 (`kitchen` / `kitchen` / `kitchen_sync`) |

## Project layout

```text
/
├── frontend/          # React + TypeScript + Vite
├── backend/           # FastAPI + SQLAlchemy + Alembic
├── docker-compose.yml
├── .env.example
└── README.md
```

## Development notes

- App code under `backend/app` and `frontend/` is bind-mounted for live reload.
- Frontend `node_modules` live in a named Docker volume so the Alpine container does not use a host-native install.
- Postgres data persists in the `postgres_data` volume.
- Keep secrets in `.env` (gitignored). Commit only `.env.example`.

## Troubleshooting

**`docker compose` not found** — use Docker Desktop / Compose v2 (`docker compose`, not legacy `docker-compose`).

**Port already in use** — change `FRONTEND_PORT`, `API_PORT`, or `POSTGRES_PORT` in `.env`.

**API unhealthy** — check `docker compose logs api` and confirm Postgres is healthy: `docker compose ps`.

**Frontend can’t reach API** — `VITE_API_BASE_URL` must be reachable from your browser (usually `http://localhost:8001`), not the Docker DNS name `api`.

**Reset database volume**

```bash
docker compose down -v
docker compose up --build
```
