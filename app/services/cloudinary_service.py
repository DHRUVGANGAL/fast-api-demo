from __future__ import annotations

import logging
from typing import Any, Optional
from urllib.parse import urlparse

import cloudinary
import cloudinary.api
import cloudinary.uploader

from app.config.settings import settings
from app.core.exceptions import AppException

logger = logging.getLogger(__name__)


def init_cloudinary() -> None:

    cloud_name = settings.CLOUDINARY_CLOUD_NAME.strip() if settings.CLOUDINARY_CLOUD_NAME else ""
    api_key = settings.CLOUDINARY_API_KEY.strip() if settings.CLOUDINARY_API_KEY else ""
    api_secret = settings.CLOUDINARY_API_SECRET.strip() if settings.CLOUDINARY_API_SECRET else ""


    if cloud_name and api_key and api_secret:
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True,
        )
        logger.info("Cloudinary configured successfully for cloud_name='%s'.", cloud_name)
    else:
        logger.warning(
            "Cloudinary credentials are not fully configured in settings. Uploads will require valid credentials."
        )


async def upload_image(
    file: Any,
    folder: str = "products",
    public_id: Optional[str] = None,
    overwrite: bool = True,
) -> dict[str, Any]:
    try:
        if hasattr(file, "file"):
            file = file.file
        elif hasattr(file, "read") and callable(file.read):
            file = file.read()

        options: dict[str, Any] = {
            "folder": folder,
            "overwrite": overwrite,
            "resource_type": "image",
        }
        if public_id:
            options["public_id"] = public_id

        result = cloudinary.uploader.upload(file, **options)
        logger.info("Uploaded image to Cloudinary: public_id=%s, url=%s", result.get("public_id"), result.get("secure_url"))
        return result
    except Exception as e:
        logger.error("Failed to upload image to Cloudinary: %s", e)
        raise AppException(
            status_code=500,
            detail=f"Cloudinary upload failed: {str(e)}",
        ) from e


async def delete_image(public_id: str) -> dict[str, Any]:
    try:
        result = cloudinary.uploader.destroy(public_id, invalidate=True)
        logger.info("Deleted Cloudinary image public_id=%s: result=%s", public_id, result)
        return result
    except Exception as e:
        logger.error("Failed to delete Cloudinary image public_id=%s: %s", public_id, e)
        raise AppException(
            status_code=500,
            detail=f"Cloudinary deletion failed: {str(e)}",
        ) from e
