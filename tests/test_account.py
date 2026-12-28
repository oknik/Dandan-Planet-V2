import time
from datetime import datetime, timedelta

import pytest

PHONE = "13800000001"


def send_code(c, phone=PHONE):
    c.post("/auth/send_verification", json=dict(phone_number=phone))
    from models import VerificationCode
    return VerificationCode.query.filter_by(phone_number=phone).one().code


def register(c, **changes):
    version = c.get("/auth/child-rules").json["response"]["version"]
    form = dict(username="睿睿", password="secret1", birthdate="2022-05-01", gender="male",
                phone_number=PHONE, code=send_code(c), consent_version=version)
    form.update(changes)
    return c.post("/auth/register", json={k: v for k, v in form.items() if v is not None})


def can_login(c, password, phone="13800000000"):
    return c.post("/auth/login", json=dict(phone_number=phone, password=password)).status_code == 200


# F1.3
def reset(c, **data):
    return c.post("/auth/retrieve", json=dict(phone_number="13800000000", password="changed1", **data))


def test_reset_password_without_code_is_refused(client):
    c, _, _ = client
    send_code(c, "13800000000")
    assert reset(c).status_code == 400
    assert not can_login(c, "changed1")


def test_reset_password_with_wrong_code_is_refused(client):
    c, _, _ = client
    code = send_code(c, "13800000000")
    assert reset(c, code="000000" if code != "000000" else "111111").status_code == 400
    assert not can_login(c, "changed1")


def test_reset_password_with_code_of_another_phone_is_refused(client):
    c, _, _ = client
    assert reset(c, code=send_code(c, PHONE)).status_code == 404
    assert not can_login(c, "changed1")


def test_reset_password_with_expired_code_is_refused(client):
    from database import db
    from models import VerificationCode
    c, _, _ = client
    code = send_code(c, "13800000000")
    VerificationCode.query.one().expiry_time = int(time.time()) - 1
    db.session.commit()
    assert reset(c, code=code).status_code == 400
    assert not can_login(c, "changed1")


def test_reset_code_works_once(client):
    c, _, _ = client
    code = send_code(c, "13800000000")
    assert reset(c, code=code).status_code == 200
    assert can_login(c, "changed1")
    again = c.post("/auth/retrieve", json=dict(phone_number="13800000000", password="changed2", code=code))
    assert again.status_code == 404
    assert can_login(c, "changed1")


# F1.7
def test_child_rules_cover_required_topics(client):
    c, _, _ = client
    rules = c.get("/auth/child-rules").json["response"]
    text = "".join(s["title"] + s["body"] for s in rules["sections"])
    assert rules["version"]
    for topic in ("目的", "收集", "期限", "更正", "删除", "保护", "不同意", "投诉"):
        assert topic in text
    assert "2634155@tongji.edu.cn" in rules["sections"][-1]["body"]
    assert "待填写" not in text
    assert "存储地点" not in text


@pytest.mark.parametrize("version", [None, "", "old"])
def test_no_account_without_current_consent(client, version):
    from models import GuardianConsent, User
    c, _, _ = client
    assert register(c, consent_version=version).status_code == 400
    assert not User.query.filter_by(phone_number=PHONE).first()
    assert not GuardianConsent.query.first()


def test_registration_keeps_consent_record(client):
    from models import GuardianConsent, User
    c, _, _ = client
    assert register(c).status_code == 201
    record = GuardianConsent.query.one()
    assert record.user_id == User.query.filter_by(phone_number=PHONE).one().id
    assert record.version == c.get("/auth/child-rules").json["response"]["version"]
    assert abs(datetime.utcnow() - record.agreed_at) < timedelta(minutes=1)


# F9.8
def new_parent(c):
    from models import User
    from parent_center import _issue_token
    assert register(c).status_code == 201
    user = User.query.filter_by(phone_number=PHONE).one()
    return {"Authorization": "Bearer " + _issue_token(user.id)[0]}


def test_new_account_rests_at_night_by_default(client):
    c, _, _ = client
    settings = c.get("/parent/overview", headers=new_parent(c)).json["response"]["settings"]
    assert (settings["disabled_start"], settings["disabled_end"]) == ("22:00", "06:00")


def test_parent_can_cancel_default_night_rest(client):
    c, _, _ = client
    parent = new_parent(c)
    saved = c.patch("/parent/settings", headers=parent, json=dict(disabled_start="", disabled_end=""))
    assert saved.status_code == 200
    settings = c.get("/parent/overview", headers=parent).json["response"]["settings"]
    assert (settings["disabled_start"], settings["disabled_end"]) == ("", "")


# F10.9
def suggestions(c, parent):
    return c.get("/parent/overview", headers=parent).json["response"]["suggestions"]


def add_log(kind, days_ago, seconds):
    from database import db
    from models import Child, StudyLog
    start = datetime.utcnow() - timedelta(days=days_ago)
    db.session.add(StudyLog(child_id=Child.query.first().id, study_type=kind, content_name=kind,
                            started_at=start, ended_at=start + timedelta(seconds=seconds),
                            duration_seconds=seconds))
    db.session.commit()


def test_offscreen_ideas_follow_recent_interest(client):
    from parent_center import OFFSCREEN_IDEAS
    c, _, parent = client
    add_log("reading", 20, 9000)
    add_log("draw", 2, 600)
    ideas = [s for s in suggestions(c, parent) if s.startswith("离开屏幕玩一玩")]
    assert len(ideas) == 1
    assert any(idea in ideas[0] for idea in OFFSCREEN_IDEAS["draw"])


def test_no_offscreen_idea_without_recent_activity(client):
    c, _, parent = client
    add_log("reading", 20, 9000)
    assert not any(s.startswith("离开屏幕玩一玩") for s in suggestions(c, parent))


def test_every_module_has_offscreen_ideas():
    from parent_center import OFFSCREEN_IDEAS, _STUDY_TYPE_LABELS
    assert set(OFFSCREEN_IDEAS) == set(_STUDY_TYPE_LABELS)
    assert all(OFFSCREEN_IDEAS.values())


# C9, PR-3
@pytest.mark.parametrize("gender", [None, ""])
def test_gender_is_optional(client, gender):
    c, _, _ = client
    assert register(c, gender=gender).status_code == 201
    from models import User
    from parent_center import _issue_token
    user = User.query.filter_by(phone_number=PHONE).one()
    parent = {"Authorization": "Bearer " + _issue_token(user.id)[0]}
    profile = c.get("/parent/overview", headers=parent).json["response"]["profile"]
    assert profile["child_gender"] == ""


def test_invalid_gender_is_still_refused(client):
    c, _, _ = client
    assert register(c, gender="other").status_code == 400


def test_parent_can_clear_gender(client):
    c, _, parent = client
    saved = c.patch("/parent/profile", headers=parent, json=dict(child_gender=""))
    assert saved.status_code == 200
    assert saved.json["response"]["profile"]["child_gender"] == ""


def test_report_hides_middle_of_phone_number(client, monkeypatch):
    import reportlab.platypus as platypus
    c, _, parent = client
    texts = []

    class Recorder(platypus.Paragraph):
        def __init__(self, text, *args, **kwargs):
            texts.append(text)
            super().__init__(text, *args, **kwargs)

    monkeypatch.setattr(platypus, "Paragraph", Recorder)
    assert c.get("/parent/report.pdf", headers=parent).status_code == 200
    assert "138****0000" in "".join(texts)
    assert "13800000000" not in "".join(texts)
