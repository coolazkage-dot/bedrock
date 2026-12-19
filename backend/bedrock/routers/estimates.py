"""Conceptual cost estimate endpoint (public)."""
from fastapi import APIRouter

from ..estimate import estimate
from ..schemas import EstimateIn

router = APIRouter(tags=["estimate"])


@router.post("/estimate")
def estimate_route(body: EstimateIn):
    return estimate(body)
