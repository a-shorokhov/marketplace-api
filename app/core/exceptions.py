from enum import Enum

from fastapi import HTTPException


class ErrorCode(str, Enum):
    USER_ALREADY_EXISTS = "USER_ALREADY_EXISTS"
    EMAIL_ALREADY_EXISTS = "EMAIL_ALREADY_EXISTS"
    USER_NOT_FOUND = "USER_NOT_FOUND"
    USER_HAS_CONTENT = "USER_HAS_CONTENT"


class AppException(HTTPException):
    def __init__(
        self,
        status_code: int,
        error_code: ErrorCode,
        message: str,
        field: str | None = None,
        details: dict | None = None,
        headers: dict | None = None,
    ):
        super().__init__(
            status_code=status_code,
            headers=headers,
            detail={
                "ErrorCode": error_code.value,
                "ErrorMessage": message,
                "ErrorField": field,
                "ErrorContext": details,
            },
        )


class UserAlreadyExistsException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.USER_ALREADY_EXISTS,
            message="Пользователь уже существует",
            field="username",
        )


class EmailAlreadyExistsException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.EMAIL_ALREADY_EXISTS,
            message="Email уже используется",
            field="email",
        )


class UserNotFoundException(AppException):
    def __init__(self):
        super().__init__(
            status_code=404,
            error_code=ErrorCode.USER_NOT_FOUND,
            message="Пользователь не найден",
        )


class UserHasContentException(AppException):
    def __init__(self):
        super().__init__(
            status_code=409,
            error_code=ErrorCode.USER_HAS_CONTENT,
            message="Сначала удалите заказы пользователя",
        )
