"""The FastAPI application. uvicorn (`lumen_api.main:app`) and the tests import `app` from here."""
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

import sqlalchemy as sa
from fastapi import Depends, FastAPI

from lumen_api.db import create_engine_from_env, get_conn


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Runs once when the server starts (before yield) and once when it stops (a
fter yield)."""
    app.state.engine = create_engine_from_env()
    yield
    app.state.engine.dispose()  # close every pooled connection


app = FastAPI(title="Lumen API", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check: answers without touching the database."""
    return {"status": "ok"}


@app.get("/ready")
def ready(conn: Annotated[sa.Connection, Depends(get_conn)]) -> dict[str, str]:
    """Readiness check: answers only if the database answers too."""
    conn.execute(sa.text("SELECT 1"))
    return {"status": "ready"}