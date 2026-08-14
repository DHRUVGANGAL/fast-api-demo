from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.models.enums import OrderStatus
from app.models.order import Order
from app.models.product import Product


async def get_dashboard_stats(db: AsyncSession, user_id: uuid.UUID) -> dict[str, int]:
    # 1. Total customers created by this user
    cust_res = await db.execute(
        select(func.count())
        .select_from(Customer)
        .where(Customer.created_by_id == user_id)
    )
    total_customers = cust_res.scalar() or 0

    # 2. Total products
    prod_res = await db.execute(select(func.count()).select_from(Product))
    total_products = prod_res.scalar() or 0

    # 3. Total active orders belonging to this user (status = PENDING)
    ord_res = await db.execute(
        select(func.count())
        .select_from(Order)
        .where(
            Order.user_id == user_id,
            Order.status == OrderStatus.PENDING,
        )
    )
    total_active_orders = ord_res.scalar() or 0

    return {
        "total_customers": total_customers,
        "total_products": total_products,
        "total_active_orders": total_active_orders,
    }
