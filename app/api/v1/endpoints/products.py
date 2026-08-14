from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.deps import DBSession
from app.auth.deps import get_current_user
from app.models.user import User
from app.schemas.product import ProductCreateRequest, ProductListResponse, ProductResponse
from app.services import product_service

router = APIRouter(prefix="/products", tags=["Products"])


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

    all_products = await product_service.get_all_products(db)

    return ProductListResponse(
        total=len(all_products),
        products=[ProductResponse.model_validate(p) for p in all_products],
    )


@router.get(
    "",
    response_model=ProductListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all products (auth required)",
)
async def list_products(
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> ProductListResponse:
    all_products = await product_service.get_all_products(db)
    return ProductListResponse(
        total=len(all_products),
        products=[ProductResponse.model_validate(p) for p in all_products],
    )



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

