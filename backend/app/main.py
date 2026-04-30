from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.documents import router as documents_router
from app.config import settings
from app.infrastructure.persistence.db import init_db
from app.logging import get_logger, setup_logging

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    init_db()
    log.info("startup: db initialised at %s", settings.db_path)
    yield


app = FastAPI(title="bob — contract extractor", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router, prefix="/api/v1")


@app.get("/healthz")
async def healthz() -> dict:
    lm_ok = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            r = await http.get(f"{settings.lm_studio_url.rstrip('/')}/v1/models")
            lm_ok = r.status_code == 200
    except Exception:
        lm_ok = False
    return {"status": "ok", "lm_studio": lm_ok, "model": settings.lm_studio_model}
