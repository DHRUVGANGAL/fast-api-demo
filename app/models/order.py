from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, String, Uuid
from sqlalchemy.types import TypeDecorator
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import OrderStatus
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.product import Product
    from app.models.customer import Customer


class OrderStatusType(TypeDecorator):
    impl = String(2)
    cache_ok = True

    _TO_DB = {
        OrderStatus.PENDING: "PE",
        OrderStatus.COMPLETED: "CO",
        OrderStatus.CANCELLED: "CA",
        "PENDING": "PE",
        "COMPLETED": "CO",
        "CANCELLED": "CA",
        "PE": "PE",
        "CO": "CO",
        "CA": "CA",
    }

    _FROM_DB = {
        "PE": OrderStatus.PENDING,
        "CO": OrderStatus.COMPLETED,
        "CA": OrderStatus.CANCELLED,
    }

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, OrderStatus):
            return self._TO_DB.get(value, "PE")
        return self._TO_DB.get(str(value).upper(), str(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return self._FROM_DB.get(value, value)


class Order(TimestampMixin, Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PE', 'CO', 'CA')",
            name="ck_orders_status",
        ),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        insert_default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    customer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    status: Mapped[OrderStatus] = mapped_column(
        OrderStatusType(),
        nullable=False,
        default=OrderStatus.PENDING,
        server_default="PE",
    )

    user: Mapped["User"] = relationship(
        "User",
        back_populates="orders",
        lazy="selectin",
    )

    customer: Mapped[Optional["Customer"]] = relationship(
        "Customer",
        back_populates="orders",
        lazy="selectin",
    )

    items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def total_price(self) -> Decimal:
        return sum((item.subtotal for item in self.items), Decimal("0.00"))

    def __repr__(self) -> str:
        return (
            f"<Order order_id={self.order_id} "
            f"user_id={self.user_id} status={self.status!r}>"
        )

class OrderItem(TimestampMixin, Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.order_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    quantity: Mapped[int] = mapped_column(nullable=False, default=1)

    order: Mapped["Order"] = relationship(
        "Order",
        back_populates="items",
        lazy="selectin",
    )
    product: Mapped["Product"] = relationship(
        "Product",
        back_populates="order_items",
        lazy="selectin",
    )

    @property
    def subtotal(self) -> Decimal:
        return self.product.price * self.quantity

    def __repr__(self) -> str:
        return (
            f"<OrderItem id={self.id} "
            f"order_id={self.order_id} "
            f"product_id={self.product_id} qty={self.quantity}>"
        )
