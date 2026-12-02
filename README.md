# Lumen

A calm iPhone widget that rotates facts, mental models, micro-actions and reflection prompts at fixed daily slots.

No feed, no streaks, no notifications. Works fully offline. Every content item carries a source.

![ci](https://github.com/assainzh2/lumen/actions/workflows/ci.yml/badge.svg)

## Status
What works today is the database layer of the backend:
- **Schema:** Postgres tables `sources`, `kinds`, `chunks`, `items`, `reviews`, `packs`, `pack_items` and `admin_users`, created by hand-written SQL in Alembic migrations (`apps/api/migrations/versions`).
- **Tests** (`apps/api/tests`, pytest against a real Postgres):
  - migration round trips: `alembic upgrade head` creates the tables and `downgrade base` removes them (checked for `sources`, `kinds`, `packs`, `pack_items`);
  - constraints per table: required columns, foreign keys, unique rules (e.g. case-insensitive admin email, no duplicate item in a pack), allowed values (review decisions, pack versions), and a rejected review must carry a reason.
- **CI:** GitHub Actions runs the test suite on every push to `main` and on pull requests, against a Postgres service container.

Current phase: 1, schema and API (`docs/ROADMAP.md`). Next step: the FastAPI API with admin auth.

## Structure
- `apps/api`: backend: Alembic migrations and tests today; FastAPI API next
- `apps/ios`: SwiftUI + WidgetKit app (planned)
- `apps/worker`: content pipeline: ingest, generate, verify, dedupe, review (planned)
- `apps/dashboard`: Next.js admin review UI (planned)
- `packages/evals`: labeled set and metrics (planned)
- `infra`: docker-compose (Postgres)
- `docs`: roadmap, scheduler spec, architecture decision records, learning log

## Run locally
Needs Docker and [uv](https://docs.astral.sh/uv/). From the repo root:

```sh
cp .env.example .env   # then change POSTGRES_PASSWORD
docker compose --env-file .env -f infra/docker-compose.yml up -d   # start the database
(set -a; source .env; set +a; cd apps/api && uv run --python 3.12 pytest)   # run the tests
docker compose -f infra/docker-compose.yml down   # stop it (data stays in infra/pgdata/)
```

## How I build this
I build Lumen to learn backend engineering properly. I write the database schema, migrations, SQL and tests myself; Claude Code acts as my mentor, scaffolds boilerplate, and drafts the docs (learning log, roadmap), which I review. CLAUDE.md holds the rules it works under.
