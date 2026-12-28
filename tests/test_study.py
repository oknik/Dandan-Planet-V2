from datetime import datetime, timedelta
from io import BytesIO
from types import SimpleNamespace

import pytest
from PIL import Image

from study import limits


def policy(now, spans=(), start="", end="", daily=60, continuous=20):
    logs = [SimpleNamespace(started_at=now-timedelta(seconds=a), ended_at=now-timedelta(seconds=b))
            for a,b in spans]
    setting = SimpleNamespace(disabled_start=start, disabled_end=end,
                              daily_limit_minutes=daily, max_continuous_minutes=continuous)
    return limits(logs, setting, now)


def test_break_and_switching():
    now = datetime(2026, 12, 15, 4)
    assert policy(now, [(1250, 650), (600, 0)])["reason"] == "rest"
    assert policy(now, [(1799, 599)])["reason"] == "rest"
    assert policy(now, [(1800, 600)])["remaining_ms"] == 1200000
    assert policy(now, [(1200, 600), (900, 300)], daily=15)["reason"] == "daily"
    assert policy(now, [(1200, 600), (900, 300)], daily=16)["remaining_ms"] == 60000


def test_rest_lasts_ten_minutes_after_the_limit():
    now = datetime(2026, 12, 15, 4)
    assert policy(now, [(1200, 0)])["resume"] == "2026-12-15 12:10:00"


def test_beijing_midnight():
    now = datetime(2026, 12, 15, 16)
    assert policy(now, [(1200, 0)], daily=20)["reason"] == "rest"
    assert policy(now, [(600, 0)], daily=20)["remaining_ms"] == 600000
    assert policy(now, [(2100, 600)], daily=20)["remaining_ms"] == 1200000
    for hour, expected in [(12, ""), (13, "disabled"), (18, "disabled"), (23, "")]:
        assert policy(now.replace(hour=hour), start="21:00", end="07:00")["reason"] == expected
    assert policy(now.replace(hour=12, minute=59), start="21:00", end="07:00")["remaining_ms"] == 60000
    assert policy(now.replace(hour=5), start="13:00", end="14:00")["reason"] == "disabled"


def test_count_tap_is_observation(client):
    c, auth, parent = client
    route = "/parent/study-sync"
    start = c.post(route, headers=auth, json={}).json["response"]["server_ms"]
    row = dict(start=start, id="tap", kind="count_tap", label="小鸡 · 3 个")
    result = c.post(route, headers=auth, json={"items":[row, row]}).json["response"]
    assert "server_ms" in result
    events = c.get("/parent/overview", headers=parent).json["response"]["events"]
    assert [event["title"] for event in events] == ["逐一点数"]


def test_sync(client):
    c, auth, parent = client
    route = "/parent/study-sync"
    assert c.post(route, json={}).status_code == 401
    assert c.get("/parent/overview", headers=auth).status_code == 401
    assert c.patch("/parent/settings", headers=parent, json=dict(disabled_start="21:00")).status_code == 400
    assert c.patch("/parent/settings", headers=parent, json=dict(
        daily_limit_minutes=1, max_continuous_minutes=1)).status_code == 200
    start = c.post(route, headers=auth, json={}).json["response"]["server_ms"] - 65000
    row = dict(start=start, id="abc", elapsed=15000, kind="math", label="比较大小")
    for elapsed in (15000, 60000, 15000):
        row.update(elapsed=elapsed)
        result = c.post(route, headers=auth, json={"items":[row]}).json["response"]
    # This may straddle Beijing midnight.
    if (datetime.utcnow() + timedelta(hours=8)).time() >= datetime.min.replace(minute=2).time():
        assert result["reason"] == "daily"
    else:
        assert result["reason"] in ("rest", "daily")
    assert result["recap"] == {"drawing":0,"read":0,"replay":0}
    overview = c.get("/parent/overview", headers=parent).json["response"]
    assert overview["summary"]["sessions"] == 1
    assert overview["logs"][0]["duration_seconds"] == 60


