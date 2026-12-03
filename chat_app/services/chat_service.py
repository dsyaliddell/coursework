from repositories.chats_repo import ChatsRepository
from repositories.messages_repo import MessagesRepository
from repositories.users_repo import UsersRepository
from services.exceptions import NotFoundError, PermissionError, ValidationError


class ChatService:
    """Логика работы с чатами, сообщениями и правами доступа"""

    def __init__(
        self,
        chats_repo: ChatsRepository,
        messages_repo: MessagesRepository,
        users_repo: UsersRepository,
    ) -> None:
        self._chats = chats_repo
        self._messages = messages_repo
        self._users = users_repo

    def list_chats(self, user: dict, search: str | None = None) -> list[dict]:
        """Возвращает доступные пользователю чаты"""
        self._require_member_role(user)
        clean_search = (search or "").strip() or None
        return self._chats.list_for_user(user["id"], search=clean_search)

    def create_chat(
        self,
        user: dict,
        title: str | None,
        is_group: bool,
        member_ids: list[int],
    ) -> dict:
        """Валидирует параметры личного или группового чата и создаёт его с участниками"""
        self._require_member_role(user)

        clean_title = (title or "").strip() or None
        # Сохраняем порядок и убираем дубликаты ID участников, включая создателя
        unique_members = list(dict.fromkeys([user["id"], *(member_ids or [])]))

        if is_group and not clean_title:
            raise ValidationError("Для группового чата необходимо указать название")
        if clean_title and len(clean_title) > 120:
            raise ValidationError("Название чата не должно превышать 120 символов")
        if not is_group and len(unique_members) != 2:
            raise ValidationError("Для личного чата нужно выбрать ровно одного собеседника")
        if is_group and len(unique_members) < 2:
            raise ValidationError("В групповом чате должно быть минимум 2 участника")

        for uid in unique_members:
            if not self._users.get_by_id(uid):
                raise NotFoundError(f"Пользователь с id={uid} не найден.")

        return self._chats.create_with_members(
            title=clean_title,
            is_group=bool(is_group),
            created_by=user["id"],
            member_ids=unique_members,
        )

    def list_messages(
        self,
        user: dict,
        chat_id: int,
        limit: int = 30,
        before_id: int | None = None,
        after_id: int | None = None,
        query_text: str | None = None,
    ) -> list[dict]:
        """Возвращает сообщения чата после проверки прав доступа"""
        self._ensure_chat_access(user, chat_id)
        safe_limit = max(1, min(int(limit), 100))
        clean_query = (query_text or "").strip() or None
        return self._messages.list_by_chat(
            chat_id=chat_id,
            limit=safe_limit,
            before_id=before_id,
            after_id=after_id,
            query_text=clean_query,
        )

    def send_message(self, user: dict, chat_id: int, content: str) -> dict:
        """Проверяет доступ к чату и длину текста, после чего сохраняет сообщение"""
        self._ensure_chat_access(user, chat_id)
        clean_content = (content or "").strip()
        if not clean_content:
            raise ValidationError("Сообщение не может быть пустым...")
        if len(clean_content) > 2000:
            raise ValidationError("Сообщение не должно превышать 2000 символов.")
        return self._messages.create(chat_id=chat_id, sender_id=user["id"], content=clean_content)

    def edit_message(self, user: dict, message_id: int, content: str) -> dict:
        """Редактирует сообщение, если пользователь его автор / администратор"""
        self._require_member_role(user)
        message = self._messages.get_by_id(message_id)
        if not message:
            raise NotFoundError("Сообщение не найдено.")

        is_owner = message["sender_id"] == user["id"]
        is_admin = user.get("role") == "admin"
        if not (is_owner or is_admin):
            raise PermissionError("Редактировать можно только своё сообщение.")

        clean_content = (content or "").strip()
        if not clean_content:
            raise ValidationError("Текст сообщения не может быть пустым...")
        if len(clean_content) > 2000:
            raise ValidationError("Сообщение не должно превышать 2000 символов.")

        updated = self._messages.update_content(message_id=message_id, content=clean_content)
        if not updated:
            raise NotFoundError("Сообщение не найдено.")
        return updated

    def delete_message(self, user: dict, message_id: int) -> None:
        """Удаляет сообщение, если пользователь его автор / администратор"""
        self._require_member_role(user)
        message = self._messages.get_by_id(message_id)
        if not message:
            raise NotFoundError("Сообщение не найдено.")

        is_owner = message["sender_id"] == user["id"]
        is_admin = user.get("role") == "admin"
        if not (is_owner or is_admin):
            raise PermissionError("Удалить можно только своё сообщение.")

        self._messages.delete(message_id)

    @staticmethod
    def _require_member_role(user: dict) -> None:
        """Проверяет, что пользователь активен и имеет роль 'user' 'admin' (не 'guest')"""
        if not user or user.get("is_blocked"):
            raise PermissionError("Доступ запрещён.")
        if user.get("role") not in ("user", "admin"):
            raise PermissionError("Гостевой аккаунт не имеет доступа к чатам.")

    def _ensure_chat_access(self, user: dict, chat_id: int) -> None:
        """Проверяет существование чата и право пользователя на доступ"""
        self._require_member_role(user)
        chat = self._chats.get_by_id(chat_id)
        if not chat:
            raise NotFoundError("Чат не найден")
        if user.get("role") != "admin" and not self._chats.is_member(chat_id, user["id"]):
            raise PermissionError("Вы не являетесь участником этого чата.")