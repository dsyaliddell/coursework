from db.connection import Database


class UsersRepository:
    """Репозиторий для доступа к учетным записям пользователей (таблица users)"""

    def __init__(self, db: Database) -> None:
        # Сохраняем объект управления подключениями к PostgreSQL
        self._db = db

    def get_by_id(self, user_id: int) -> dict | None:
        """Находит пользователя по id вместе с названием его роли"""
        query = """
            SELECT u.id, u.email, u.username, u.password_hash,
                   u.role_id, r.name AS role, u.is_blocked, u.created_at
            FROM users u
            -- Подтягиваем строковое имя роли из справочника roles по внешнему ключу role_id
            JOIN roles r ON r.id = u.role_id
            WHERE u.id = %s;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                # Передаём параметр через кортеж (%s), чтобы исключить SQL-инъекции
                cur.execute(query, (user_id,))
                return cur.fetchone()

    def get_by_email(self, email: str) -> dict | None:
        """Ищет пользователя по email"""
        query = """
            SELECT u.id, u.email, u.username, u.password_hash,
                   u.role_id, r.name AS role, u.is_blocked, u.created_at
            FROM users u
            JOIN roles r ON r.id = u.role_id
            -- Приводим обе стороны к нижнему регистру для регистронезависимого поиска
            WHERE lower(u.email) = lower(%s);
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (email,))
                return cur.fetchone()

    def get_by_username(self, username: str) -> dict | None:
        """Ищет пользователя по username"""
        query = """
            SELECT u.id, u.email, u.username, u.password_hash,
                   u.role_id, r.name AS role, u.is_blocked, u.created_at
            FROM users u
            JOIN roles r ON r.id = u.role_id
            WHERE lower(u.username) = lower(%s);
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (username,))
                return cur.fetchone()

    def get_by_login(self, login: str) -> dict | None:
        """Ищет пользователя по email или username (для формы входа)"""
        query = """
            SELECT u.id, u.email, u.username, u.password_hash,
                   u.role_id, r.name AS role, u.is_blocked, u.created_at
            FROM users u
            JOIN roles r ON r.id = u.role_id
            -- Позволяем войти как по email, так и по username; LIMIT 1 гарантирует одну запись
            WHERE lower(u.email) = lower(%s) OR lower(u.username) = lower(%s)
            LIMIT 1;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (login, login))
                return cur.fetchone()

    def create(self, email: str, username: str, password_hash: str, role_id: int) -> dict:
        """Создаёт нового пользователя и возвращает сохраненные поля без пароля"""
        query = """
            INSERT INTO users (email, username, password_hash, role_id)
            VALUES (%s, %s, %s, %s)
            -- Не возвращаем password_hash даже на уровне SQL-запроса
            RETURNING id, email, username, role_id, is_blocked, created_at;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (email, username, password_hash, role_id))
                return cur.fetchone()

    def set_blocked(self, user_id: int, is_blocked: bool) -> dict | None:
        """Обновляет флаг блокировки пользователя (is_blocked)"""
        query = """
            UPDATE users
            SET is_blocked = %s
            WHERE id = %s
            RETURNING id, email, username, role_id, is_blocked, created_at;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (is_blocked, user_id))
                return cur.fetchone()

    def list_all(self) -> list[dict]:
        """Возвращает список всех пользователей (административные сценарии)"""
        query = """
            SELECT u.id, u.email, u.username, r.name AS role, u.is_blocked, u.created_at
            FROM users u
            JOIN roles r ON r.id = u.role_id
            ORDER BY u.id;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                # Возвращаем все строки списка для последующей обработки в сервисе/маршруте
                return cur.fetchall()