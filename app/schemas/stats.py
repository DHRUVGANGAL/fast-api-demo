from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class StatsResponse(BaseModel):
    total_customers: int
    total_products: int
    total_active_orders: int