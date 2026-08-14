from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.deps import DBSession
from app.auth.deps import get_current_user
from app.models.user import User
from app.schemas.stats import StatsResponse
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["Stats"])


@router.get(
    "",
    response_model=StatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get dashboard statistics for the authenticated user",
)
async def get_stats(
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> StatsResponse:
    stats = await stats_service.get_dashboard_stats(db, user_id=current_user.id)
    return StatsResponse(**stats)
