from flask import Blueprint, current_app, jsonify, request, session

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _get_auth_service():
    """Получает экземпляр AuthService из приложения"""
    return current_app.config["auth_service"]


@auth_bp.post("/register")
def register():
    """Регистрирует нового пользователя и сохраняет его id в сессии"""
    data = request.get_json(silent=True) or {}
    user = _get_auth_service().register(
        email=data.get("email", ""),
        username=data.get("username", ""),
        password=data.get("password", ""),
    )
    session["user_id"] = user["id"]
    return jsonify({"user": user}), 201


@auth_bp.post("/login")
def login():
    """Аутентифицирует пользователя по логину/email и паролю - открывает сессию"""
    data = request.get_json(silent=True) or {}
    user = _get_auth_service().login(
        login=data.get("login", ""),
        password=data.get("password", ""),
    )
    session["user_id"] = user["id"]
    return jsonify({"user": user}), 200


@auth_bp.post("/logout")
def logout():
    """Завершает текущую сессию пользователя"""
    session.pop("user_id", None)
    return jsonify({"status": "ok"}), 200


@auth_bp.get("/me")
def me():
    """Возвращает профиль текущего авторизованного пользователя или гостя"""
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"user": {"role": "guest", "is_blocked": False}}), 200
    user = _get_auth_service().get_active_user(int(user_id))
    return jsonify({"user": user}), 200