from contextlib import asynccontextmanager

from cantelcox_common.errors import register_exception_handlers
from cantelcox_common.logging_config import setup_logging
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.routes import router
from app.infrastructure.database import init_db_and_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging("catalog")
    init_db_and_seed()
    yield


app = FastAPI(title="CanTelcoX — Catalog", version="1.0.0", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "UP", "service": "catalog"}


Instrumentator().instrument(app).expose(app, endpoint="/metrics")
