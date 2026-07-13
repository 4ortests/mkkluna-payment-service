from __future__ import annotations

from fastapi import FastAPI

from app.api.v1.payments import router as payments_router
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(title="Payment Processing Service", version="1.0.0")
app.include_router(payments_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
