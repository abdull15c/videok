# AI Video Processing Platform

Production-oriented runtime for an AI video editor with modular pipeline, queue workers, PostgreSQL persistence, and containerized deployment.

## Architecture

- `frontend/` - React dashboard/upload/settings/logs UI (scaffold)
- `backend/` - FastAPI API and services
- `pipeline/` - deterministic step-by-step processing modules
- `workers/` - Celery worker for async processing
- `ai/` - pluggable AI providers
- `storage/` - input/temp/output assets
- `config/` - platform default configs

## API

- `POST /api/v1/auth/token`
- `POST /api/v1/upload`
- `POST /api/v1/jobs`
- `GET /api/v1/jobs`
- `GET /api/v1/jobs/{id}`
- `GET /api/v1/jobs/{id}/timeline`
- `GET /api/v1/jobs/{id}/events`

## Runtime Stack

- FastAPI API
- Celery workers + Redis queues
- PostgreSQL for jobs/config/context state
- Alembic migrations (versioned DB schema)
- JWT auth + per-IP rate limiting
- Structured JSON logging with `x-request-id`
- Prometheus metrics + alert rules + Grafana dashboard
- Docker Compose orchestration

## Run (Docker, recommended)

1. Start all services:
   - `docker compose up --build`
2. API docs:
   - `http://localhost:8080/docs`
3. Health:
   - `GET http://localhost:8080/health`
4. Metrics:
   - `GET http://localhost:8080/metrics`
5. Prometheus:
   - `http://localhost:9090`
6. Grafana:
   - `http://localhost:3000`
   - default credentials: `admin` / `admin`

DB migrations are applied automatically in API container startup via `alembic upgrade head`.
Secrets are loaded from Docker secrets files mounted into `/run/secrets`.

## Run (TLS ingress profile)

1. Generate local self-signed certificate:
   - `./ops/nginx/generate-self-signed-cert.sh`
2. Start with prod override:
   - `docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build`
3. API docs via TLS:
   - `https://localhost/docs`
4. HTTP is redirected to HTTPS:
   - `http://localhost` -> `https://localhost`

## Run (Local)

1. Install dependencies:
   - `pip install -r requirements.txt`
2. Start PostgreSQL and Redis
3. Set env vars (or copy from `.env.example`)
4. Apply migrations:
   - `alembic upgrade head`
5. Start API:
   - `uvicorn backend.main:app --reload`
6. Start worker:
   - `celery -A workers.worker.celery_app worker --loglevel=info --concurrency=7`

## Frontend MVP

- Location: `frontend/`
- Pages: Upload / Jobs / Settings / Logs
- Run:
  - `cd frontend && npm install && npm run dev`

## API Flow

1. `POST /api/v1/auth/token` -> obtain bearer token
2. `POST /api/v1/upload` -> stores file in `storage/input` (requires bearer token)
3. `POST /api/v1/jobs` -> creates DB record + sends Celery task (requires bearer token)
4. Worker runs pipeline and writes result to `storage/output/{job_id}.mp4`
5. `GET /api/v1/jobs/{id}` -> returns status, error (if any), config and full context (requires bearer token)

## Security Defaults

- Credentials for token endpoint are from env: `API_TOKEN_USER` / `API_TOKEN_PASSWORD`
- JWT signing uses `JWT_SECRET`; change this in production
- Rate limit is controlled by `RATE_LIMIT_PER_MINUTE` (per IP / endpoint scope)
- Upload size limit is controlled by `MAX_UPLOAD_SIZE_MB`
- Prefer file-based secrets:
  - `JWT_SECRET_FILE=/run/secrets/jwt_secret`
  - `API_TOKEN_PASSWORD_FILE=/run/secrets/api_token_password`
- Docker runtime hardening enabled for `api` and `worker`:
  - non-root user, `read_only` filesystem, dropped Linux capabilities, `no-new-privileges`, `tmpfs /tmp`
- Network hardening:
  - `api` is internal-only (no direct host port exposure)
  - reverse proxy on `:8080` is the external ingress
  - internal/external Docker networks are separated
  - prod override enables TLS ingress on `:443` with HTTP->HTTPS redirect
- App hardening:
  - trusted hosts from `ALLOWED_HOSTS`
  - CORS allowlist from `CORS_ORIGINS`

## Secrets Setup

- Template env for secret file bindings: `.env.secrets.example`
- Local secret files for compose:
  - `secrets/jwt_secret.txt`
  - `secrets/api_token_password.txt`

## Observability

- API metrics endpoint: `/metrics`
- Prometheus config: `ops/prometheus/prometheus.yml`
- Alert rules: `ops/prometheus/alert_rules.yml`
- Grafana dashboard JSON: `ops/grafana/vidom-dashboard.json`
- Grafana datasource provisioning: `ops/grafana/provisioning/datasources/prometheus.yml`
- Grafana dashboard provisioning: `ops/grafana/provisioning/dashboards/dashboard-provider.yml`

## Tests

- `pytest tests/unit`
- `pytest tests/integration`
- `pytest tests/e2e -m e2e`

E2E prerequisites:

- Running stack (`docker compose up --build`)
- Host `ffmpeg` installed

## Pipeline Modules

V2 flow for long videos:

1. Validate input (`ffprobe`)
2. Generate proxy (`storage/proxy`)
3. Analyze proxy (scenes/faces/emotions/peaks)
4. Build timeline JSON (`storage/timelines`)
5. One-pass final render (`storage/renders`)
6. Publish output (`storage/output`)

Legacy step modules still exist for incremental feature migration.

