# Notes API: From Code to Production

[![CI/CD](https://github.com/dlwluena/esof401-deploy-and-observe/actions/workflows/ci.yml/badge.svg)](https://github.com/dlwluena/esof401-deploy-and-observe/actions/workflows/ci.yml)

ESOF401 Software Deployment and Maintenance, final project.

A small FastAPI service that is packaged, deployed automatically and made observable
with free industry tools.

| Phase | Tool |
|---|---|
| Packaging | Docker + Docker Compose |
| Deployment (CI/CD) | GitHub Actions |
| Monitoring | Prometheus + Grafana |
| Logging (bonus) | Grafana Loki + Grafana Alloy |

## Architecture

```mermaid
flowchart TB
    subgraph ci["CI/CD: GitHub Actions"]
        direction LR
        dev["Developer"] -->|git push| gh["GitHub repository"] --> build["build"] --> test["test"] --> package["package<br/>image + smoke test"] -->|docker push| ghcr[("GHCR<br/>ghcr.io/dlwluena/notes-api")]
    end

    subgraph host["One machine: docker compose up -d"]
        direction LR
        client["Users /<br/>traffic script"] -->|HTTP :8000| app["Notes API<br/>FastAPI"]
        app -->|"/metrics, scraped every 5 s"| prom["Prometheus :9090<br/>+ alert rules"]
        app -->|JSON logs on stdout| docker[("Docker")]
        docker -->|read via Docker socket| alloy["Grafana Alloy :12345"]
        alloy -->|push| loki["Loki :3100"]
        prom -->|PromQL| grafana["Grafana :3000<br/>dashboard + Explore"]
        loki -->|LogQL| grafana
    end

    ci ~~~ host
```

| Flow | Path |
|---|---|
| Deployment | `git push` → GitHub Actions builds, tests and packages the app → image published to GHCR |
| Metrics | Notes API `/metrics` → Prometheus (scrape and alert rules) → Grafana dashboard |
| Logs | Notes API stdout (JSON) → Docker → Alloy → Loki → Grafana (Explore and log panels) |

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

## Monitoring

`docker compose up -d` also starts Prometheus and Grafana:

- Prometheus: http://localhost:9090 scrapes `app:8000/metrics` every 5 s
  (targets at `/targets`, alerts at `/alerts`).
- Grafana: http://localhost:3000 (login `admin` / `admin`) opens the provisioned
  **Notes API** dashboard: status, requests/s, 5xx error rate, notes stored,
  request rate per endpoint, responses by status code and p50/p95/p99 latency.

Alert rules (`monitoring/prometheus/alert-rules.yml`):

| Alert | Fires when |
|---|---|
| `NotesApiDown` | the app cannot be scraped for 30 s |
| `HighErrorRate` | more than 5 % of requests return 5xx for 30 s |
| `HighLatencyP95` | p95 latency is above 500 ms for 30 s |

## Demo traffic

`scripts/generate-traffic.sh` sends traffic in four phases (normal, errors, slow, normal),
so each one is visible on the dashboard, in the alerts and in the logs:

```bash
scripts/generate-traffic.sh 90    # 90 seconds per phase, about 6 minutes in total
```

During the *errors* phase `HighErrorRate` fires, and during the *slow* phase `HighLatencyP95` fires.

## Logs

Every log line is one JSON object written to stdout, with `level` (`info`, `warning`, `error`),
`message`, request fields (`method`, `path`, `status`, `duration_ms`), and the student name and ID.

Grafana Alloy (http://localhost:12345) reads the containers' logs through the Docker socket,
adds the labels `container`, `service` and (for the app) `level`, and sends them to Loki
(port 3100). In Grafana, open **Explore → Loki**, or see the two log panels at the bottom of
the dashboard. Example queries:

```logql
{service="app", level="error"}
{service="app"} | json | status >= 400
sum by (level) (count_over_time({service="app"}[1m]))
```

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
git clone https://github.com/dlwluena/esof401-deploy-and-observe.git
cd esof401-deploy-and-observe
docker compose up -d --build
```

- API: http://localhost:8000 (interactive docs at http://localhost:8000/docs)
- Grafana: http://localhost:3000 (`admin` / `admin`)
- Prometheus: http://localhost:9090
- Check it: `curl localhost:8000/health`
- Logs: `docker compose logs -f app`
- Stop: `docker compose down`

The container runs as a non-root user and has a Docker `HEALTHCHECK` on `/health`;
`docker ps` shows it as `healthy` once the app is up.

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push and pull request to `main`
(and manually from the Actions tab):

1. **build**: installs the dependencies and checks that the application compiles and imports.
2. **test**: runs the pytest suite and uploads the test report.
3. **package**: builds the Docker image, starts it and waits for the health check to report
   `healthy`, then pushes it to GitHub Container Registry (only on `main`).

The published image can be pulled with:

```bash
docker pull ghcr.io/dlwluena/notes-api:latest
```

No secrets are stored in the repository: the registry login uses the `GITHUB_TOKEN` that
GitHub provides to each run.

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
