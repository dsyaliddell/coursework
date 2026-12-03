class AppError(Exception):
    """Доменное исключение с привязкой к HTTP-статусу"""

    status_code = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class ValidationError(AppError):
    """Ошибка валидации входных данных (HTTP 400)"""

    status_code = 400


class AuthError(AppError):
    """Ошибка аутентификации — неверные учётные данные (HTTP 401)"""

    status_code = 401


class PermissionError(AppError):
    """Недостаточно прав или аккаунт заблокирован (HTTP 403)"""

    status_code = 403


class NotFoundError(AppError):
    """Запрашиваемая сущность не найдена (HTTP 404)"""

    status_code = 404