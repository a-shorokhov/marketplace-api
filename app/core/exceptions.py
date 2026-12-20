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
    PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
    PRODUCT_IN_USE = "PRODUCT_IN_USE"
    REVIEW_NOT_FOUND = "REVIEW_NOT_FOUND"
    REVIEW_ALREADY_EXISTS = "REVIEW_ALREADY_EXISTS"
    REVIEW_ACCESS_DENIED = "REVIEW_ACCESS_DENIED"
    ORDER_NOT_FOUND = "ORDER_NOT_FOUND"
    ORDER_ACCESS_DENIED = "ORDER_ACCESS_DENIED"
    DUPLICATE_ORDER_PRODUCT = "DUPLICATE_ORDER_PRODUCT"
    INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"
    ORDER_ALREADY_CANCELLED = "ORDER_ALREADY_CANCELLED"
    ORDER_STATUS_CHANGE_FORBIDDEN = "ORDER_STATUS_CHANGE_FORBIDDEN"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    HTTP_ERROR = "HTTP_ERROR"
    INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"
    UNSUPPORTED_IMAGE_TYPE = "UNSUPPORTED_IMAGE_TYPE"
    EMPTY_FILE = "EMPTY_FILE"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    PRODUCT_IMAGE_NOT_FOUND = "PRODUCT_IMAGE_NOT_FOUND"
    FILE_STORAGE_ERROR = "FILE_STORAGE_ERROR"
    UNSUPPORTED_CURRENCY = "UNSUPPORTED_CURRENCY"
    CURRENCY_SERVICE_UNAVAILABLE = "CURRENCY_SERVICE_UNAVAILABLE"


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


class ProductNotFoundException(AppException):
    def __init__(self):
        super().__init__(
            status_code=404,
            error_code=ErrorCode.PRODUCT_NOT_FOUND,
            message="Товар не найден",
        )


class ProductInUseException(AppException):
    def __init__(self):
        super().__init__(
            status_code=409,
            error_code=ErrorCode.PRODUCT_IN_USE,
            message="Невозможно удалить товар, который присутствует в заказах",
        )


class ReviewNotFoundException(AppException):
    def __init__(self):
        super().__init__(
            status_code=404,
            error_code=ErrorCode.REVIEW_NOT_FOUND,
            message="Отзыв не найден",
        )


class ReviewAlreadyExistsException(AppException):
    def __init__(self):
        super().__init__(
            status_code=409,
            error_code=ErrorCode.REVIEW_ALREADY_EXISTS,
            message="Вы уже оставили отзыв на этот товар",
        )


class ReviewAccessDeniedException(AppException):
    def __init__(self):
        super().__init__(
            status_code=403,
            error_code=ErrorCode.REVIEW_ACCESS_DENIED,
            message="Нет доступа к чужому отзыву",
        )


class OrderNotFoundException(AppException):
    def __init__(self):
        super().__init__(
            status_code=404,
            error_code=ErrorCode.ORDER_NOT_FOUND,
            message="Заказ не найден",
        )


class OrderAccessDeniedException(AppException):
    def __init__(self):
        super().__init__(
            status_code=403,
            error_code=ErrorCode.ORDER_ACCESS_DENIED,
            message="Нет доступа к чужому заказу",
        )


class DuplicateOrderProductException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.DUPLICATE_ORDER_PRODUCT,
            message="Товар указан в заказе несколько раз",
            field="items",
        )


class InsufficientStockException(AppException):
    def __init__(self, product_id: int, available: int, requested: int):
        super().__init__(
            status_code=409,
            error_code=ErrorCode.INSUFFICIENT_STOCK,
            message="Недостаточно товара на складе",
            field="items",
            details={
                "product_id": product_id,
                "available": available,
                "requested": requested,
            },
        )


class OrderAlreadyCancelledException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.ORDER_ALREADY_CANCELLED,
            message="Отменённый заказ нельзя изменить",
        )


class OrderStatusChangeForbiddenException(AppException):
    def __init__(self, message: str = "Нельзя изменить или удалить заказ в текущем статусе"):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.ORDER_STATUS_CHANGE_FORBIDDEN,
            message=message,
        )


class UnsupportedImageTypeException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.UNSUPPORTED_IMAGE_TYPE,
            message="Неподдерживаемый формат изображения. Разрешены: jpg, jpeg, png, webp",
            field="file",
        )


class EmptyFileException(AppException):
    def __init__(self):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.EMPTY_FILE,
            message="Нельзя загрузить пустой файл",
            field="file",
        )


class FileTooLargeException(AppException):
    def __init__(self):
        super().__init__(
            status_code=413,
            error_code=ErrorCode.FILE_TOO_LARGE,
            message="Размер файла превышает 5 МБ",
            field="file",
        )


class ProductImageNotFoundException(AppException):
    def __init__(self):
        super().__init__(
            status_code=404,
            error_code=ErrorCode.PRODUCT_IMAGE_NOT_FOUND,
            message="У товара нет загруженного изображения",
        )


class FileStorageException(AppException):
    def __init__(self, message: str = "Ошибка при работе с файловым хранилищем"):
        super().__init__(
            status_code=503,
            error_code=ErrorCode.FILE_STORAGE_ERROR,
            message=message,
        )


class UnsupportedCurrencyException(AppException):
    def __init__(self, currency: str):
        super().__init__(
            status_code=400,
            error_code=ErrorCode.UNSUPPORTED_CURRENCY,
            message=f"Валюта {currency} не поддерживается",
            field="currency",
        )


class CurrencyServiceUnavailableException(AppException):
    def __init__(self, message: str = "Сервис курсов валют недоступен"):
        super().__init__(
            status_code=503,
            error_code=ErrorCode.CURRENCY_SERVICE_UNAVAILABLE,
            message=message,
        )
