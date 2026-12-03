from flask import Blueprint, current_app, jsonify, request, session

from services.exceptions import AuthError

chats_bp = Blueprint("chats", __name__, url_prefix="/api/chats")


def _require_current_user() -> dict:
    """Проверяет наличие активной сессии и возвращает пользователя"""
    user_id = session.get("user_id")
    if not user_id:
        raise AuthError("Требуется авторизация.")
    return current_app.config["auth_service"].get_active_user(int(user_id))


def _get_chat_service():
    """Получает экземпляр ChatService из приложения"""
    return current_app.config["chat_service"]


@chats_bp.get("")
def list_chats():
    """Возвращает список чатов текущего пользователя"""
    user = _require_current_user()
    search = request.args.get("search")
    chats = _get_chat_service().list_chats(user=user, search=search)
    return jsonify({"chats": chats}), 200


@chats_bp.post("")
def create_chat():
    """Создаёт личный или групповой чат"""
    user = _require_current_user()
    data = request.get_json(silent=True) or {}
    raw_members = data.get("member_ids") or []
    member_ids = [int(mid) for mid in raw_members]

    chat = _get_chat_service().create_chat(
        user=user,
        title=data.get("title"),
        is_group=bool(data.get("is_group", False)),
        member_ids=member_ids,
    )
    return jsonify({"chat": chat}), 201