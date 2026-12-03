from datetime import datetime
from flask import Flask, jsonify, render_template
from flask.json.provider import DefaultJSONProvider

from config import Config
from db.connection import Database
from repositories import ChatsRepository, MessagesRepository, RolesRepository, UsersRepository
from routes import auth_bp, chats_bp, messages_bp
from services.auth_service import AuthService
from services.chat_service import ChatService
from services.exceptions import AppError

# Загружаем конфигурацию и объект управления подключаем к БД
config = Config()
db = Database(config.database_dsn)


class ISOJSONProvider(DefaultJSONProvider):
    """объекты datetime образуем в строку формата ISO 8601 при формировании JSON-ответов"""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def create_app() -> Flask:
    """приложения Flask: связывает слои данных, сервисов, маршрутов и обработки ошибок"""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY

    # Подключаем JSON-провайдер для дат
    app.json_provider_class = ISOJSONProvider
    app.json = ISOJSONProvider(app)

    # Инициализация репозиториев (работа с PostgreSQL)
    roles_repo = RolesRepository(db)
    users_repo = UsersRepository(db)
    chats_repo = ChatsRepository(db)
    messages_repo = MessagesRepository(db)

    # Инициализация сервисов (логика, валидация, права доступа)
    app.config["auth_service"] = AuthService(
        users_repo=users_repo,
        roles_repo=roles_repo,
    )
    app.config["chat_service"] = ChatService(
        chats_repo=chats_repo,
        messages_repo=messages_repo,
        users_repo=users_repo,
    )

    # Регистрация Blueprint-модулей REST API
    app.register_blueprint(auth_bp)
    app.register_blueprint(chats_bp)
    app.register_blueprint(messages_bp)

    # Единый обработчик доменных исключений
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return jsonify({"error": err.message}), err.status_code

    # Главная страница веб-интерфейса
    @app.get("/")
    def index():
        return render_template("index.html")

    # Проверка состояния сервера и подключения к БД
    @app.get("/api/health")
    def healthcheck():
        """Проверяет доступность веб-сервера и живое соединение с PostgreSQL"""
        try:
            db_ok = db.ping()
            return jsonify({"status": "ok", "db": db_ok}), 200
        except Exception as exc:
            return jsonify({"status": "error", "db": False, "detail": str(exc)}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=True)