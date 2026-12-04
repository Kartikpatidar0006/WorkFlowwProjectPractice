import logging

import httpx
from fastapi import FastAPI, HTTPException

from app.database import SUPABASE_KEY, SUPABASE_URL

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title="Task Manager API")


@app.get("/health")
def health():
    try:
        r = httpx.get(
            f"{SUPABASE_URL}/auth/v1/health",
            headers={"apikey": SUPABASE_KEY},
            timeout=5,
        )
        r.raise_for_status()
        return {"status": "ok"}
    except httpx.HTTPError:
        logger.exception("Health check failed")
        raise HTTPException(status_code=503, detail="Database unreachable")