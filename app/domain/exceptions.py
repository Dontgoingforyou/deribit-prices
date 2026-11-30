class AppError(Exception):
    """Ожидаемая ошибка: HTTP-статус, машинный code и короткое сообщение."""

    status_code = 500
    code = "error"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class BadRequestError(AppError):
    status_code = 400
    code = "bad_request"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class ConflictError(AppError):
    status_code = 409
    code = "conflict"


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"


class DeribitError(AppError):
    status_code = 502
    code = "deribit_error"
