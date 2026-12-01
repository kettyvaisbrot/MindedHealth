# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MindedHealth is a mental healthcare backend system for tracking daily activities (sleep, exercise, meals, seizures) and generating AI-driven insights. It runs in production with real users and licensed therapists, deployed as a single AWS EC2 instance (t3.micro) running the full stack via Docker Compose — see [Infrastructure](#infrastructure). This is **not** a Kubernetes/EKS deployment, despite the `k8s/` manifests present in the repo (see note there).

## Commands

### Local Development

```bash
# Install dependencies
pip install -r requirements-django.txt

# Apply migrations
python manage.py migrate

# Start Django (port 8000)
python manage.py runserver

# Start insights service (port 8002) — separate terminal
cd insights_service && uvicorn app.main:app --host 0.0.0.0 --port 8002

# Start AI microservice (port 8001) — separate terminal
cd ai_microservice && uvicorn main:app --host 0.0.0.0 --port 8001
```

### Tests

```bash
# Run all tests with pytest (Django apps only — see note below)
pytest

# Run specific app
pytest users/
pytest dashboard/

# Django test runner (alternative)
python manage.py test users
python manage.py test dashboard
```

`pytest.ini` excludes `insights_service/` and `ai_microservice/` from this run (`norecursedirs`) — each FastAPI service has its own `tests/` directory and its own CI workflow instead.

### Performance Monitoring

Django-silk is configured; browse `/silk/` when the dev server is running. It is excluded from production: `SilkyMiddleware` is only added to `MIDDLEWARE` and `/silk/` is only routed when `DEBUG=True` ([MindedHealth/settings.py](MindedHealth/settings.py), [MindedHealth/urls.py](MindedHealth/urls.py)).

### CI/CD

`.github/workflows/`: `test.yml` (Django, spins up a Redis service container), `test-ai-microservice.yml`, `test-insights-service.yml` (each scoped to its own directory) run on pushes/PRs. `deploy.yml` triggers after the test workflows pass on `main`; it builds/pushes Docker images and deploys to the production EC2 instance via AWS SSM (`docker-compose pull && up -d`).

## Architecture

### Service Topology

Three independently runnable application services:

| Service | Framework | Port | Role |
|---|---|---|---|
| Django monolith | Django 5.2 + DRF | 8000 | Domain models, auth, API, WebSocket chat |
| Insights service | FastAPI | 8002 | Data aggregation, prompt building, Redis caching |
| AI microservice | FastAPI | 8001 | OpenAI calls, retries, circuit breaker |

Plus two always-on background processes, **Celery worker** and **Celery beat** (see below), and a **Caddy** reverse proxy in front of everything in production.

**AI Insights request flow:** Django → `POST /api/v1/insights` → insights_service → `POST /generate-insight` → ai_microservice → OpenAI GPT-4o-mini → back up the chain. Insights are Redis-cached for 24 hours, keyed `insights:{user_id}:{date}`, with a stored content hash used to detect same-day data changes.

Both inter-service hops are authenticated with a short-lived internal RS256 JWT, separate from the user-facing auth below: Django mints it ([users/internal_tokens.py](users/internal_tokens.py)) and insights_service forwards the *same* token unchanged to ai_microservice rather than re-minting one. Each hop validates independently ([insights_service/app/auth/internal_jwt.py](insights_service/app/auth/internal_jwt.py), [ai_microservice/internal_jwt.py](ai_microservice/internal_jwt.py)).

**Background tasks:** Celery, with Redis as the broker ([MindedHealth/celery.py](MindedHealth/celery.py)). Currently one scheduled task, `chat.tasks.end_chat_day`, run nightly at 23:59 `Asia/Jerusalem` to purge the day's anonymous chat messages and force-disconnect open WebSocket sessions. Runs as dedicated `celery-worker`/`celery-beat` processes (own containers in `docker-compose.yml`, own K8s manifests).

### Django Apps

