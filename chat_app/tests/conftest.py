import pytest
from app import create_app


@pytest.fixture
def app():
    """Создает экземпляр Flask-приложения"""
    flask_app = create_app()
    flask_app.config.update(TESTING=True)
    return flask_app


@pytest.fixture
def client(app):
    """Возвращает HTTP-клиент Flask с поддержкой сессий"""
    return app.test_client()