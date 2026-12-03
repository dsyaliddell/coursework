from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row


class Database:
    """Управляет подключениями к PostgreSQL"""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    @contextmanager
    def connection(self):
        # dict_row позволяет получать строки в виде словарей по именам колонок
        conn = psycopg.connect(self._dsn, row_factory=dict_row)
        try:
            yield conn
            conn.commit()
        except Exception:
            # При любой ошибке откатываем изменения, чтобы не оставить незавершённую транзакцию
            conn.rollback()
            raise
        finally:
            conn.close()

    def ping(self) -> bool:
        """Проверяет соединение с СУБД простым запросом."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 AS ok;")
                row = cur.fetchone()
                return bool(row and row.get("ok") == 1)