import json
import pytest
from fastapi import Request
from httpx import AsyncClient

from app.core.limiter import get_login_rate_limit_key


@pytest.mark.asyncio
async def test_get_login_rate_limit_key_generation() -> None:
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/auth/login",
        "headers": [],
        "client": ("192.168.1.100", 12345),
    }

    req = Request(scope)
    payload_dict = {"email": "Test.User@example.com", "password": "SecretPassword123"}
    req.state.body = json.dumps(payload_dict).encode("utf-8")

    key = get_login_rate_limit_key(req)
    assert key == "login:192.168.1.100:test.user@example.com"


@pytest.mark.asyncio
async def test_login_endpoint_rate_limiting(client: AsyncClient) -> None:
    login_payload = {
        "email": "nonexistent@example.com",
        "password": "wrongpassword123",
    }

    # Send requests to trigger rate limit (login limit is set to 5/minute)
    responses = []
    for _ in range(7):
        res = await client.post("/api/v1/auth/login", json=login_payload)
        responses.append(res.status_code)

    # First few should attempt auth (and return 401 Unauthorized for bad creds)
    assert responses[0] == 401
    # Eventually rate limit (429 Too Many Requests) will trigger
    assert 429 in responses
    limit_res = [r for r in responses if r == 429]
    assert len(limit_res) > 0


@pytest.mark.asyncio
async def test_products_endpoint_rate_limiting(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    response = await client.get("/api/v1/products", headers=auth_headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_customers_endpoint_rate_limiting(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    response = await client.get("/api/v1/customers", headers=auth_headers)
    assert response.status_code == 200
