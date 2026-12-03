# Small official Python image (Debian slim): fewer packages, smaller attack surface.
FROM python:3.13-slim

# No .pyc files, and print logs immediately instead of buffering them.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first: this layer is cached and only rebuilt
# when requirements.txt changes, not on every code change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Then copy the application code. Root owns it; everyone may read it
# (the files keep their host permissions, which may be owner-only).
COPY app/ ./app/
RUN chmod -R a+rX /app/app

# Do not run as root inside the container: appuser can read the code but not change it.
RUN useradd --create-home --uid 10001 appuser
USER appuser

# Version shown by /health; the CI pipeline passes the git commit here.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

EXPOSE 8000

# Docker checks /health every 15 s and marks the container unhealthy if it fails.
# The slim image has no curl, so Python's standard library does the request.
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health', timeout=2).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
