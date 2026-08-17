import pytest
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from app.core.exceptions import (
    AppException,
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
    UnprocessableEntityException,
    app_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)


@pytest.mark.asyncio
async def test_exception_classes() -> None:
    nf = NotFoundException(message="Item not found")
    assert nf.status_code == 404
    assert nf.error_code == "NOT_FOUND"
    assert nf.message == "Item not found"

    br = BadRequestException()
    assert br.status_code == 400

    un = UnauthorizedException()
    assert un.status_code == 401

    fb = ForbiddenException()
    assert fb.status_code == 403

    cf = ConflictException()
    assert cf.status_code == 409

    ue = UnprocessableEntityException()
    assert ue.status_code == 422


@pytest.mark.asyncio
async def test_app_exception_handler() -> None:
    req = Request(scope={"type": "http"})
    exc = AppException(message="Custom Error", details={"key": "val"}, status_code=418)
    res = await app_exception_handler(req, exc)
    assert res.status_code == 418


@pytest.mark.asyncio
async def test_validation_exception_handler() -> None:
    req = Request(scope={"type": "http"})
    exc = RequestValidationError(errors=[{"loc": ("body", "email"), "msg": "field required"}])
    res = await validation_exception_handler(req, exc)
    assert res.status_code == 422


@pytest.mark.asyncio
async def test_unhandled_exception_handler() -> None:
    req = Request(scope={"type": "http"})
    exc = RuntimeError("Unexpected crash")
    res = await unhandled_exception_handler(req, exc)
    assert res.status_code == 500
