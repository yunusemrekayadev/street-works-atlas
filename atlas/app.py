"""FastAPI entry point for the read-only roadworks demo."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import psycopg
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from .domain import AtlasQuery, AtlasResult
from .repository import read_atlas

logger = logging.getLogger(__name__)
DIST = Path(__file__).resolve().parents[1] / "dist"


@asynccontextmanager
async def lifespan(application: FastAPI):
    async with AsyncConnectionPool(
        min_size=1, max_size=8, timeout=4, open=False,
        kwargs={"options": "-c default_transaction_read_only=on -c statement_timeout=5000"},
    ) as pool:
        await pool.wait(timeout=15)
        application.state.pool = pool
        yield


app = FastAPI(title="Street Works Atlas", version="1.0.0", lifespan=lifespan)


@app.exception_handler(PoolTimeout)
@app.exception_handler(psycopg.OperationalError)
@app.exception_handler(psycopg.errors.QueryCanceled)
async def database_unavailable(request: Request, error: Exception) -> JSONResponse:
    logger.warning("Database unavailable for %s: %s", request.url.path, type(error).__name__)
    return JSONResponse(status_code=503, content={"detail": "The atlas is temporarily unavailable."})


@app.get("/api/health")
async def health(request: Request) -> dict[str, str]:
    async with request.app.state.pool.connection() as connection:
        await connection.execute("SELECT id FROM street_work LIMIT 1")
    return {"status": "ok"}


@app.get("/api/atlas", response_model=AtlasResult)
async def atlas(request: Request, query: Annotated[AtlasQuery, Query()]) -> AtlasResult:
    return await read_atlas(request.app.state.pool, query)


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
