import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DANDAN_DATABASE_URL", "sqlite://")
    monkeypatch.setenv("DANDAN_UPLOAD_FOLDER", str(tmp_path))
    monkeypatch.setenv("DANDAN_SEED_DATA", "0")
    from app import create_app
    from parent_center import _issue_token
    app = create_app()
    app.testing = True
    with app.test_client() as c:
        creds = dict(phone_number="13800000000", password="13800000000")
        token = c.post("/auth/login", json=creds).json["response"]["study_token"]
        parent = {"Authorization": "Bearer " + _issue_token(1)[0]}
        # New accounts rest at night by default. Tests must also pass at night.
        c.patch("/parent/settings", headers=parent, json=dict(disabled_start="", disabled_end=""))
        yield c, {"X-Study-Token": token}, parent
