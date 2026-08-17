from __future__ import annotations

import logging
from decimal import Decimal
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.services.cloudinary_service import delete_image

logger = logging.getLogger(__name__)


async def create_product(
    db: AsyncSession,
    *,
    name: str,
    description: str,
    price: Decimal,
    stock: int,
    image: Optional[str] = None,
    image_public_id: Optional[str] = None,
) -> Product:
    product = Product(
        name=name,
        description=description,
        price=price,
        stock=stock,
        image=image,
        image_public_id=image_public_id,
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

    if product.image_public_id:
        try:
            await delete_image(product.image_public_id)
        except Exception as e:
            logger.warning("Failed to delete Cloudinary asset for product %d: %s", product_id, e)

    await db.delete(product)
    await db.flush()
