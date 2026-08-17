import pytest
from httpx import AsyncClient

from app.services.cache_service import ValkeyCacheService, cache_service


@pytest.mark.asyncio
async def test_cache_service_operations() -> None:
    svc = ValkeyCacheService()
    await svc.connect()
    if svc.redis_client is not None:
        test_key = "test:unit_key"
        test_val = {"message": "hello", "count": 42}
        assert await svc.set(test_key, test_val, ttl=10) is True

        fetched = await svc.get(test_key)
        assert fetched == test_val

        assert await svc.delete(test_key) is True
        assert await svc.get(test_key) is None
        await svc.set("test:pat:1", {"a": 1})
        await svc.set("test:pat:2", {"b": 2})
        deleted = await svc.delete_pattern("test:pat:*")
        assert deleted == 2
        assert await svc.get("test:pat:1") is None

    await svc.disconnect()


@pytest.mark.asyncio
async def test_product_caching_and_invalidation(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    await cache_service.invalidate_products()

    res1 = await client.get("/api/v1/products", headers=auth_headers)
    assert res1.status_code == 200
    initial_total = res1.json()["total"]
    cached_val = await cache_service.get("products:all")
    if cache_service.redis_client is not None:
        assert cached_val is not None
        assert cached_val["total"] == initial_total

    payload = {
        "name": "Cached Keyboard",
        "description": "Mechanical keyboard",
        "price": 149.99,
        "stock": 15,
        "image": None,
    }
    create_res = await client.post("/api/v1/products", json=payload, headers=auth_headers)
    assert create_res.status_code == 201
    created_total = create_res.json()["total"]
    assert created_total == initial_total + 1

    res2 = await client.get("/api/v1/products", headers=auth_headers)
    assert res2.status_code == 200
    assert res2.json()["total"] == created_total
    created_id = create_res.json()["products"][-1]["id"]
    del_res = await client.delete(f"/api/v1/products/{created_id}", headers=auth_headers)
    assert del_res.status_code == 204

    res3 = await client.get("/api/v1/products", headers=auth_headers)
    assert res3.status_code == 200
    assert res3.json()["total"] == initial_total


@pytest.mark.asyncio
async def test_customer_caching_and_invalidation(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    await cache_service.invalidate_customers()

    res1 = await client.get("/api/v1/customers", headers=auth_headers)
    assert res1.status_code == 200
    initial_total = res1.json()["total"]
    payload = {
        "name": "Cached User",
        "email": "cached.user@example.com",
        "phone_number": "+9876543210",
    }
    create_res = await client.post("/api/v1/customers", json=payload, headers=auth_headers)
    assert create_res.status_code == 201
    created_total = create_res.json()["total"]
    assert created_total == initial_total + 1

    res2 = await client.get("/api/v1/customers", headers=auth_headers)
    assert res2.status_code == 200
    assert res2.json()["total"] == created_total
    created_id = create_res.json()["customers"][-1]["id"]
    del_res = await client.delete(f"/api/v1/customers/{created_id}", headers=auth_headers)
    assert del_res.status_code == 204

    res3 = await client.get("/api/v1/customers", headers=auth_headers)
    assert res3.status_code == 200
    assert res3.json()["total"] == initial_total
