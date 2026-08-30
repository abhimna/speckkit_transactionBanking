"""HTTP routes. The summary endpoint's real logic lands with User Story 1 (T043); the route and
its auth dependency are foundational infrastructure."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from transaction_summary.api.dependencies import get_current_verifier, require_auth
from transaction_summary.domain.categories import Category
from transaction_summary.schemas.requests import RawSummaryRequest
from transaction_summary.schemas.responses import SummaryResponse

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready() -> dict[str, str]:
    if not get_current_verifier().configured:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="not ready")
    return {"status": "ready"}


@router.get("/v1/categories")
async def list_categories() -> dict[str, list[dict[str, str]]]:
    return {"categories": [{"name": c.value, "kind": c.kind.value} for c in Category]}


@router.post("/v1/summaries/monthly", response_model=SummaryResponse, dependencies=[Depends(require_auth)])
async def create_monthly_summary(raw: RawSummaryRequest) -> SummaryResponse:
    from transaction_summary.api.summary_handler import handle_summary_request

    return handle_summary_request(raw)
