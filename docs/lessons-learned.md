# Problems and lessons learned

Notes collected during setup, for the "Problems and lessons learned" section of the report.

## 1. Docker Desktop too heavy on an 8 GB laptop
**Problem:** Docker Desktop made the 8 GB MacBook (Apple M2) slow.
**Fix:** Used Colima instead: a free, open-source Docker runtime without a GUI, started with a
fixed limit (`colima start --cpu 2 --memory 3 --disk 20`). The normal `docker` and
`docker compose` commands work unchanged.
**Lesson:** Container tools need resources; limit them explicitly on small machines.

## 2. `docker-credential-desktop: executable file not found`
**Problem:** The first `docker run hello-world` failed. `~/.docker/config.json` still contained
`"credsStore": "desktop"` from an old Docker Desktop installation, so the Docker CLI tried to
use a credential helper that no longer existed.
**Fix:** Removed the `credsStore` line (and other Docker Desktop plugin settings) from the config.
**Lesson:** Uninstalling a tool can leave configuration behind; read the error message for the
missing program name.

## 3. Container kept restarting: `PermissionError: /app/app/__init__.py`
**Problem:** The container runs as a non-root user (`appuser`) for security. One source file had
owner-only permissions (`600`) on the host, and `COPY` keeps those permissions, so `appuser`
could not read it and Uvicorn crashed on start. `docker inspect` showed the container as
`unhealthy` and `docker compose logs` showed the error.
**Fix:** Added `RUN chmod -R a+rX /app/app` after the `COPY` in the Dockerfile (and fixed the
file mode on the host).
**Lesson:** Running as non-root is safer but makes file permissions matter; the health check and
logs found the problem quickly.

## 4. Build context grew to 3.24 MB
**Problem:** After saving report screenshots in the project folder, the build printed
`Sending build context to Docker daemon 3.24MB` instead of about 11 kB.
**Fix:** Added `report` and `docs` to `.dockerignore`; the context went back to 11.2 kB and the
image did not change.
**Lesson:** Read the first line of the build output, and update `.dockerignore` when adding
non-code folders.

## 5. `buildx Docker CLI plugin not found`
**Problem:** Colima does not ship the `buildx` plugin, so Compose falls back to the classic builder.
**Fix:** Builds still work; optional fix on macOS: `brew install docker-buildx` and link it into
`~/.docker/cli-plugins`. GitHub Actions uses BuildKit, so the pipeline is not affected.

## 6. Node.js 20 deprecation warning in GitHub Actions
**Problem:** The first pipeline run succeeded but showed a warning: some actions target
Node.js 20, which GitHub is phasing out, and are forced to run on Node.js 24.
**Fix:** None needed for the result; updating the actions to newer major versions removes it.

## 7. Alerts did not fire during the first test
**Problem:** The first traffic loop was stopped with Ctrl+C after a few seconds. The error rate
and latency were high only briefly, so with `for: 30s` the alerts stayed inactive or pending.
**Fix:** Sent error and slow traffic for about two minutes; `HighErrorRate` and `HighLatencyP95`
went from pending to firing.
**Lesson:** `for` and the `[1m]` rate window ignore short spikes on purpose; testing an alert
needs a sustained problem.

## 8. `promtool check config` reported a missing rules file
**Problem:** Validating `prometheus.yml` on its own failed because `/etc/prometheus/alert-rules.yml`
exists only inside the Prometheus container, where Compose mounts it.
**Fix:** Checked the rules file directly with `promtool check rules` (3 rules found); the running
Prometheus loaded both files.
**Lesson:** Paths in configuration files refer to the container's file system, not the host's.

## 9. Unexpected "Value" series in the log panel
**Problem:** The "Log lines by level" panel showed a fourth series, "Value", next to the levels.
A few start-up lines are not JSON, so Alloy could not add a `level` label to them.
**Fix:** Filtered the panel query with `level=~".+"`.
**Lesson:** A label pipeline only covers lines in the expected format; queries should not assume
every line has every label.
