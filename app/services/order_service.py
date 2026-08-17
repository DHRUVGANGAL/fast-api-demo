from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.models.customer import Customer
from app.models.enums import OrderStatus
from app.models.order import Order, OrderItem
from app.models.product import Product


async def _get_product_or_404(db: AsyncSession, product_id: int) -> Product:
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalars().first()
    if product is None:
        raise AppException(status_code=404, detail=f"Product {product_id} not found.")
    return product


async def _get_customer_or_404(db: AsyncSession, customer_id: int) -> Customer:
    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    customer = result.scalars().first()
    if customer is None:
        raise AppException(status_code=404, detail=f"Customer {customer_id} not found.")
    return customer


async def _get_order_or_404(db: AsyncSession, order_id: uuid.UUID) -> Order:
    result = await db.execute(
        select(Order)
        .where(Order.order_id == order_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product),
            selectinload(Order.customer),
        )
    )
    order = result.scalars().first()
    if order is None:
        raise AppException(status_code=404, detail=f"Order {order_id} not found.")
    return order


async def create_order(
    db: AsyncSession,
    *,
    user_id: uuid.UUID,
    customer_id: Optional[int],
    status: OrderStatus,
    items: list[dict],
) -> Order:
    if customer_id is not None:
        await _get_customer_or_404(db, customer_id)

    order = Order(
        user_id=user_id,
        customer_id=customer_id,
        status=status,
    )
    db.add(order)
    await db.flush()

    for item in items:
        await _get_product_or_404(db, item["product_id"])
        order_item = OrderItem(
            order_id=order.order_id,
            product_id=item["product_id"],
            quantity=item["quantity"],
        )
        db.add(order_item)

    await db.flush()
    return await _get_order_or_404(db, order.order_id)


async def get_all_orders(db: AsyncSession, user_id: uuid.UUID) -> list[Order]:
    result = await db.execute(
        select(Order)
        .where(Order.user_id == user_id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.product),
            selectinload(Order.customer),
        )
        .order_by(Order.created_at.desc())
    )
    return list(result.scalars().all())


async def get_order_by_id(
    db: AsyncSession,
    order_id: uuid.UUID,
    user_id: uuid.UUID,
) -> Order:
    order = await _get_order_or_404(db, order_id)
    if order.user_id != user_id:
        raise AppException(status_code=403, detail="You do not have access to this order.")
    return order


async def update_order(
    db: AsyncSession,
    order_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    customer_id: Optional[int] = None,
    status: Optional[OrderStatus] = None,
    items: Optional[list[dict]] = None,
) -> Order:
    order = await _get_order_or_404(db, order_id)
    if order.user_id != user_id:
        raise AppException(status_code=403, detail="You do not have access to this order.")

    if customer_id is not None:
        await _get_customer_or_404(db, customer_id)
        order.customer_id = customer_id

    if status is not None:
        order.status = status

    if items is not None:
        for existing in list(order.items):
            await db.delete(existing)
        order.items.clear()
        await db.flush()

        for item in items:
            await _get_product_or_404(db, item["product_id"])
            order_item = OrderItem(
                order_id=order.order_id,
                product_id=item["product_id"],
                quantity=item["quantity"],
            )
            db.add(order_item)

    await db.flush()
    db.expire(order, ["items"])

    return await _get_order_or_404(db, order_id)


async def delete_order(
    db: AsyncSession,
    order_id: uuid.UUID,
    user_id: uuid.UUID,
) -> None:
    order = await _get_order_or_404(db, order_id)
    if order.user_id != user_id:
        raise AppException(status_code=403, detail="You do not have access to this order.")
    await db.delete(order)
    await db.flush()

