import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from backend.core.metrics import http_request_duration_seconds, http_requests_total


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start

        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        method = request.method
        status_code = str(response.status_code)
        http_requests_total.labels(method=method, path=path, status_code=status_code).inc()
        http_request_duration_seconds.labels(method=method, path=path).observe(elapsed)
        return response
