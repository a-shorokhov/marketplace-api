from enum import Enum

from fastapi import HTTPException


class ErrorCode(str, Enum):
    USER_ALREADY_EXISTS = "USER_ALREADY_EXISTS"
    EMAIL_ALREADY_EXISTS = "EMAIL_ALREADY_EXISTS"
    INCORRECT_CREDENTIALS = "INCORRECT_CREDENTIALS"
    INVALID_TOKEN = "INVALID_TOKEN"
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    ACCOUNT_ACCESS_DENIED = "ACCOUNT_ACCESS_DENIED"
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


class IncorrectCredentialsException(AppException):
    def __init__(self):
        super().__init__(
            status_code=401,
            error_code=ErrorCode.INCORRECT_CREDENTIALS,
            message="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )


class InvalidTokenException(AppException):
    def __init__(self):
        super().__init__(
            status_code=401,
            error_code=ErrorCode.INVALID_TOKEN,
            message="Недействительный токен",
            headers={"WWW-Authenticate": "Bearer"},
        )


class AuthenticationRequiredException(AppException):
    def __init__(self):
        super().__init__(
            status_code=401,
            error_code=ErrorCode.AUTHENTICATION_REQUIRED,
            message="Требуется авторизация",
            headers={"WWW-Authenticate": "Bearer"},
        )


class AccountAccessDeniedException(AppException):
    def __init__(self):
        super().__init__(
            status_code=403,
            error_code=ErrorCode.ACCOUNT_ACCESS_DENIED,
            message="Нет доступа к чужому аккаунту",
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
