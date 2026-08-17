import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.auth.deps import get_current_user
from app.auth.service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User


@pytest.mark.asyncio
async def test_auth_service_hashing_and_tokens() -> None:
    password = "SecretPassword123!"
    hashed = hash_password(password)
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

    user_id = str(uuid.uuid4())
    token = create_access_token(subject=user_id)
    assert token is not None

    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == user_id

    assert decode_access_token("invalid.jwt.token") is None


@pytest.mark.asyncio
async def test_signup_success(client: AsyncClient) -> None:
    payload = {
        "email": "newuser@example.com",
        "first_name": "New",
        "last_name": "User",
        "password": "SecurePassword123!",
    }
    response = await client.post("/api/v1/auth/signup", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["message"] == "Account created successfully."
    assert data["user"]["email"] == "newuser@example.com"


@pytest.mark.asyncio
async def test_signup_duplicate_email(client: AsyncClient, test_user: User) -> None:
    payload = {
        "email": test_user.email,
        "first_name": "Duplicate",
        "last_name": "User",
        "password": "SecurePassword123!",
    }
    response = await client.post("/api/v1/auth/signup", json=payload)
    assert response.status_code in (400, 409)


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, test_user: User) -> None:
    payload = {
        "email": test_user.email,
        "password": "TestPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == test_user.email


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient, test_user: User) -> None:
    payload = {
        "email": test_user.email,
        "password": "WrongPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_dep_success(db_session: AsyncSession, test_user: User) -> None:
    token = create_access_token(subject=str(test_user.id))
    user = await get_current_user(token=token, db=db_session)
    assert user.id == test_user.id


@pytest.mark.asyncio
async def test_get_current_user_dep_invalid_token(db_session: AsyncSession) -> None:
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="invalid_token", db=db_session)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_dep_user_not_found(db_session: AsyncSession) -> None:
    random_uuid = str(uuid.uuid4())
    token = create_access_token(subject=random_uuid)
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token=token, db=db_session)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_dep_invalid_uuid(db_session: AsyncSession) -> None:
    token = create_access_token(subject="not-a-uuid")
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token=token, db=db_session)
    assert exc_info.value.status_code == 401
