from db.connection import Database


class MessagesRepository:
    """Репозиторий для CRUD-операций и пагинации сообщений (таблица messages)"""

    def __init__(self, db: Database) -> None:
        self._db = db

    def get_by_id(self, message_id: int) -> dict | None:
        """Возвращает сообщение вместе с username отправителя"""
        query = """
            SELECT m.id, m.chat_id, m.sender_id, u.username AS sender_username,
                   m.content, m.is_edited, m.created_at, m.updated_at
            FROM messages m
            JOIN users u ON u.id = m.sender_id
            WHERE m.id = %s;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (message_id,))
                return cur.fetchone()

    def list_by_chat(
        self,
        chat_id: int,
        limit: int = 30,
        before_id: int | None = None,
        after_id: int | None = None,
        query_text: str | None = None,
    ) -> list[dict]:
        """Возвращает сообщения чата с пагинацией и поиском по тексту"""
        query = """
            SELECT m.id, m.chat_id, m.sender_id, u.username AS sender_username,
                   m.content, m.is_edited, m.created_at, m.updated_at
            FROM messages m
            JOIN users u ON u.id = m.sender_id
            WHERE m.chat_id = %s
        """
        params: list = [chat_id]
        if before_id is not None:
            query += " AND m.id < %s"
            params.append(before_id)
        if after_id is not None:
            query += " AND m.id > %s"
            params.append(after_id)
        if query_text:
            query += " AND m.content ILIKE %s"
            params.append(f"%{query_text}%")

        if after_id is not None:
            # При опросе новых сообщений после after_id возвращаем в хронологическом порядке
            query += " ORDER BY m.id ASC LIMIT %s;"
            params.append(limit)
            with self._db.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    return cur.fetchall()

        # Берём limit и разворачиваем список для удобного вывода сверху вниз
        query += " ORDER BY m.id DESC LIMIT %s;"
        params.append(limit)
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
        return list(reversed(rows))

    def create(self, chat_id: int, sender_id: int, content: str) -> dict:
        """Сохраняет новое сообщение в чате"""
        query = """
            INSERT INTO messages (chat_id, sender_id, content)
            VALUES (%s, %s, %s)
            RETURNING id, chat_id, sender_id, content, is_edited, created_at, updated_at;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (chat_id, sender_id, content))
                return cur.fetchone()

    def update_content(self, message_id: int, content: str) -> dict | None:
        """Обновляет текст сообщения и помечает его как отредактированное (is_edited = TRUE)"""
        query = """
            UPDATE messages
            SET content = %s, is_edited = TRUE, updated_at = NOW()
            WHERE id = %s
            RETURNING id, chat_id, sender_id, content, is_edited, created_at, updated_at;
        """
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (content, message_id))
                return cur.fetchone()

    def delete(self, message_id: int) -> bool:
        """Удаляет сообщение по id и возвращает True, если запись существовала"""
        query = "DELETE FROM messages WHERE id = %s RETURNING id;"
        with self._db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (message_id,))
                return cur.fetchone() is not None