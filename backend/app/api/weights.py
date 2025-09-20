from fastapi import APIRouter
from typing import Dict, Optional
from ..services.pipeline import scoring_service

router = APIRouter(prefix="/api/scoring", tags=["scoring"])

@router.get("/weights")
def get_weights() -> Dict[str, float]:
    return scoring_service.get_weights()

@router.post("/weights")
def set_weights(weights: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    if not isinstance(weights, dict):
        return scoring_service.get_weights()
    scoring_service.set_weights(weights)
    return scoring_service.get_weights()

@router.post("/weights/reset")
def reset_weights() -> Dict[str, float]:
    scoring_service.reset_weights()
    return scoring_service.get_weights()
