import pytest
from services.auth_service import AuthService
from services.chat_service import ChatService
from services.exceptions import PermissionError, ValidationError


class FakeRolesRepo:
    def get_by_name(self, name: str):
        return {"id": 2, "name": "user"} if name == "user" else None


class FakeUsersRepo:
    def __init__(self):
        self.users = {
            1: {"id": 1, "email": "alice@example.com", "username": "alice", "role": "user", "is_blocked": False},
            2: {"id": 2, "email": "max@example.com", "username": "max", "role": "user", "is_blocked": False},
            3: {"id": 3, "email": "admin@example.com", "username": "admin", "role": "admin", "is_blocked": False},
        }

    def get_by_id(self, user_id: int):
        return self.users.get(user_id)

    def get_by_email(self, email: str):
        return next((u for u in self.users.values() if u["email"] == email.lower()), None)

    def get_by_username(self, username: str):
        return next((u for u in self.users.values() if u["username"] == username), None)

    def create(self, email: str, username: str, password_hash: str, role_id: int):
        new_id = max(self.users.keys()) + 1
        record = {
            "id": new_id,
            "email": email,
            "username": username,
            "password_hash": password_hash,
            "role_id": role_id,
            "is_blocked": False,
        }
        self.users[new_id] = record
        return record


class FakeChatsRepo:
    def __init__(self):
        self.chats = {10: {"id": 10, "title": "General", "is_group": True, "created_by": 1}}
        self.members = {(10, 1), (10, 3)}

    def get_by_id(self, chat_id: int):
        return self.chats.get(chat_id)

    def is_member(self, chat_id: int, user_id: int) -> bool:
        return (chat_id, user_id) in self.members

    def create_with_members(self, title, is_group, created_by, member_ids):
        return {"id": 20, "title": title, "is_group": is_group, "created_by": created_by}


class FakeMessagesRepo:
    def __init__(self):
        self.items = {
            100: {"id": 100, "chat_id": 10, "sender_id": 1, "content": "Hello", "is_edited": False}
        }

    def get_by_id(self, message_id: int):
        return self.items.get(message_id)

    def create(self, chat_id: int, sender_id: int, content: str):
        msg = {"id": 101, "chat_id": chat_id, "sender_id": sender_id, "content": content, "is_edited": False}
        self.items[101] = msg
        return msg

    def update_content(self, message_id: int, content: str):
        self.items[message_id]["content"] = content
        self.items[message_id]["is_edited"] = True
        return self.items[message_id]

    def delete(self, message_id: int) -> bool:
        return self.items.pop(message_id, None) is not None


def test_register_validation_error():
    auth = AuthService(FakeUsersRepo(), FakeRolesRepo())
    with pytest.raises(ValidationError):
        auth.register("bad-email", "ok_user", "123456")
    with pytest.raises(ValidationError):
        auth.register("valid@example.com", "ok_user", "123")


def test_chat_rbac_and_message_permissions():
    users = FakeUsersRepo()
    chat_service = ChatService(FakeChatsRepo(), FakeMessagesRepo(), users)

    # Пользователь max (id=2) не состоит в чате 10
    with pytest.raises(PermissionError):
        chat_service.send_message(users.get_by_id(2), 10, "Hi")

    # Редактировать сообщение пользователя 1 может только автор или admin
    with pytest.raises(PermissionError):
        chat_service.edit_message(users.get_by_id(2), 100, "Hacked")

    updated = chat_service.edit_message(users.get_by_id(3), 100, "Moderated")
    assert updated["is_edited"] is True
    assert updated["content"] == "Moderated"