"""Prometheus metrics exposed on /metrics."""
from prometheus_client import Counter, Gauge, Histogram

# How many requests, split by method, route and status code.
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status"],
)

# How long requests take; buckets are in seconds.
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

# A business metric: how many notes are stored right now.
NOTES_STORED = Gauge("notes_stored", "Number of notes currently stored")
