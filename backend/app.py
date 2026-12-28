import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, send_from_directory, request, abort

from database import db
from models import Child, User


BASE_DIR = Path(__file__).resolve().parent


def _database_url() -> str:
    """Return the configured database URL, defaulting to a local SQLite file."""
    configured_url = os.getenv("DANDAN_DATABASE_URL")
    if configured_url:
        return configured_url

    database_path = Path(
        os.getenv("DANDAN_DB_PATH", str(BASE_DIR / "data" / "se_project.db"))
    ).expanduser()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{database_path.as_posix()}"


def _register_blueprints(app: Flask) -> None:
    import auth
    import hanzi_learning
    import math_learning
    import parent_center
    import sketch
    import tts

    app.register_blueprint(tts.bp, url_prefix="/tts")
    app.register_blueprint(hanzi_learning.bp, url_prefix="/hanzi")
    app.register_blueprint(math_learning.bp, url_prefix="/math")
    app.register_blueprint(auth.bp, url_prefix="/auth")
    app.register_blueprint(sketch.bp, url_prefix="/sketch")
    app.register_blueprint(parent_center.bp, url_prefix="/parent")


def _drop_sqlite_username_unique_constraint() -> None:
    """Rebuild existing SQLite users table if it still enforces UNIQUE(username)."""
    if db.engine.dialect.name != "sqlite":
        return

    db.session.remove()
    raw_conn = db.engine.raw_connection()
    try:
        cursor = raw_conn.cursor()
        indexes = cursor.execute("PRAGMA index_list('users')").fetchall()
        has_unique_username = False
        for idx in indexes:
            idx_name, is_unique = idx[1], idx[2]
            if is_unique:
                cols = [
                    row[2]
                    for row in cursor.execute(f"PRAGMA index_info('{idx_name}')").fetchall()
                ]
                if cols == ["username"]:
                    has_unique_username = True
                    break

        if not has_unique_username:
            return

        cursor.execute("PRAGMA foreign_keys = OFF")
        cursor.execute("BEGIN")
        cursor.execute(
            """
            CREATE TABLE users_new (
                id INTEGER NOT NULL,
                username VARCHAR(100) NOT NULL,
                stars INTEGER,
                password_hash VARCHAR(128) NOT NULL,
                phone_number VARCHAR(11) NOT NULL,
                avatar VARCHAR(255),
                level INTEGER,
                PRIMARY KEY (id),
                UNIQUE (phone_number)
            )
            """
        )
        cursor.execute(
            """
            INSERT INTO users_new (id, username, stars, password_hash, phone_number, avatar, level)
            SELECT id, username, stars, password_hash, phone_number, avatar, level
            FROM users
            """
        )
        cursor.execute("DROP TABLE users")
        cursor.execute("ALTER TABLE users_new RENAME TO users")
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()


def _seed_default_user() -> None:
    existing_user = User.query.filter_by(phone_number="13800000000").first()
    if existing_user:
        if not Child.query.filter_by(user_id=existing_user.id).first():
            db.session.add(
                Child(
                    user_id=existing_user.id,
                    birthdate=date(2021, 1, 1),
                    gender="male",
                )
            )
            db.session.commit()
        return

    user = User(
        username="cyy",
        phone_number="13800000000",
    )
    user.set_password("13800000000")
    db.session.add(user)
    db.session.commit()
    db.session.add(
        Child(
            user_id=user.id,
            birthdate=date(2021, 1, 1),
            gender="male",
        )
    )
    db.session.commit()


def create_app(*_args, **_kwargs) -> Flask:
    app = Flask(__name__)
    upload_folder = Path(
        os.getenv("DANDAN_UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    ).expanduser()
    audio_folder = BASE_DIR / "audio"
    upload_folder.mkdir(parents=True, exist_ok=True)
    audio_folder.mkdir(parents=True, exist_ok=True)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=_database_url(),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ECHO=os.getenv("DANDAN_SQL_ECHO", "0") == "1",
        UPLOAD_FOLDER=str(upload_folder),
        AUDIO_FOLDER=str(audio_folder),
        ALLOWED_EXTENSIONS={"png", "jpg", "jpeg", "gif", "webp"},
    )
    db.init_app(app)
    _register_blueprints(app)

    @app.after_request
    def add_local_headers(response):
        response.headers.setdefault("Access-Control-Allow-Origin", "*")
        response.headers.setdefault("Access-Control-Allow-Headers", "Content-Type, Authorization")
        response.headers.setdefault("Access-Control-Allow-Methods", "GET,POST,PATCH,OPTIONS")
        return response

    @app.get("/personal-books/<code>/<filename>")
    def personal_book(code, filename):
        # The simulator can connect to the computer's own interface IP.
        # Use the actual socket endpoints, never Host or forwarded headers.
        sock = request.environ.get("werkzeug.socket")
        if request.remote_addr not in {"127.0.0.1", "::1"} and not (
            sock and sock.getpeername()[0] == sock.getsockname()[0]
        ):
            from study import study_user
            if not app.debug or study_user() is None:
                abort(404)
        if code not in {"C0006725", "C0006760", "C0006757", "C0006756",
                        "C0005738", "C0005739", "C0005740",
                        "C0003752", "C0003491", "C0003475", "C0005009"}:
            abort(404)
        if filename != "lines.json" and filename not in {f"p-{n:02}.jpg" for n in range(1, 15)}:
            abort(404)
        return send_from_directory(BASE_DIR / "data" / "private-fox" / code, filename)

    @app.get("/health")
    def health_check():
        return jsonify({"status": "ok"})

    @app.get("/audio/<path:filename>")
    def audio_file(filename):
        return send_from_directory(app.config["AUDIO_FOLDER"], filename)

    @app.get("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    with app.app_context():
        db.create_all()
        _drop_sqlite_username_unique_constraint()
        _seed_default_user()

        if os.getenv("DANDAN_SEED_DATA", "1") == "1":
            from seed_data import seed_all

            seed_all()

    return app


app = create_app()


if __name__ == "__main__":
    host = os.getenv("DANDAN_HOST", "0.0.0.0")
    port = int(os.getenv("DANDAN_PORT", "8000"))
    debug = os.getenv("DANDAN_DEBUG", "1") == "1"
    app.run(host=host, port=port, debug=debug)
