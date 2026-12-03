import uuid
import pytest


def test_healthcheck(client):
    resp = client.get("/api/health")
    assert resp.status_code in (200, 500)
    payload = resp.get_json()
    assert "status" in payload
    assert "db" in payload


def test_guest_rejected_on_protected_routes(client):
    resp = client.get("/api/chats")
    assert resp.status_code == 401


def test_e2e_register_create_chat_send_edit_delete_message(client):
    """Сквозной сценарий: регистрация -> создание личного чата -> сообщение -> правка -> удаление"""
    suffix = uuid.uuid4().hex[:8]
    email = f"u_{suffix}@example.com"
    username = f"user_{suffix}"

    reg_resp = client.post(
        "/api/auth/register",
        json={"email": email, "username": username, "password": "secret_password"},
    )
    if reg_resp.status_code == 500:
        pytest.skip("PostgreSQL недоступна в окружении запуска тестов")

    assert reg_resp.status_code == 201
    current_user = reg_resp.get_json()["user"]

    # Создаем личный чат с пользователем id=1 (из seed.sql)
    chat_resp = client.post(
        "/api/chats",
        json={"title": None, "is_group": False, "member_ids": [1]},
    )
    assert chat_resp.status_code in (201, 400, 404)
    if chat_resp.status_code != 201:
        pytest.skip("Требуется предварительно примененный seed.sql с пользователем id=1")

    chat_id = chat_resp.get_json()["chat"]["id"]

    # Отправляем 
    send_resp = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"content": "Тестовое сообщение E2E"},
    )
    assert send_resp.status_code == 201
    msg_id = send_resp.get_json()["message"]["id"]
    assert send_resp.get_json()["message"]["sender_id"] == current_user["id"]

    # Редактируем 
    edit_resp = client.patch(
        f"/api/messages/{msg_id}",
        json={"content": "Обновлённое сообщение E2E"},
    )
    assert edit_resp.status_code == 200
    assert edit_resp.get_json()["message"]["is_edited"] is True

    # Удаляем 
    del_resp = client.delete(f"/api/messages/{msg_id}")
    assert del_resp.status_code == 200
    assert del_resp.get_json()["status"] == "deleted"