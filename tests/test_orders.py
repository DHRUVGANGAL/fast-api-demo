import uuid
from decimal import Decimal
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import create_access_token, hash_password
from app.models.customer import Customer
from app.models.enums import OrderStatus
from app.models.order import Order, OrderItem, OrderStatusType
from app.models.product import Product
from app.models.user import User
from app.services import customer_service, product_service


@pytest.mark.asyncio
async def test_order_lifecycle(
    client: AsyncClient, auth_headers: dict[str, str], test_user: User, db_session: AsyncSession
) -> None:
    product = await product_service.create_product(
        db_session,
        name="Gadget",
        description="Widget",
        price=Decimal("49.99"),
        stock=20,
        image=None,
    )
    customer = await customer_service.create_customer(
        db_session,
        name="Bob",
        email="bob@example.com",
        phone_number=None,
        created_by_id=test_user.id,
    )
    await db_session.commit()

    payload = {
        "customer": customer.id,
        "status": "PE",
        "item": [{"product": product.id, "quantity": 2}],
    }
    create_res = await client.post("/api/v1/orders", json=payload, headers=auth_headers)
    assert create_res.status_code == 201
    order_data = create_res.json()
    order_id = order_data["order_id"]
    assert order_data["status"] == "PENDING"
    assert len(order_data["items"]) == 1

    list_res = await client.get("/api/v1/orders", headers=auth_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1
    get_res = await client.get(f"/api/v1/orders/{order_id}", headers=auth_headers)
    assert get_res.status_code == 200
    assert get_res.json()["order_id"] == order_id

    patch_payload = {
        "status": "CO",
        "item": [{"product": product.id, "quantity": 3}],
    }
    patch_res = await client.patch(
        f"/api/v1/orders/{order_id}", json=patch_payload, headers=auth_headers
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "COMPLETED"
    assert patch_res.json()["items"][0]["quantity"] == 3

    delete_res = await client.delete(f"/api/v1/orders/{order_id}", headers=auth_headers)
    assert delete_res.status_code == 204


@pytest.mark.asyncio
async def test_order_product_not_found(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "customer": None,
        "status": "PE",
        "item": [{"product": 99999, "quantity": 1}],
    }
    res = await client.post("/api/v1/orders", json=payload, headers=auth_headers)
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_order_forbidden_access(
    client: AsyncClient, auth_headers: dict[str, str], db_session: AsyncSession
) -> None:

    other_user = User(
        email="other@example.com",
        first_name="Other",
        last_name="User",
        hashed_password=hash_password("Pass123!"),
        is_active=True,
    )
    db_session.add(other_user)
    await db_session.commit()
    await db_session.refresh(other_user)

    other_order = Order(user_id=other_user.id, status=OrderStatus.PENDING)
    db_session.add(other_order)
    await db_session.commit()
    await db_session.refresh(other_order)

    res = await client.get(f"/api/v1/orders/{other_order.order_id}", headers=auth_headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_order_model_methods() -> None:
    product = Product(id=1, name="Item", price=Decimal("10.00"), stock=5)
    item = OrderItem(id=1, product_id=1, quantity=3)
    item.product = product

    assert item.subtotal == Decimal("30.00")
    assert "OrderItem" in repr(item)

    order = Order(order_id=uuid.uuid4(), user_id=uuid.uuid4(), status=OrderStatus.PENDING)
    order.items = [item]
    assert order.total_price == Decimal("30.00")
    assert "Order order_id=" in repr(order)


def test_order_status_type_converter() -> None:
    st = OrderStatusType()
    assert st.process_bind_param(OrderStatus.COMPLETED, None) == "CO"
    assert st.process_bind_param("CANCELLED", None) == "CA"
    assert st.process_bind_param(None, None) is None

    assert st.process_result_value("CO", None) == OrderStatus.COMPLETED
    assert st.process_result_value(None, None) is None
