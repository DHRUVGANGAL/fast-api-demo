import pytest
from decimal import Decimal
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import OrderStatus
from app.models.user import User
from app.services import customer_service, order_service, product_service


@pytest.mark.asyncio
async def test_get_stats_unauthorized(client: AsyncClient) -> None:
    res = await client.get("/api/v1/stats")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_get_stats_success(
    client: AsyncClient, auth_headers: dict[str, str], test_user: User, db_session: AsyncSession
) -> None:
    product = await product_service.create_product(
        db_session,
        name="Stat Product",
        description="Desc",
        price=Decimal("19.99"),
        stock=10,
        image=None,
    )
    customer = await customer_service.create_customer(
        db_session,
        name="Stat Customer",
        email="stat@example.com",
        phone_number=None,
        created_by_id=test_user.id,
    )
    await db_session.commit()

    await order_service.create_order(
        db_session,
        user_id=test_user.id,
        customer_id=customer.id,
        status=OrderStatus.PENDING,
        items=[{"product_id": product.id, "quantity": 1}],
    )
    await db_session.commit()

    res = await client.get("/api/v1/stats", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_customers"] == 1
    assert data["total_products"] == 1
    assert data["total_active_orders"] == 1
