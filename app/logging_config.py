"""Structured JSON logging.

Every log line is a single JSON object, so log tools such as Grafana Loki
can parse it and filter by fields like `level`, `path` or `status`.
"""
import json
import logging
import os
import sys
from datetime import datetime, timezone

# Shown in every log line so the student is visible in the log tool screenshots.
STUDENT_NAME = os.getenv("STUDENT_NAME", "unknown")
STUDENT_ID = os.getenv("STUDENT_ID", "unknown")
SERVICE_NAME = os.getenv("SERVICE_NAME", "notes-api")

# Standard attributes of a LogRecord; everything else passed via `extra=` is ours.
_RESERVED = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "service": SERVICE_NAME,
            "student_name": STUDENT_NAME,
            "student_id": STUDENT_ID,
        }
        # Copy the fields given with logger.info("...", extra={...}).
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                entry[key] = value
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())

    # Uvicorn's own access log would duplicate our request log line.
    logging.getLogger("uvicorn.access").disabled = True
