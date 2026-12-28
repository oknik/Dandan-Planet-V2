import re
import secrets
from hashlib import sha256
from models import ChildDevice
import time
from datetime import datetime

from flask import Blueprint, jsonify, request

import attempts
import child_rules
from database import db
from study import issue_study_token
from models import Child, GuardianConsent, User, VerificationCode


bp = Blueprint("auth", __name__)
PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
DEVICE_TTL = 30 * 86400


def _response(message, status_code):
    return jsonify({"response": {"message": message}}), status_code


def _digest(value):
    return sha256(value.encode()).hexdigest()


def _too_many():
    return _response("Too many attempts", 429)


def _check_code(phone_number, code):
    """Return (record, None) for a valid code, or (None, error response)."""
    phone_number = str(phone_number)
    if attempts.blocked("code", phone_number):
        return None, _too_many()
    record = VerificationCode.query.filter_by(phone_number=phone_number).first()
    if not record:
        return None, _response("Phone number not found", 404)
    if time.time() > record.expiry_time:
        return None, _response("Verification code expired", 400)
    if str(code) != record.code:
        if attempts.failed("code", phone_number):
            return None, _too_many()
        return None, _response("Verification code incorrect", 400)
    attempts.clear("code", phone_number)
    return record, None


def _user_response(user, key=None):
    if key is None:
        key = secrets.token_urlsafe(32)
        ChildDevice.query.filter(ChildDevice.expires <= int(time.time())).delete()
        db.session.add(ChildDevice(digest=_digest(key), user_id=user.id,
                                  password_version=_digest(user.password_hash),
                                  expires=int(time.time()) + DEVICE_TTL))
        db.session.commit()
    return {
        "message": "Login successful",
        "username": user.username,
        "userphone": user.phone_number,
        "device_key": key,
        "study_token": issue_study_token(user.id),
    }


@bp.get("/child-rules")
def get_child_rules():
    return jsonify(response=child_rules.payload())


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    required_fields = {
        "username",
        "password",
        "birthdate",
        "phone_number",
        "code",
    }
    missing_fields = sorted(required_fields - data.keys())
    if missing_fields:
        return _response(f"Missing fields: {', '.join(missing_fields)}", 400)

    if data.get("consent_version") != child_rules.VERSION:
        return _response("Guardian consent required", 400)

    username = str(data["username"]).strip()
    phone_number = str(data["phone_number"]).strip()
    if not username:
        return _response("Username cannot be empty", 400)
    if not PHONE_PATTERN.fullmatch(phone_number):
        return _response("Invalid phone number", 400)
    if User.query.filter_by(phone_number=phone_number).first():
        return _response("Phone number already registered", 400)

    record, error = _check_code(phone_number, data["code"])
    if error:
        return error

    try:
        birthdate = datetime.strptime(str(data["birthdate"]), "%Y-%m-%d").date()
    except ValueError:
        return _response("Birthdate must use YYYY-MM-DD", 400)
    gender = data.get("gender") or "unset"
    if gender not in {"male", "female", "unset"}:
        return _response("Gender must be male or female", 400)

    new_user = User(username=username, phone_number=phone_number)
    new_user.set_password(str(data["password"]))
    db.session.add(new_user)
    db.session.flush()
    db.session.add(
        Child(
            user_id=new_user.id,
            birthdate=birthdate,
            gender=gender,
        )
    )
    db.session.add(GuardianConsent(user_id=new_user.id, version=child_rules.VERSION,
                                   agreed_at=datetime.utcnow()))
    db.session.delete(record)
    db.session.commit()
    return _response("User created", 201)


@bp.post("/retrieve")
def retrieve():
    data = request.get_json(silent=True) or {}
    phone_number = data.get("phone_number")
    password = data.get("password")
    if not phone_number or not password:
        return _response("Phone number and new password are required", 400)

    record, error = _check_code(phone_number, data.get("code", ""))
    if error:
        return error
    user = User.query.filter_by(phone_number=phone_number).first()
    if not user:
        return _response("User with the provided phone number does not exist", 404)
    if user.check_password(password):
        return _response("New password cannot be the same as the old password", 400)

    user.set_password(password)
    db.session.delete(record)
    db.session.commit()
    attempts.clear("login", str(phone_number))
    return _response("Password updated successfully", 200)


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    phone_number = data.get("phone_number")
    password = data.get("password")
    if not phone_number or not password:
        return _response("Phone number and password are required", 400)

    phone_number = str(phone_number)
    if attempts.blocked("login", phone_number):
        return _too_many()
    user = User.query.filter_by(phone_number=phone_number).first()
    if not user or not user.check_password(password):
        if attempts.failed("login", phone_number):
            return _too_many()
        return _response("Invalid credentials", 401)
    attempts.clear("login", phone_number)
    return jsonify({"response": _user_response(user)}), 200


@bp.post("/login_with_code")
def login_with_code():
    data = request.get_json(silent=True) or {}
    phone_number = data.get("phone_number")
    _, error = _check_code(phone_number, data.get("code", ""))
    if error:
        return error

    user = User.query.filter_by(phone_number=phone_number).first()
    if not user:
        return _response("User with the provided phone number does not exist", 404)
    return jsonify({"response": _user_response(user)}), 200


@bp.post("/send_verification")
def send_verification():
    data = request.get_json(silent=True) or {}
    phone_number = str(data.get("phone_number", "")).strip()
    if not PHONE_PATTERN.fullmatch(phone_number):
        return _response("Invalid phone number", 400)

    verification_code = f"{secrets.randbelow(900000) + 100000}"
    expiry_time = int(time.time() + 300)
    record = VerificationCode.query.filter_by(phone_number=phone_number).first()
    if record:
        record.code = verification_code
        record.expiry_time = expiry_time
    else:
        db.session.add(
            VerificationCode(
                phone_number=phone_number,
                code=verification_code,
                expiry_time=expiry_time,
            )
        )
    db.session.commit()

    # Local mode returns the code so the mini-program can be tested without
    # configuring a paid SMS provider.
    return jsonify(
        {
            "response": {
                "message": "Verification code generated locally",
                "code": verification_code,
            }
        }
    ), 200


@bp.post("/child-resume")
def resume_child():
    key = request.headers.get("X-Child-Device", "")
    device = db.session.get(ChildDevice, _digest(key))
    user = db.session.get(User, device.user_id) if device else None
    now = int(time.time())
    if not user or device.expires <= now or device.password_version != _digest(user.password_hash):
        return _response("需要重新登录", 401)
    # Avoid modifying the project-local SQLite file on every simulator restart.
    if now + DEVICE_TTL - device.expires >= 86400:
        device.expires = now + DEVICE_TTL
        db.session.commit()
    return jsonify(response=_user_response(user, key))


@bp.post("/child-forget")
def forget_child():
    key = request.headers.get("X-Child-Device", "")
    ChildDevice.query.filter_by(digest=_digest(key)).delete()
    db.session.commit()
    return _response("已退出", 200)

