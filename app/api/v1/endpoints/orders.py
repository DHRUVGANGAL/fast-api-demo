from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status

from app.api.deps import DBSession
from app.auth.deps import get_current_user
from app.models.user import User
from app.schemas.order import (
    OrderCreateRequest,
    OrderListResponse,
    OrderResponse,
    OrderUpdateRequest,
)
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["Orders"])



@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an order (auth required)",
)
async def create_order(
    payload: OrderCreateRequest,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> OrderResponse:

    items = [{"product_id": i.product, "quantity": i.quantity} for i in payload.item]

    order = await order_service.create_order(
        db,
        user_id=current_user.id,
        customer_id=payload.customer,
        status=payload.status,
        items=items,
    )
    return OrderResponse.model_validate(order)



@router.get(
    "",
    response_model=OrderListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all orders (auth required)",
)
async def list_orders(
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> OrderListResponse:
    orders = await order_service.get_all_orders(db, user_id=current_user.id)
    return OrderListResponse(
        total=len(orders),
        orders=[OrderResponse.model_validate(o) for o in orders],
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single order (auth required)",
)
async def get_order(
    order_id: uuid.UUID,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> OrderResponse:
    order = await order_service.get_order_by_id(db, order_id, user_id=current_user.id)
    return OrderResponse.model_validate(order)


@router.patch(
    "/{order_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update an order (auth required)",
)
async def update_order(
    order_id: uuid.UUID,
    payload: OrderUpdateRequest,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> OrderResponse:

    items = None
    if payload.item is not None:
        items = [{"product_id": i.product, "quantity": i.quantity} for i in payload.item]

    order = await order_service.update_order(
        db,
        order_id,
        user_id=current_user.id,
        customer_id=payload.customer,
        status=payload.status,
        items=items,
    )
    return OrderResponse.model_validate(order)


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an order by ID (auth required)",
)
async def delete_order(
    order_id: uuid.UUID,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> None:
    await order_service.delete_order(db, order_id, user_id=current_user.id)

