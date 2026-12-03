import re

from werkzeug.security import check_password_hash, generate_password_hash

from repositories.roles_repo import RolesRepository
from repositories.users_repo import UsersRepository
from services.exceptions import AuthError, NotFoundError, PermissionError, ValidationError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")


class AuthService:
    """Логика регистрации, входа, проверки блокировки и управления ролями"""

    def __init__(self, users_repo: UsersRepository, roles_repo: RolesRepository) -> None:
        self._users = users_repo
        self._roles = roles_repo

    def register(self, email: str, username: str, password: str) -> dict:
        """Регистрирует нового пользователя с ролью 'user'"""
        clean_email = (email or "").strip().lower()
        clean_username = (username or "").strip()
        raw_password = password or ""

        if not EMAIL_RE.match(clean_email):
            raise ValidationError("Некорректный формат email")
        if not USERNAME_RE.match(clean_username):
            raise ValidationError("Имя пользователя: 3–32 символа (латиница, цифры, _)")
        if len(raw_password) < 6:
            raise ValidationError("Пароль должен быть не короче 6 символов")

        if self._users.get_by_email(clean_email):
            raise ValidationError("Пользователь с таким email уже существует")
        if self._users.get_by_username(clean_username):
            raise ValidationError("Это имя пользователя уже занято")

        user_role = self._roles.get_by_name("user")
        if not user_role:
            raise NotFoundError("Роль 'user' не найдена в базе данных")

        # Никогда не храним пароль в открытом виде — используем PBKDF2 через Werkzeug
        password_hash = generate_password_hash(raw_password)
        created = self._users.create(
            email=clean_email,
            username=clean_username,
            password_hash=password_hash,
            role_id=user_role["id"],
        )
        return self._sanitize_user({**created, "role": user_role["name"]})

    def login(self, login: str, password: str) -> dict:
        """Проверяет логин/пароль и убеждается, что аккаунт не заблокирован"""
        clean_login = (login or "").strip()
        raw_password = password or ""

        if not clean_login or not raw_password:
            raise ValidationError("Укажите логин (email или username) и пароль")

        user = self._users.get_by_login(clean_login)
        if not user or not check_password_hash(user["password_hash"], raw_password):
            raise AuthError("Неверный логин или пароль")

        if user.get("is_blocked"):
            raise PermissionError("Аккаунт заблокирован администратором")

        return self._sanitize_user(user)

    def get_active_user(self, user_id: int) -> dict:
        """Загружает текущего пользователя по id и проверяет статус блокировки"""
        user = self._users.get_by_id(user_id)
        if not user:
            raise NotFoundError("Пользователь не найден.")
        if user.get("is_blocked"):
            raise PermissionError("Аккаунт заблокирован администратором.")
        return self._sanitize_user(user)

    def set_user_blocked(self, actor_id: int, target_user_id: int, is_blocked: bool) -> dict:
        """Позволяет администратору (роль 'admin') блокировать или разблокировать пользователя"""
        actor = self.get_active_user(actor_id)
        if actor.get("role") != "admin":
            raise PermissionError("Недостаточно прав: требуется роль admin")

        target = self._users.get_by_id(target_user_id)
        if not target:
            raise NotFoundError("Пользователь не найден")

        updated = self._users.set_blocked(target_user_id, bool(is_blocked))
        return self._sanitize_user({**updated, "role": target["role"]})

    @staticmethod
    def _sanitize_user(user: dict) -> dict:
        """Удаляет поля (например password_hash) перед возвратом"""
        return {
            "id": user["id"],
            "email": user["email"],
            "username": user["username"],
            "role": user["role"],
            "is_blocked": user["is_blocked"],
            "created_at": user.get("created_at"),
        }