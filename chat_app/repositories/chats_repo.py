from db.connection import Database


class ChatsRepository:
    """Репозиторий для работы с чатами (chats) и участниками (chat_members)"""

    def __init__(self, db: Database) -> None:
        self._db = db

    def get_by_id(self, chat_id: int) -> dict | None:
        """Возвращает метаданные чата по id"""
        query = """
            SELECT id, title, is_group, created_by, created_at
            FROM chats
            WHERE id = %s;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (chat_id,))
                return cur.fetchone()

    def is_member(self, chat_id: int, user_id: int) -> bool:
        """Проверяет, состоит ли пользователь в указанном чате"""
        query = """
            SELECT 1
            FROM chat_members
            WHERE chat_id = %s AND user_id = %s;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (chat_id, user_id))
                return cur.fetchone() is not None

    def list_for_user(self, user_id: int, search: str | None = None) -> list[dict]:
        """Возвращает чаты пользователя с последним сообщением и поиском (title)"""
        query = """
            SELECT c.id, c.title, c.is_group, c.created_by, c.created_at,
                   last_msg.content AS last_message,
                   last_msg.created_at AS last_message_at
            FROM chats c
            JOIN chat_members cm ON cm.chat_id = c.id
            LEFT JOIN LATERAL (
                SELECT m.content, m.created_at
                FROM messages m
                WHERE m.chat_id = c.id
                ORDER BY m.id DESC
                LIMIT 1
            ) last_msg ON TRUE
            WHERE cm.user_id = %s
        """
        params: list = [user_id]
        if search:
            # Используем ILIKE с параметром, чтобы не допустить SQL-инъекций
            query += " AND COALESCE(c.title, '') ILIKE %s"
            params.append(f"%{search}%")
        query += " ORDER BY COALESCE(last_msg.created_at, c.created_at) DESC, c.id DESC;"

        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.fetchall()

    def create_with_members(
        self,
        title: str | None,
        is_group: bool,
        created_by: int,
        member_ids: list[int],
    ) -> dict:
        """Создаёт чат и добавляет участников"""
        insert_chat = """
            INSERT INTO chats (title, is_group, created_by)
            VALUES (%s, %s, %s)
            RETURNING id, title, is_group, created_by, created_at;
        """
        insert_member = """
            INSERT INTO chat_members (chat_id, user_id)
            VALUES (%s, %s)
            ON CONFLICT (chat_id, user_id) DO NOTHING;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(insert_chat, (title, is_group, created_by))
                chat = cur.fetchone()
                for member_id in member_ids:
                    cur.execute(insert_member, (chat["id"], member_id))
                return chat