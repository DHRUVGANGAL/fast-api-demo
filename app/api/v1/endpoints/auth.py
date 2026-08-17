from __future__ import annotations

from fastapi import APIRouter, Request, status

from app.api.deps import DBSession
from app.auth import service as auth_service
from app.config.settings import settings
from app.core.limiter import get_login_rate_limit_key, limiter
from app.schemas.auth import LoginRequest, SignUpRequest, SignUpResponse, TokenResponse
from app.schemas.user import UserResponse
from app.services import auth_service as login_service, user_service

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/signup",
    response_model=SignUpResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def signup(payload: SignUpRequest, db: DBSession) -> SignUpResponse:
    user = await user_service.create_user(
        db,
        email=payload.email,
        first_name=payload.first_name,
        last_name=payload.last_name,
        plain_password=payload.password,
    )
    return SignUpResponse(
        message="Account created successfully.",
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate and obtain an access token",
)
@limiter.limit(settings.RATE_LIMIT_LOGIN, key_func=get_login_rate_limit_key)
async def login(
    request: Request,
    payload: LoginRequest,
    db: DBSession,
) -> TokenResponse:
    user = await login_service.authenticate_user(
        db=db,
        email=payload.email,
        password=payload.password,
    )

    access_token = auth_service.create_access_token(subject=str(user.id))

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )
