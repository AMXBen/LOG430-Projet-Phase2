"""Point d'entrée FastAPI — customer-identity."""

from contextlib import asynccontextmanager

from cantelcox_common.audit import AuditLogger
from cantelcox_common.errors import register_exception_handlers
from cantelcox_common.logging_config import setup_logging
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.compliance_routes import router as compliance_router
from app.api.routes import router
from app.infrastructure.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging("customer-identity")
    init_db()
    audit = AuditLogger()
    app.state.audit_ok = audit.health_check()
    yield


app = FastAPI(
    title="CanTelcoX — Customer Identity",
    description="UC-01 Inscription KYC · UC-02 Authentification MFA",
    version="1.0.0",
    lifespan=lifespan,
)
register_exception_handlers(app)
app.include_router(router)
app.include_router(compliance_router)


@app.get("/health")
def health():
    return {"status": "UP", "service": "customer-identity"}


Instrumentator().instrument(app).expose(app, endpoint="/metrics")
