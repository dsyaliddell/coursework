from flask import Blueprint, current_app, jsonify, request, session

from services.exceptions import AuthError, ValidationError

messages_bp = Blueprint("messages", __name__, url_prefix="/api")


def _require_current_user() -> dict:
    """Проверяет активную сессию"""
    user_id = session.get("user_id")
    if not user_id:
        raise AuthError("Требуется авторизация.")
    return current_app.config["auth_service"].get_active_user(int(user_id))


def _get_chat_service():
    """Получает экземпляр ChatService"""
    return current_app.config["chat_service"]


def _parse_optional_int(param_name: str) -> int | None:
    """Преобразует query-параметр в int или выбрасывает ValidationError"""
    raw = request.args.get(param_name)
    if raw is None or raw == "":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError(f"Параметр '{param_name}' должен быть целым числом") from exc


@messages_bp.get("/chats/<int:chat_id>/messages")
def list_messages(chat_id: int):
    """Возвращает сообщения чата"""
    user = _require_current_user()
    limit = _parse_optional_int("limit") or 30
    before_id = _parse_optional_int("before_id")
    after_id = _parse_optional_int("after_id")
    query_text = request.args.get("q")

    messages = _get_chat_service().list_messages(
        user=user,
        chat_id=chat_id,
        limit=limit,
        before_id=before_id,
        after_id=after_id,
        query_text=query_text,
    )
    return jsonify({"messages": messages}), 200


@messages_bp.post("/chats/<int:chat_id>/messages")
def send_message(chat_id: int):
    """Отправляет новое сообщение в указанный чат"""
    user = _require_current_user()
    data = request.get_json(silent=True) or {}
    message = _get_chat_service().send_message(
        user=user,
        chat_id=chat_id,
        content=data.get("content", ""),
    )
    return jsonify({"message": message}), 201


@messages_bp.patch("/messages/<int:message_id>")
def edit_message(message_id: int):
    """Редактирует сообщение"""
    user = _require_current_user()
    data = request.get_json(silent=True) or {}
    message = _get_chat_service().edit_message(
        user=user,
        message_id=message_id,
        content=data.get("content", ""),
    )
    return jsonify({"message": message}), 200


@messages_bp.delete("/messages/<int:message_id>")
def delete_message(message_id: int):
    """Удаляет сообщение"""
    user = _require_current_user()
    _get_chat_service().delete_message(user=user, message_id=message_id)
    return jsonify({"status": "deleted"}), 200