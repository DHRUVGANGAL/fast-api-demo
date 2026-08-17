from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config.settings import settings

logger = logging.getLogger(__name__)


def get_login_rate_limit_key(request: Request) -> str:
    """Generate a composite rate limit key for login requests: IP + Email."""
    ip = get_remote_address(request)
    email = ""

    body = getattr(request.state, "body", b"")
    if body:
        try:
            data: dict[str, Any] = json.loads(body.decode("utf-8"))
            email = str(data.get("email", "")).strip().lower()
        except Exception as e:
            logger.debug("Failed to parse request body for login rate limit key: %s", e)

    key = f"login:{ip}:{email}"
    logger.debug("Generated login rate limit key: %s", key)
    return key


limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=settings.VALKEY_URL,
)
