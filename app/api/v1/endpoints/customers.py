from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import DBSession
from app.auth.deps import get_current_user
from app.config.settings import settings
from app.core.limiter import limiter
from app.models.user import User
from app.schemas.customer import CustomerCreateRequest, CustomerListResponse, CustomerResponse
from app.services import customer_service
from app.services.cache_service import cache_service

router = APIRouter(prefix="/customers", tags=["Customers"])

CACHE_KEY_ALL_CUSTOMERS = "customers:all"


@router.post(
    "",
    response_model=CustomerListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer (auth required)",
)
async def create_customer(
    payload: CustomerCreateRequest,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> CustomerListResponse:
    await customer_service.create_customer(
        db,
        name=payload.name,
        email=payload.email,
        phone_number=payload.phone_number,
        created_by_id=current_user.id,
    )

    await cache_service.invalidate_customers()

    all_customers = await customer_service.get_all_customers(db)
    response_data = CustomerListResponse(
        total=len(all_customers),
        customers=[CustomerResponse.model_validate(c) for c in all_customers],
    )
    await cache_service.set(CACHE_KEY_ALL_CUSTOMERS, response_data.model_dump(mode="json"))
    return response_data


@router.get(
    "",
    response_model=CustomerListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all customers (auth required)",
)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def list_customers(
    request: Request,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> CustomerListResponse:
    cached_data = await cache_service.get(CACHE_KEY_ALL_CUSTOMERS)
    if cached_data is not None:
        return CustomerListResponse.model_validate(cached_data)

    all_customers = await customer_service.get_all_customers(db)
    response_data = CustomerListResponse(
        total=len(all_customers),
        customers=[CustomerResponse.model_validate(c) for c in all_customers],
    )

    await cache_service.set(CACHE_KEY_ALL_CUSTOMERS, response_data.model_dump(mode="json"))
    return response_data


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a customer by ID (auth required)",
)
async def delete_customer(
    customer_id: int,
    db: DBSession,
    current_user: User = Depends(get_current_user),
) -> None:
    await customer_service.delete_customer(db, customer_id)
    await cache_service.invalidate_customers()
