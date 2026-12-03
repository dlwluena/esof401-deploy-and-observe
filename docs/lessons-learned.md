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
