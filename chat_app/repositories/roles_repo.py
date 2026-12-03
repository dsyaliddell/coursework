from db.connection import Database


class RolesRepository:
    """Репозиторий для работы с ролями (таблица roles)"""

    def __init__(self, db: Database) -> None:
        self._db = db

    def get_by_name(self, name: str) -> dict | None:
        """Возвращает роль по ее уникальному имени 'user' / 'admin')"""
        query = "SELECT id, name FROM roles WHERE name = %s;"
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (name,))
                return cur.fetchone()

    def list_all(self) -> list[dict]:
        """Возвращает список всех ролей, отсортированный по id"""
        query = "SELECT id, name FROM roles ORDER BY id;"
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()