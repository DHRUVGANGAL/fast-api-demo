from fastapi import APIRouter

from app.api.v1.endpoints import auth, customers, orders, products, stats

router = APIRouter()

router.include_router(auth.router)
router.include_router(customers.router)
router.include_router(orders.router)
router.include_router(products.router)
router.include_router(stats.router)

