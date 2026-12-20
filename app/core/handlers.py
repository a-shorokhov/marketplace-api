from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from core.exceptions import AppException, ErrorCode


def register_exception_handlers(app: FastAPI):
    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        error_payload = dict(exc.detail)
        error_payload["RequestId"] = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": error_payload},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        for error in errors:
            location = error.get("loc", ())
            if "password" in location or tuple(location) == ("body",):
                error.pop("input", None)
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "ErrorCode": ErrorCode.VALIDATION_ERROR.value,
                    "ErrorMessage": "Ошибка валидации входных данных",
                    "ErrorField": None,
                    "ErrorContext": {"details": jsonable_encoder(errors)},
                    "RequestId": getattr(request.state, "request_id", None),
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "ErrorCode": ErrorCode.HTTP_ERROR.value,
                    "ErrorMessage": str(exc.detail),
                    "ErrorField": None,
                    "ErrorContext": None,
                    "RequestId": getattr(request.state, "request_id", None),
                }
            },
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "ErrorCode": ErrorCode.INTERNAL_SERVER_ERROR.value,
                    "ErrorMessage": "Внутренняя ошибка сервера",
                    "ErrorField": None,
                    "ErrorContext": None,
                    "RequestId": getattr(request.state, "request_id", None),
                }
            },
        )
