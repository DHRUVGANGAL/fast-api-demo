from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product


async def create_product(
    db: AsyncSession,
    *,
    name: str,
    description: str,
    price: Decimal,
    stock: int,
    image: Optional[str],
) -> Product:
    product = Product(
        name=name,
        description=description,
        price=price,
        stock=stock,
        image=image,
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def get_all_products(db: AsyncSession) -> list[Product]:
    result = await db.execute(select(Product).order_by(Product.id))
    return list(result.scalars().all())


async def get_product_by_id(db: AsyncSession, product_id: int) -> Product | None:
    result = await db.execute(select(Product).where(Product.id == product_id))
    return result.scalars().first()


async def delete_product(db: AsyncSession, product_id: int) -> None:
    from app.core.exceptions import AppException

    product = await get_product_by_id(db, product_id)
    if product is None:
        raise AppException(status_code=404, detail=f"Product {product_id} not found.")
    await db.delete(product)
    await db.flush()

