"""The single place where domain/application errors become HTTP responses."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.application.errors import ApplicationError, PortfolioNotFoundError
from app.domain.exceptions import (
    AllocationNotDefinedError,
    DomainError,
    PriceUnavailableError,
    StalePriceError,
)

logger = logging.getLogger(__name__)

CONFLICT_ERRORS = (AllocationNotDefinedError, PriceUnavailableError, StalePriceError)


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def status_for(error: DomainError | ApplicationError) -> int:
    if isinstance(error, PortfolioNotFoundError):
        return 404
    if isinstance(error, CONFLICT_ERRORS):
        return 409
    return 422


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    @app.exception_handler(ApplicationError)
    async def handle_business_error(
        request: Request, exc: DomainError | ApplicationError
    ) -> JSONResponse:
        return error_response(status_for(exc), exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        location = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
        message = first.get("msg", "Invalid request")
        return error_response(
            422, "VALIDATION_ERROR", f"{location}: {message}" if location else message
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else f"HTTP_{exc.status_code}"
        return error_response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unexpected error on %s %s", request.method, request.url.path)
        return error_response(500, "INTERNAL_ERROR", "Unexpected error")
