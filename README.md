# Notes API: From Code to Production

ESOF401 Software Deployment and Maintenance, final project.

A small FastAPI service that is packaged, deployed automatically and made observable
with free industry tools.

| Phase | Tool |
|---|---|
| Packaging | Docker + Docker Compose |
| Deployment (CI/CD) | GitHub Actions *(coming next)* |
| Monitoring | Prometheus + Grafana *(coming next)* |
| Logging (bonus) | Grafana Loki *(coming next)* |

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Application status, version, uptime |
| GET | `/notes` | List notes |
| POST | `/notes` | Create a note: `{"title": "...", "content": "..."}` |
| GET | `/notes/{id}` | Get one note (404 if missing) |
| DELETE | `/notes/{id}` | Delete a note |
| GET | `/metrics` | Prometheus metrics |

Demo switches for observability, used to generate slow requests and errors on purpose:

- `GET /notes?delay_ms=800` makes the request slow (max 5000 ms).
- `GET /notes?fail=true` raises an error and returns HTTP 500.

## Logs

Every log line is one JSON object written to stdout, with `level` (`info`, `warning`, `error`),
`message`, request fields (`method`, `path`, `status`, `duration_ms`), and the student name and ID.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `STUDENT_NAME` | `unknown` | Shown in logs and `/health` |
| `STUDENT_ID` | `unknown` | Shown in logs and `/health` |
| `APP_VERSION` | `dev` | Version reported by `/health` |
| `LOG_LEVEL` | `INFO` | Minimum log level |

## Run with Docker (recommended)

Requires Docker Engine with the Compose plugin (Docker Desktop, or Colima on macOS).

```bash
docker compose up -d --build
```

- API: http://localhost:8000 (interactive docs at http://localhost:8000/docs)
- Check it: `curl localhost:8000/health`
- Logs: `docker compose logs -f app`
- Stop: `docker compose down`

The container runs as a non-root user and has a Docker `HEALTHCHECK` on `/health`;
`docker ps` shows it as `healthy` once the app is up.

## Run locally (without Docker)

Requires Python 3.12+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs for the interactive API page.

## Run the tests

```bash
pytest -q
```
