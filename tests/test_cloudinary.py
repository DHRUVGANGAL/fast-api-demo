from unittest.mock import patch
import pytest

from app.services.cloudinary_service import delete_image, init_cloudinary, upload_image


def test_init_cloudinary() -> None:
    init_cloudinary()


@pytest.mark.asyncio
async def test_upload_image_mocked() -> None:
    mock_response = {
        "public_id": "products/sample_image",
        "secure_url": "https://res.cloudinary.com/demo/image/upload/sample.jpg",
        "format": "jpg",
        "bytes": 1024,
    }

    with patch("cloudinary.uploader.upload", return_value=mock_response) as mock_upload:
        result = await upload_image(b"fake_image_bytes", folder="test_folder")
        assert result["public_id"] == "products/sample_image"
        assert result["secure_url"].startswith("https://res.cloudinary.com")
        mock_upload.assert_called_once()


@pytest.mark.asyncio
async def test_delete_image_mocked() -> None:
    mock_response = {"result": "ok"}

    with patch("cloudinary.uploader.destroy", return_value=mock_response) as mock_destroy:
        result = await delete_image("products/sample_image")
        assert result["result"] == "ok"
        mock_destroy.assert_called_once_with("products/sample_image", invalidate=True)
