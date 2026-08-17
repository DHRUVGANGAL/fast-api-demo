import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.models.user import User
from app.services import customer_service


@pytest.mark.asyncio
async def test_list_customers_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/v1/customers")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_and_list_customers(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "name": "Jane Doe",
        "email": "jane.doe@example.com",
        "phone_number": "+1234567890",
    }
    create_res = await client.post("/api/v1/customers", json=payload, headers=auth_headers)
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["total"] == 1
    assert data["customers"][0]["email"] == "jane.doe@example.com"

    list_res = await client.get("/api/v1/customers", headers=auth_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1


@pytest.mark.asyncio
async def test_create_customer_duplicate_email(
    client: AsyncClient, auth_headers: dict[str, str], test_user: User, db_session: AsyncSession
) -> None:
    await customer_service.create_customer(
        db_session,
        name="Existing",
        email="existing@example.com",
        phone_number=None,
        created_by_id=test_user.id,
    )
    await db_session.commit()

    payload = {
        "name": "Another",
        "email": "existing@example.com",
        "phone_number": None,
    }
    res = await client.post("/api/v1/customers", json=payload, headers=auth_headers)
    assert res.status_code == 409


@pytest.mark.asyncio
async def test_delete_customer_success(
    client: AsyncClient, auth_headers: dict[str, str], test_user: User, db_session: AsyncSession
) -> None:
    customer = await customer_service.create_customer(
        db_session,
        name="To Delete",
        email="todelete@example.com",
        phone_number=None,
        created_by_id=test_user.id,
    )
    await db_session.commit()

    delete_res = await client.delete(f"/api/v1/customers/{customer.id}", headers=auth_headers)
    assert delete_res.status_code == 204

    found = await customer_service.get_customer_by_id(db_session, customer.id)
    assert found is None


@pytest.mark.asyncio
async def test_delete_customer_not_found(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.delete("/api/v1/customers/99999", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_customer_repr() -> None:
    c = Customer(id=10, name="Alice", email="alice@example.com")
    assert repr(c) == "<Customer id=10 name='Alice' email='alice@example.com'>"