def test_real_sketch(client, tmp_path):
    c, auth, parent = client
    from sketch_templates import build_template_images
    def upload(img):
        buf = BytesIO()
        img.save(buf, "PNG")
        buf.seek(0)
        return c.post("/sketch/upload_image", headers=auth, data={"file": (buf, "x.png")}).json
    assert upload(Image.new("RGB", (128,128), "white"))["empty"]
    drawing = upload(build_template_images()[0][1])
    assert len(set(x["entag"] for x in drawing["candidates"])) == 3
    assert isinstance(drawing["uncertain"], bool)
    assert all(c.get(x["image_path"]).status_code == 200 for x in drawing["candidates"])
    assert not list(tmp_path.glob("*.png"))
    start = c.post("/parent/study-sync", headers=auth, json={}).json["response"]["server_ms"]
    items = [dict(id=k, kind=k, label="鱼", start=start, drawing_id=drawing["drawing_id"])
             for k in ("confirm", "replay")]
    for _ in range(2):
        assert c.post("/parent/study-sync", headers=auth, json=dict(items=items)).status_code == 200
    info = c.get("/parent/overview", headers=parent).json["response"]
    art = c.get("/sketch/gallery", headers=auth).json["items"][0]
    assert art["cn"] == "鱼" and art["image"].startswith("data:image/png;base64,")
    assert len(info["events"]) == 3
    assert info["summary"]["sessions"] == 0
    assert any(row["image"].startswith("data:image/png") for row in info["events"])
    assert c.get("/parent/report.pdf", headers=parent).data.startswith(b"%PDF")


@pytest.mark.parametrize("scores, uncertain", [((.52,.31), True), ((.88,.86), True), ((.90,.68), False)])
def test_uncertainty(client, monkeypatch, scores, uncertain):
    from sketch import recognizer
    c, auth, _ = client
    monkeypatch.setattr(recognizer, "candidates", lambda _: [
        ("fish", "鱼", scores[0]), ("sun", "太阳", scores[1]), ("apple", "苹果", .25)])
    buf = BytesIO()
    Image.new("RGB", (20, 20), "black").save(buf, "PNG")
    buf.seek(0)
    res = c.post("/sketch/upload_image", headers=auth, data={"file": (buf, "test.png")})
    assert res.json["uncertain"] is uncertain



def test_resume_renews_at_most_once_a_day(client, monkeypatch):
    import auth
    from database import db
    from models import ChildDevice

    c, _, _ = client
    creds = dict(phone_number="13800000000", password="13800000000")
    key = c.post("/auth/login", json=creds).json["response"]["device_key"]
    header = {"X-Child-Device": key}
    def expiry():
        return db.session.get(ChildDevice, auth._digest(key)).expires

    original = expiry()
    for elapsed in (10, 86399, 86400, 86401):
        now = original - auth.DEVICE_TTL + elapsed
        monkeypatch.setattr(auth, "time", SimpleNamespace(time=lambda: now))
        assert c.post("/auth/child-resume", headers=header).status_code == 200
        assert expiry() == original + (86400 if elapsed >= 86400 else 0)


def test_child_device_and_active_seconds(client):
    c, _, parent = client
    creds = dict(phone_number="13800000000", password="13800000000")
    device = c.post("/auth/login", json=creds).json["response"]["device_key"]
    header = {"X-Child-Device": device}
    assert c.post("/auth/child-resume").status_code == 401
    assert c.get("/parent/overview", headers=header).status_code == 401
    data = c.post("/auth/child-resume", headers=header).json["response"]
    auth = {"X-Study-Token":data["study_token"]}
    now = c.post("/parent/study-sync", headers=auth, json={}).json["response"]["server_ms"]
    for elapsed in (60000, 90000):
        item = dict(start=now-91000, elapsed=elapsed, active=60000, kind="math", label="数数", id="act")
        assert c.post("/parent/study-sync", headers=auth, json={"items":[item]}).status_code == 200
    log = c.get("/parent/overview", headers=parent).json["response"]["logs"][0]
    assert (log["duration_seconds"], log["active_seconds"]) == (90,60)
    assert c.post("/auth/child-forget", headers=header).status_code == 200
    assert c.post("/auth/child-resume", headers=header).status_code == 401


