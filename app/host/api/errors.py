import logging
from dataclasses import dataclass
from functools import partial
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

DOMAIN = "service.cialdnb..com"


@dataclass
class ErrorInfo:
    reason: str
    metadata: dict[str, Any]
    domain: str = DOMAIN


class ApiExceptionError(Exception):
    def __init__(self, status_code: int, detail: dict[str, Any]) -> None:
        self.status_code = status_code
        self.detail = detail


class BadRequestError(ApiExceptionError):
    def __init__(self, detail: dict[str, str]) -> None:
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class NotFoundError(ApiExceptionError):
    def __init__(self, detail: dict[str, str]) -> None:
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


HANDLED_ERROR_CLASSES = ApiExceptionError | StarletteHTTPException | HTTPException


async def handle_error(_: Request, exc: Exception | HANDLED_ERROR_CLASSES, logger: logging.Logger) -> Response:
    if isinstance(exc, HANDLED_ERROR_CLASSES):
        error_code = exc.status_code
        if isinstance(exc.detail, dict):
            error_info = ErrorInfo(type(exc).__name__, metadata=exc.detail)
        else:
            error_info = ErrorInfo(type(exc).__name__, metadata={"error": exc.detail})
    else:
        error_code = 500
        error_info = ErrorInfo(reason="INTERNAL_SERVER_ERROR", metadata={})

    if error_code >= 500:
        logger.error(f"Status code: {error_code}", exc_info=exc)
    else:
        logger.info(f"Status code: {error_code}", exc_info=exc)

    return JSONResponse(status_code=error_code, content=jsonable_encoder(error_info))


def register_error_handlers(fastapi_app: FastAPI, logger: logging.Logger) -> None:
    for error_class in (
        ApiExceptionError,
        StarletteHTTPException,
        Exception,
    ):
        fastapi_app.add_exception_handler(error_class, partial(handle_error, logger=logger))
