from fastapi import APIRouter

from app.db.opensearch import client

router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/health/opensearch")
def health_opensearch():
    ok = client.ping()
    return {"status": "ok" if ok else "down"}