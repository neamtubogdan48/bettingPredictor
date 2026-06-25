from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address
from src.api.security import validate_api_key
from src.api.dependencies import get_db
from src.api.match_service import get_match_analysis_data, get_schedule_by_date
from src.api.schemas import MatchAnalysisResponse


router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


# API Endpoints
@router.get("/fixtures/{fixture_id}/analysis", response_model=MatchAnalysisResponse)
@limiter.limit("10/minute")
def match_analysis(
    fixture_id: int,
    request: Request,
    db: Session = Depends(get_db),
    api_key: str = Depends(validate_api_key),
):
    return get_match_analysis_data(fixture_id, db)


@router.get("/schedule")
@limiter.limit("20/minute")
def schedule(
    request: Request,
    target_date: Optional[date] = Query(None),
    db: Session = Depends(get_db),
    api_key: str = Depends(validate_api_key),
):
    if target_date is None:
        target_date = date.today()
    return get_schedule_by_date(target_date, db)
