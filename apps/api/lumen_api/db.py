"""Database access for the API: one engine per process, one connection per request.

Nothing in this file touches the environment or the network at import time.
The engine is created by the lifespan in main.py, when the server starts.
"""
import os
from collections.abc import Iterator
from typing import Annotated

import sqlalchemy as sa
from fastapi import Depends, Request


def create_engine_from_env() -> sa.Engine:
    """Create the engine (and its connection pool) from DATABASE_URL.

    Called once at startup, never at import. pool_pre_ping checks a pooled
    connection before lending it out, so a connection that Postgres closed
    (e.g. after a database restart) is replaced instead of failing the request.
    """
    return sa.create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


def get_engine(request: Request) -> sa.Engine:
    """Dependency: the engine the lifespan stored on the app.

    Tests replace this one function with app.dependency_overrides to point
    the API at the _test database; everything built on it stays the same.
    """
    return request.app.state.engine


def get_conn(engine: Annotated[sa.Engine, Depends(get_engine)]) -> Iterator[sa.Connection]:
    """Dependency: one connection, inside one transaction, for one request.

    The endpoint gets the connection. When the endpoint returns, the
    transaction commits; when it raises, the transaction rolls back.
    Either way the connection goes back to the pool.
    """
    with engine.begin() as conn:
        yield conn
