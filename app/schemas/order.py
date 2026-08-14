from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import OrderStatus


def _normalize_status(v: Any) -> Any:
    if isinstance(v, str):
        mapping = {
            "PE": OrderStatus.PENDING,
            "CO": OrderStatus.COMPLETED,
            "CA": OrderStatus.CANCELLED,
            "PENDING": OrderStatus.PENDING,
            "COMPLETED": OrderStatus.COMPLETED,
            "CANCELLED": OrderStatus.CANCELLED,
        }
        v_upper = v.upper().strip()
        if v_upper in mapping:
            return mapping[v_upper]
    return v


class OrderItemRequest(BaseModel):
    product: int = Field(..., description="Product ID")
    quantity: int = Field(..., ge=1)


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderCreateRequest(BaseModel):
    customer: Optional[int] = Field(default=None, description="Customer ID (optional)")
    status: OrderStatus = OrderStatus.PENDING
    item: list[OrderItemRequest] = Field(..., min_length=1)

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: Any) -> Any:
        return _normalize_status(v)


class OrderUpdateRequest(BaseModel):
    customer: Optional[int] = None
    status: Optional[OrderStatus] = None
    item: Optional[list[OrderItemRequest]] = Field(default=None, min_length=1)

    @field_validator("status", mode="before")
    @classmethod
    def validate_status(cls, v: Any) -> Any:
        return _normalize_status(v)



class OrderResponse(BaseModel):
    order_id: uuid.UUID
    user_id: uuid.UUID
    customer_id: Optional[int]
    status: OrderStatus
    total_price: Decimal
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    total: int
    orders: list[OrderResponse]
