from contextlib import asynccontextmanager

from cantelcox_common.errors import register_exception_handlers
from cantelcox_common.logging_config import setup_logging
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.routes import router
from app.infrastructure.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging("usage-billing")
    init_db()
    yield


app = FastAPI(title="CanTelcoX — Usage & Billing", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "UP", "service": "usage-billing"}


Instrumentator().instrument(app).expose(app, endpoint="/metrics")