- **users** — Custom `User` model with `role` field (`therapist` / `patient` / `family`), plus per-role profile models (`TherapistProfile`, `PatientProfile`, `FamilyMemberProfile`).
- **dashboard** — Core activity log models: `FoodLog`, `SportLog`, `SleepingLog`, `Meetings`, `SeizureLog`, `FeltOffLog`, `MedicationIntakeLog`. Service layer lives in `dashboard/services/`.
- **insights** — Django-side orchestration that calls the insights_service; thin wrapper, no models of its own.
- **chat** — Real-time anonymous peer support chat over WebSocket (Django Channels + Redis channel layer; routing in `MindedHealth/routing.py`/`asgi.py`, consumer in `MindedHealth/consumers.py`). Pseudonymous — the real username is never broadcast. Messages are encrypted at rest (`chat/encryption.py`), muted after repeated moderation violations (`chat/moderation.py`), and purged nightly by Celery (see above).
- **chatbot** — *(stub, not implemented)* A separate, HTTP-only AI assistant endpoint. Currently returns a hardcoded placeholder string (`chatbot/services/chatbot_service.py`) regardless of input. A second, unused implementation (`chatbot/ai_chatbot.py`) calls the deprecated `openai.Completion`/`text-davinci-003` API but is never actually invoked (dead code, shadowed by the stub). Do not confuse this app with **chat** above.
- **medications** — Medication tracking. Note: `dashboard.MedicationIntakeLog` references medications only via a plain `medication_ref_id` integer, not a real foreign key — there is no DB-level referential integrity between the two apps.
- **my_statistics** — User statistics and analytics views.
- **therapist_portal** — Therapist-facing views for patient documentation, seizure calendars, and medication adherence (`therapist_portal/views.py`, `formatters.py`). Patient-data access is authorized via `get_owned_patient_or_404` (`therapist_portal/utils.py`) checked per-view, not a DRF permission class. Includes a `PatientAlert` model that is currently a placeholder — no detection logic writes to it yet.
- **what_interested_you** — Minor app backing a single `SearchableItem` model.

### Key Configuration Files

- [MindedHealth/settings.py](MindedHealth/settings.py) — All Django config, fully env-driven.
- [MindedHealth/urls.py](MindedHealth/urls.py) — URL routing; Swagger docs available at `/swagger/`.
- [MindedHealth/asgi.py](MindedHealth/asgi.py) — WebSocket routing via Channels.
- [users/internal_tokens.py](users/internal_tokens.py) — Issues the internal service-to-service JWT described above.
- [insights_service/app/services/insights_engine.py](insights_service/app/services/insights_engine.py) — Core insight generation with Redis caching logic.
- [ai_microservice/main.py](ai_microservice/main.py) — FastAPI endpoint with retry logic, exponential backoff, and a failure-threshold circuit breaker (simple in-process counter, not distributed across replicas).

### Database

- **Development:** SQLite3 (`db.sqlite3`)
- **Production:** Containerized PostgreSQL 15 (`docker-compose.yml`), running on the same EC2 instance as the app — **not** a managed AWS RDS instance.
- **Caching/sessions/broker:** Redis, used for: the Django cache backend, cache-backed sessions, the Channels layer, the Celery broker, DRF throttling counters (incl. a scoped rate limit on the AI-insight endpoint to cap OpenAI spend), and django-axes lockout counters. insights_service additionally runs its own separate Redis client for its 24h AI-insight cache.

### Required Environment Variables (`.env`)

```
DJANGO_SECRET_KEY=
DJANGO_DEBUG=True
OPENAI_API_KEY=
AI_SERVICE_URL=http://localhost:8001   # insights_service → ai_microservice; or http://ai-microservice:8001 in Docker Compose
REDIS_HOST=localhost
REDIS_PORT=6379
DB_NAME=mindedhealth
DB_USER=mindeduser
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5432
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
GOOGLE_SEARCH_API_KEY=
GOOGLE_SEARCH_CSE_ID=
```

### Infrastructure

- **terraform/** — Provisions the actual production infrastructure: a VPC and a single `aws_instance` (t3.micro) running the full Docker Compose stack, plus IAM/OIDC role for GitHub Actions deploys. No EKS cluster and no RDS instance are provisioned.
- **k8s/** — Kubernetes manifests (Deployments/Services/HPA for Django, AI microservice, Celery worker/beat, Redis). These are **not currently backed by any provisioned Kubernetes cluster** — not deployed, not reachable from terraform's actual resources. Treat as a planned/exploratory migration path, not current production infra.
- **docker-compose.yml** — The real production topology: `caddy` (reverse proxy), `redis`, `postgres`, `django`, `ai-microservice`, `insights-service`, `celery-worker`, `celery-beat`.
- Dockerfiles exist at the repo root (Django), `ai_microservice/Dockerfile`, and `insights_service/Dockerfile`.

## Known Gaps / In-Progress Work

- **chatbot app** — AI response is a hardcoded stub; not wired to OpenAI or any AI service (see Django Apps above).
- **`therapist_portal.PatientAlert`** — model exists but no code currently writes to it; its own docstring confirms this is a placeholder for a not-yet-built alerting feature. A `patient_alerts` route is referenced in a code comment as "not yet merged."
- **AI insight prompt's medication-details block** (`insights_service/app/services/prompt_builder.py`) is dead code — the metrics computer that would populate it never sets that key.
- **k8s/ manifests** — orphaned relative to actual infra (see Infrastructure above); also reference older image tags than what `docker-compose.yml` actually deploys.
- `docs/test-debt.md` tracks a known set of CI tests currently skipped due to past refactors (non-blocking for deploy).

For known reliability/security-sensitive bugs and exact internal threshold values, see `CLAUDE.local.md` (not committed — ask whoever has it, or regenerate from the codebase).
