from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

http_requests_total = Counter(
    "vidom_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status_code"],
)

http_request_duration_seconds = Histogram(
    "vidom_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.01, 0.05, 0.1, 0.3, 0.5, 1, 2, 5, 10),
)

jobs_processed_total = Counter(
    "vidom_jobs_processed_total",
    "Total processed jobs by terminal status",
    ["status"],
)

job_processing_duration_seconds = Histogram(
    "vidom_job_processing_duration_seconds",
    "Video job processing duration in seconds",
    buckets=(1, 5, 10, 30, 60, 120, 300, 600, 1200),
)


def metrics_response() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
