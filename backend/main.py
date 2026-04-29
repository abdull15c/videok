from fastapi import FastAPI
from redis import Redis
from sqlalchemy import text
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.api.routes import router
from backend.core.config import get_settings
from backend.core.logging import setup_logging
from backend.core.metrics import metrics_response
from backend.db.session import SessionLocal
from backend.middleware.metrics import MetricsMiddleware
from backend.middleware.request_id import RequestIDMiddleware

settings = get_settings()
setup_logging()
app = FastAPI(title=settings.app_name)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts_list)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(router, prefix=settings.api_prefix)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict:
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    finally:
        db.close()
    Redis.from_url(settings.redis_url).ping()
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return metrics_response()

