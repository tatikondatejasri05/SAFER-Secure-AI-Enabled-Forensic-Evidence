"""SAFER – FastAPI application entry-point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from minio import Minio

from config import settings
from database import init_db
import models  # noqa: F401  # ensure all ORM models are registered

logger = logging.getLogger(__name__)


# ── Lifespan ───────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup / shutdown lifecycle hook."""
    # ── Startup ────────────────────────────────────────────────────────
    logger.info("Initialising database …")
    await init_db()

    logger.info("Ensuring MinIO bucket exists …")
    try:
        from services.minio_client import ensure_bucket_exists
        ensure_bucket_exists(settings.MINIO_BUCKET)
    except Exception as exc:
        logger.warning("MinIO initialisation skipped: %s", exc)

    yield  # ── Application runs here ──

    # ── Shutdown ───────────────────────────────────────────────────────
    logger.info("Shutting down SAFER API …")


# ── Application ────────────────────────────────────────────────────────
app = FastAPI(
    title="SAFER – Secure AI-Enabled Forensic Evidence Repository",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS (permissive for development) ─────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────
from routers.auth import router as auth_router  # noqa: E402
from routers.cases import router as cases_router  # noqa: E402
from routers.evidence import router as evidence_router  # noqa: E402
from routers.ai_routes import router as ai_router  # noqa: E402
from routers.search import router as search_router  # noqa: E402
from routers.ledger import router as ledger_router  # noqa: E402
from routers.custody import router as custody_router  # noqa: E402
from routers.analytics import router as analytics_router  # noqa: E402
from routers.audit import router as audit_router  # noqa: E402

app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(cases_router, prefix="/api/cases", tags=["Cases"])
app.include_router(evidence_router, prefix="/api/evidence", tags=["Evidence"])
app.include_router(ai_router, prefix="/api/ai", tags=["AI"])
app.include_router(search_router, prefix="/api/search", tags=["Search"])
app.include_router(ledger_router, prefix="/api/ledger", tags=["Ledger"])
app.include_router(custody_router, prefix="/api/custody", tags=["Custody"])
app.include_router(analytics_router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(audit_router, prefix="/api/audit", tags=["Audit"])


# ── Root & Health ──────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"message": "SAFER API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "safer-api", "version": "1.0.0"}
