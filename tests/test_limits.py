"""Q4.4: five failures in a row block that account for ten minutes."""
from types import SimpleNamespace
import re
import time

import pytest

PHONE = "13800000000"


def login(c, password=PHONE, phone=PHONE):
    return c.post("/auth/login", json=dict(phone_number=phone, password=password)).status_code


def send_code(c, phone=PHONE):
    from models import VerificationCode
    c.post("/auth/send_verification", json=dict(phone_number=phone))
    return VerificationCode.query.filter_by(phone_number=phone).one().code


def code_login(c, code):
    return c.post("/auth/login_with_code", json=dict(phone_number=PHONE, code=code)).status_code


def verify(c, right):
    challenge = c.post("/parent/challenge", json=dict(phone_number=PHONE)).json["response"]["challenge"]
    a, op, b = re.search(r"(\d+) (.) (\d+)", challenge["question"]).groups()
    answer = int(a) * int(b) if op == "×" else int(a) // int(b)
    return c.post("/parent/verify", json=dict(phone_number=PHONE, challenge_id=challenge["id"],
                                              answer=str(answer if right else answer + 1))).status_code


def later(monkeypatch, seconds):
    import attempts
    now = time.time() + seconds
    monkeypatch.setattr(attempts, "time", SimpleNamespace(time=lambda: now))


def test_login_is_blocked_after_five_failures(client):
    c, _, _ = client
    assert [login(c, "wrong") for _ in range(5)] == [401, 401, 401, 401, 429]
    assert login(c) == 429


def test_block_ends_after_ten_minutes(client, monkeypatch):
    c, _, _ = client
    for _ in range(5):
        login(c, "wrong")
    later(monkeypatch, 590)
    assert login(c) == 429
    later(monkeypatch, 601)
    assert login(c, "wrong") == 401
    assert login(c) == 200


def test_success_resets_the_count(client):
    c, _, _ = client
    for _ in range(2):
        assert [login(c, "wrong") for _ in range(4)] == [401] * 4
        assert login(c) == 200


def test_block_applies_to_one_account(client):
    c, _, _ = client
    for _ in range(5):
        login(c, "wrong", "13800000009")
    assert login(c, "wrong", "13800000009") == 429
    assert login(c) == 200


def test_new_code_does_not_reset_failed_codes(client):
    c, _, _ = client
    for _ in range(5):
        code = send_code(c)
        code_login(c, "000000")
    assert code_login(c, send_code(c)) == 429


def test_code_failures_are_shared_with_password_reset(client):
    c, _, _ = client
    code = send_code(c)
    for _ in range(5):
        c.post("/auth/retrieve", json=dict(phone_number=PHONE, password="changed1", code="000000"))
    assert code_login(c, code) == 429
    assert c.post("/auth/retrieve", json=dict(
        phone_number=PHONE, password="changed1", code=code)).status_code == 429
    assert login(c) == 200


def test_password_reset_lifts_the_login_block(client):
    c, _, _ = client
    for _ in range(5):
        login(c, "wrong")
    assert c.post("/auth/retrieve", json=dict(
        phone_number=PHONE, password="changed1", code=send_code(c))).status_code == 200
    assert login(c, "changed1") == 200


def test_parent_check_is_blocked_after_five_failures(client):
    c, _, _ = client
    assert [verify(c, False) for _ in range(5)] == [401, 401, 401, 401, 429]
    assert verify(c, True) == 429
    # A child guessing the sums must not lock the family out of signing in.
    assert login(c) == 200


def test_parent_check_success_resets_the_count(client):
    c, _, _ = client
    for _ in range(2):
        for _ in range(4):
            assert verify(c, False) == 401
        assert verify(c, True) == 200
