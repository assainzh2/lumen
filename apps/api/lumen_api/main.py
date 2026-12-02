"""The FastAPI application. uvicorn (`lumen_api.main:app`) and the tests import `app` from here."""
from fastapi import FastAPI

app = FastAPI(title="Lumen API")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check: answers without touching the database."""
    return {"status": "ok"}
