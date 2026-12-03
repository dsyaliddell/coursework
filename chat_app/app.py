from flask import Flask, jsonify
from config import Config
from db.connection import Database


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    cfg = config_class()
    app.config["SECRET_KEY"] = cfg.SECRET_KEY

    db = Database(cfg.database_dsn)
    app.extensions["db"] = db

    @app.get("/api/health")
    def healthcheck():
        """Возвращает статус и результат проверки соединения с PostgreSQL"""
        try:
            with db.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok;")
                    row = cur.fetchone()
            return jsonify({"status": "ok", "db": row is not None and row["ok"] == 1}), 200
        except Exception as exc:
            return jsonify({"status": "error", "detail": str(exc)}), 500

    return app


app = create_app()

if __name__ == "__main__":
    cfg = Config()
    app.run(host=cfg.HOST, port=cfg.PORT, debug=True)