def test_password_revokes_resume(client):
    c, _, _ = client
    creds = dict(phone_number="13800000000", password="13800000000")
    device = c.post("/auth/login", json=creds).json["response"]["device_key"]
    from models import User
    from database import db
    User.query.first().set_password("new-test-password")
    db.session.commit()
    assert c.post("/auth/child-resume", headers={"X-Child-Device": device}).status_code == 401




def test_today_cards_use_previous_days_and_real_actions(client):
    from database import db
    from models import Child, StudyLog, StudyEvent
    from study import today_choices
    c, auth, _ = client
    assert c.get("/parent/today").status_code == 401
    assert len(c.get("/parent/today", headers=auth).json["response"]["cards"]) == 3
    child = Child.query.first()
    now = datetime(2026, 12, 16, 2)
    for i, kind in enumerate(["reading", "english", "chinese", "math", "draw"]):
        db.session.add(StudyLog(child_id=child.id, started_at=now-timedelta(days=1),
                                study_type=kind, content_name=kind, duration_seconds=60*i))
    first = today_choices(child.id, now)
    kinds = [card["kind"] for card in first["cards"]]
    assert kinds[:2] == ["draw","reading"]
    assert len(set(kinds)) == 3
    assert not any(card["done"] for card in first["cards"])
    for kind in ["drawing","read","math_done","write_done","replay"]:
        db.session.add(StudyEvent(child_id=child.id, kind=kind, event_id=kind,
                                  label="cloudy", created_at=now))
    db.session.add(StudyLog(child_id=child.id, started_at=now, study_type="english",
                            content_name="english", duration_seconds=9999))
    after = today_choices(child.id, now)
    assert all(card["done"] for card in after["cards"])
    assert kinds == [card["kind"] for card in after["cards"]]
    assert not any(card["done"] for card in today_choices(child.id, now.replace(hour=16))["cards"])


def test_gallery_scopes_art_and_names_to_child(client):
    from database import db
    from models import User, Child, StudyEvent
    from study import issue_study_token
    c, auth, _ = client
    url = "/sketch/gallery"
    assert c.get(url).status_code == 401
    one = Child.query.first()
    other = User(username="other", phone_number="18900000111")
    other.set_password("testpassword")
    db.session.add(other)
    db.session.flush()
    other_auth = {"X-Study-Token": issue_study_token(other.id)}
    for i in range(13):
        db.session.add(StudyEvent(child_id=one.id,kind="drawing",event_id=str(i),
            drawing_id=str(i), label="unconfirmed", thumbnail=b"art", created_at=datetime.utcnow()))
    db.session.add(StudyEvent(child_id=one.id,kind="confirm",event_id="confirmation",
        drawing_id="12",label="苹果 · apple",created_at=datetime.utcnow()))
    db.session.commit()
    first = c.get(url,headers=auth).json
    assert len(first["items"]) == 12
    assert first["items"][0]["cn"] == "苹果" and first["items"][0]["en"] == "apple"
    assert first["items"][1]["cn"] == ""
    second = c.get(url,headers=auth,query_string={"before":first["before"]}).json
    assert [x["id"] for x in second["items"]] == ["0"] and second["before"] is None
    assert not c.get(url,headers=other_auth).json["items"]


def test_personal_book_device_access(client, tmp_path, monkeypatch):
    import app
    c, headers, _ = client
    monkeypatch.setattr(app, "BASE_DIR", tmp_path)
    folder = tmp_path / "data/private-fox/C0006725"
    folder.mkdir(parents=True)
    (folder / "p-01.jpg").write_bytes(b"cover")
    url = "/personal-books/C0006725/p-01.jpg"
    remote = {"REMOTE_ADDR": "192.168.1.12"}
    assert c.get(url).status_code == 200
    assert c.get(url, headers=headers, environ_overrides=remote).status_code == 404
    monkeypatch.setattr(c.application, "debug", True)
    assert c.get(url, environ_overrides=remote).status_code == 404
    assert c.get(url, headers=headers, environ_overrides=remote).data == b"cover"
