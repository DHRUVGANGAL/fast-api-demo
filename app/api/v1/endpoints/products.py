from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import DBSession
from app.auth.deps import get_current_user
from app.config.settings import settings
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.product import ProductCreateRequest, ProductListResponse, ProductResponse
from app.services import product_service
from app.services.cache_service import cache_service

router = APIRouter(prefix="/products", tags=["Products"])

CACHE_KEY_ALL_PRODUCTS = "products:all"


@router.post(
    "",
    response_model=ProductListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product (auth required)",
)
async def create_product(
    payload: ProductCreateRequest,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> ProductListResponse:
    await product_service.create_product(
        db,
        name=payload.name,
        description=payload.description,
        price=payload.price,
        stock=payload.stock,
        image=payload.image,
    )

    await cache_service.invalidate_products()

    all_products = await product_service.get_all_products(db)
    response_data = ProductListResponse(
        total=len(all_products),
        products=[ProductResponse.model_validate(p) for p in all_products],
    )
    await cache_service.set(CACHE_KEY_ALL_PRODUCTS, response_data.model_dump(mode="json"))
    return response_data


@router.get(
    "",
    response_model=ProductListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all products (auth required)",
)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def list_products(
    request: Request,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> ProductListResponse:
    cached_data = await cache_service.get(CACHE_KEY_ALL_PRODUCTS)
    if cached_data is not None:
        return ProductListResponse.model_validate(cached_data)

    all_products = await product_service.get_all_products(db)
    response_data = ProductListResponse(
        total=len(all_products),
        products=[ProductResponse.model_validate(p) for p in all_products],
    )

    await cache_service.set(CACHE_KEY_ALL_PRODUCTS, response_data.model_dump(mode="json"))
    return response_data


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a product by ID (auth required)",
)
async def delete_product(
    product_id: int,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> None:
    await product_service.delete_product(db, product_id)
    await cache_service.invalidate_products()
