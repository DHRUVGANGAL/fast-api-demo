from decimal import Decimal
from unittest.mock import patch
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.services import product_service


@pytest.mark.asyncio
async def test_list_products_unauthorized(client: AsyncClient) -> None:
    response = await client.get("/api/v1/products")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_and_list_products_with_image_upload(
    client: AsyncClient, auth_headers: dict[str, str]
) -> None:
    mock_upload_response = {
        "public_id": "products/laptop_123",
        "secure_url": "https://res.cloudinary.com/demo/image/upload/laptop.png",
        "format": "png",
    }

    form_data = {
        "name": "Test Laptop",
        "description": "Powerful laptop",
        "price": "999.99",
        "stock": "10",
    }
    files = {
        "image": ("laptop.png", b"dummy image content", "image/png"),
    }

    with patch("cloudinary.uploader.upload", return_value=mock_upload_response):
        create_res = await client.post(
            "/api/v1/products", data=form_data, files=files, headers=auth_headers
        )
        assert create_res.status_code == 201
        data = create_res.json()
        assert data["total"] == 1
        created_product = data["products"][0]
        assert created_product["name"] == "Test Laptop"
        assert created_product["image"] == "https://res.cloudinary.com/demo/image/upload/laptop.png"
        assert created_product["image_public_id"] == "products/laptop_123"

    list_res = await client.get("/api/v1/products", headers=auth_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1


@pytest.mark.asyncio
async def test_delete_product_success_triggers_cloudinary_deletion(
    client: AsyncClient, auth_headers: dict[str, str], db_session: AsyncSession
) -> None:
    product = await product_service.create_product(
        db_session,
        name="To Delete",
        description="Desc",
        price=Decimal("10.00"),
        stock=5,
        image="https://res.cloudinary.com/demo/image/upload/to_delete.png",
        image_public_id="products/to_delete_123",
    )
    await db_session.commit()

    with patch("cloudinary.uploader.destroy", return_value={"result": "ok"}) as mock_destroy:
        delete_res = await client.delete(f"/api/v1/products/{product.id}", headers=auth_headers)
        assert delete_res.status_code == 204
        mock_destroy.assert_called_once_with("products/to_delete_123", invalidate=True)

    found = await product_service.get_product_by_id(db_session, product.id)
    assert found is None


@pytest.mark.asyncio
async def test_delete_product_not_found(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    response = await client.delete("/api/v1/products/99999", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_product_model_properties() -> None:
    prod_in_stock = Product(id=1, name="P1", price=Decimal("10.00"), stock=5)
    assert prod_in_stock.in_stock is True
    assert repr(prod_in_stock) == "<Product id=1 name='P1' stock=5>"

    prod_out_of_stock = Product(id=2, name="P2", price=Decimal("10.00"), stock=0)
    assert prod_out_of_stock.in_stock is False
