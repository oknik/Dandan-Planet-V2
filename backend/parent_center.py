import base64
import hashlib
import hmac
import html
import os
import secrets
import time
from datetime import date, datetime, timedelta
import attempts
import study
from io import BytesIO

from flask import Blueprint, jsonify, request, send_file

from database import db
from models import Child, ParentSetting, StudyLog, User


bp = Blueprint("parent_center", __name__)

_CHALLENGES = {}
_TOKEN_TTL_SECONDS = 30 * 60
_CHALLENGE_TTL_SECONDS = 10 * 60
_TOKEN_SECRET = os.getenv("DANDAN_PARENT_SECRET", "dandan-planet-parent-secret").encode("utf-8")

_STUDY_TYPE_LABELS = {
    "chinese": "语文学习",
    "math": "数学学习",
    "english": "英语学习",
    "reading": "绘本阅读",
    "draw": "绘画学习",
}

# Real-world activities, never extra screen time (SRS F10.9).
OFFSCREEN_IDEAS = {
    "chinese": ("散步时一起找找招牌上认识的字。", "一起做一张小门牌，贴在孩子的房门上。"),
    "math": ("用积木搭高塔，数一数用了几块。", "摆碗筷时，请孩子按人数分一分。"),
    "english": ("在家里找一找红色和蓝色的东西，用英语说出来。", "一起学小猫走路、小鸟飞，边做动作边说英语。"),
    "reading": ("请孩子用玩偶把听过的故事演一遍。", "去图书馆或书店，让孩子自己挑一本纸质书。"),
    "draw": ("去户外捡几片叶子，拼成一幅画。", "用蜡笔和旧纸箱画一座小房子。"),
}


def _response(message, status_code=200, **payload):
    body = {"message": message}
    body.update(payload)
    return jsonify({"response": body}), status_code


def _parse_datetime(value, fallback=None):
    if not value:
        return fallback
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)
    except (TypeError, ValueError):
        return fallback


def _get_user_by_phone(phone_number):
    if not phone_number:
        return None
    return User.query.filter_by(phone_number=str(phone_number).strip()).first()


def _get_child(user, child_id=None, create=True):
    query = Child.query.filter_by(user_id=user.id)
    if child_id:
        child = query.filter_by(id=child_id).first()
        if not child:
            return None
    else:
        child = query.order_by(Child.id.asc()).first()
    if child or not create:
        return child

    child = Child(user_id=user.id, birthdate=date(2021, 1, 1), gender="unset")
    db.session.add(child)
    db.session.flush()
    return child


def _setting_for(user):
    setting = ParentSetting.query.filter_by(user_id=user.id).first()
    if setting:
        return setting
    setting = ParentSetting(user_id=user.id)
    db.session.add(setting)
    db.session.flush()
    return setting


def _setting_payload(setting):
    return {
        "daily_limit_minutes": setting.daily_limit_minutes,
        "max_continuous_minutes": setting.max_continuous_minutes,
        "disabled_start": setting.disabled_start or "",
        "disabled_end": setting.disabled_end or "",
    }


def _profile_payload(user, child):
    return {
        "username": user.username,
        "phone_number": user.phone_number,
        "avatar": user.avatar,
        "child_id": child.id if child else None,
        "child_gender": child.gender if child and child.gender != "unset" else "",
        "child_birthdate": child.birthdate.isoformat() if child and child.birthdate else "",
    }


def _masked_phone(phone_number):
    return phone_number[:3] + "****" + phone_number[-4:]


def _issue_token(user_id):
    expires_at = int(time.time()) + _TOKEN_TTL_SECONDS
    payload = f"{user_id}.{expires_at}.{secrets.token_urlsafe(12)}"
    signature = hmac.new(_TOKEN_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    encoded = base64.urlsafe_b64encode(f"{payload}.{signature}".encode("utf-8")).decode("ascii")
    return encoded, expires_at


def _decode_token(token):
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        user_id, expires_at, nonce, signature = raw.split(".", 3)
        payload = f"{user_id}.{expires_at}.{nonce}"
        expected = hmac.new(_TOKEN_SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected) or int(expires_at) < int(time.time()):
            return None
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError, UnicodeError):
        return None


def _authorized_user():
    authorization = request.headers.get("Authorization", "")
    token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else ""
    if not token:
        token = str((request.get_json(silent=True) or {}).get("parent_token", ""))
    return _decode_token(token) if token else None


def _require_parent():
    user = _authorized_user()
    if not user:
        return None, _response("家长验证已失效，请重新验证", 401)
    return user, None


def _log_payload(log):
    return {
        "id": log.id,
        "study_type": log.study_type,
        "study_type_label": _STUDY_TYPE_LABELS.get(log.study_type, log.study_type),
        "content_name": log.content_name,
        "started_at": study.local_stamp(log.started_at) if log.started_at else "",
        "ended_at": study.local_stamp(log.ended_at) if log.ended_at else "",
        "active_seconds": round(log.activity.active_ms/1000) if log.activity else None,
        "duration_seconds": log.duration_seconds or 0,
        "duration_minutes": round((log.duration_seconds or 0) / 60, 1),
        "performance": log.performance,
        "progress": log.progress,
    }


def _offscreen_suggestions(logs, now):
    """Suggest activities for the two modules used most in the past seven days."""
    recent = dict.fromkeys(OFFSCREEN_IDEAS, 0)
    for log in logs:
        if log.study_type in recent and log.started_at >= now - timedelta(days=7):
            recent[log.study_type] += log.duration_seconds or 0
    day = (now + study.LOCAL).toordinal()
    favorites = sorted((kind for kind in recent if recent[kind]), key=recent.get, reverse=True)[:2]
    return [f"离开屏幕玩一玩（{_STUDY_TYPE_LABELS[kind]}）：{OFFSCREEN_IDEAS[kind][day % len(OFFSCREEN_IDEAS[kind])]}"
            for kind in favorites]


def _overview_payload(user):
    child = _get_child(user)
    setting = _setting_for(user)
    logs = (
        StudyLog.query.filter_by(child_id=child.id)
        .order_by(StudyLog.started_at.desc())
        .all()
    )

    total_seconds = sum(log.duration_seconds or 0 for log in logs)
    active_days = {(log.started_at + study.LOCAL).date() for log in logs if log.started_at}
    now = datetime.utcnow()
    today = study.usage(reversed(logs), now)[0].total_seconds()
    summary = {
        "today_minutes": round(today / 60, 1),
        "sessions": len(logs),
        "total_minutes": round(total_seconds / 60, 1),
        "active_days": len(active_days),
    }

    grouped = {}
    for log in logs:
        group = grouped.setdefault(
            log.study_type,
            {
                "study_type": log.study_type,
                "name": _STUDY_TYPE_LABELS.get(log.study_type, log.study_type),
                "sessions": 0,
                "minutes": 0,
            },
        )
        group["sessions"] += 1
        group["minutes"] += (log.duration_seconds or 0) / 60

    module_times = []
    for study_type, name in _STUDY_TYPE_LABELS.items():
        group = grouped.get(
            study_type,
            {
                "study_type": study_type,
                "name": name,
                "sessions": 0,
                "minutes": 0,
            },
        )
        group["minutes"] = round(group["minutes"], 1)
        module_times.append(group)

    suggestions = []
    if not logs:
        suggestions.append("完成第一次探索后，这里会显示各项活动的使用情况。")
    else:
        if today >= setting.daily_limit_minutes * 60:
            suggestions.append("今天的学习时间已用完，明天再来探索吧。")
        most_active = max(module_times, key=lambda item: item["sessions"])
        if most_active["sessions"]:
            suggestions.append(f"孩子累计进入次数最多的活动是{most_active['name']}，可以继续保持兴趣并适当拓展其他模块。")
        suggestions.extend(_offscreen_suggestions(logs, now))

    return {
        "profile": _profile_payload(user, child),
        "settings": _setting_payload(setting),
        "summary": summary,
        "module_times": module_times,
        "logs": [_log_payload(log) for log in logs[:100]],
        "events": study.recent_events(child),
        "suggestions": suggestions,
    }


@bp.post("/challenge")
def create_challenge():
    data = request.get_json(silent=True) or {}
    phone_number = str(data.get("phone_number", "")).strip()
    if not _get_user_by_phone(phone_number):
        return _response("用户不存在", 404)

    challenge_id = secrets.token_urlsafe(12)
    if secrets.randbelow(2) == 0:
        first = secrets.randbelow(11) + 2
        second = secrets.randbelow(11) + 2
        question = f"请计算：{first} × {second} = ?"
        answer = str(first * second)
        challenge_type = "multiplication"
    else:
        divisor = secrets.randbelow(11) + 2
        quotient = secrets.randbelow(11) + 2
        dividend = divisor * quotient
        question = f"请计算：{dividend} ÷ {divisor} = ?"
        answer = str(quotient)
        challenge_type = "division"

    _CHALLENGES[challenge_id] = {
        "phone_number": phone_number,
        "answer": answer,
        "expires_at": time.time() + _CHALLENGE_TTL_SECONDS,
    }
    return _response(
        "challenge created",
        challenge={
            "id": challenge_id,
            "type": challenge_type,
            "question": question,
            "expires_in": _CHALLENGE_TTL_SECONDS,
        },
    )


def _too_many():
    return _response("连续答错 5 次，请 10 分钟后再试", 429)


@bp.post("/verify")
def verify_parent():
    data = request.get_json(silent=True) or {}
    phone_number = str(data.get("phone_number", "")).strip()
    challenge_id = str(data.get("challenge_id", ""))
    answer = str(data.get("answer", "")).strip()
    if attempts.blocked("parent", phone_number):
        return _too_many()
    challenge = _CHALLENGES.get(challenge_id)
    if not challenge or challenge["expires_at"] < time.time() or challenge["phone_number"] != phone_number:
        return _response("验证题已过期，请重新获取", 400)
    if answer.casefold() != challenge["answer"].casefold():
        if attempts.failed("parent", phone_number):
            return _too_many()
        return _response("验证答案不正确", 401)

    user = _get_user_by_phone(phone_number)
    if not user:
        return _response("用户不存在", 404)
    _CHALLENGES.pop(challenge_id, None)
    attempts.clear("parent", phone_number)
    token, expires_at = _issue_token(user.id)
    return _response("家长验证成功", token=token, expires_at=expires_at)


@bp.get("/overview")
def overview():
    user, error = _require_parent()
    if error:
        return error
    try:
        payload = _overview_payload(user)
        db.session.commit()
        return _response("家长中心数据加载成功", **payload)
    except Exception as exc:
        db.session.rollback()
        return _response(f"加载家长中心失败：{exc}", 500)


@bp.patch("/profile")
def update_profile():
    user, error = _require_parent()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    if "phone_number" in data:
        return _response("手机号暂不支持修改", 400)
    child = _get_child(user)

    username = data.get("username")
    if username is not None:
        username = str(username).strip()
        if not username:
            return _response("用户名不能为空", 400)
        user.username = username

    gender = data.get("child_gender")
    if gender is not None:
        gender = gender or "unset"
        if gender not in {"male", "female", "unset"}:
            return _response("性别参数不正确", 400)
        child.gender = gender

    birthdate = data.get("child_birthdate")
    if birthdate is not None:
        try:
            child.birthdate = datetime.strptime(str(birthdate), "%Y-%m-%d").date()
        except ValueError:
            return _response("生日格式应为 YYYY-MM-DD", 400)

    db.session.commit()
    return _response("账号信息已保存", profile=_profile_payload(user, child))


@bp.post("/password")
def update_password():
    user, error = _require_parent()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    old_password = str(data.get("old_password", ""))
    new_password = str(data.get("new_password", ""))
    if not old_password or not new_password:
        return _response("请输入原密码和新密码", 400)
    if len(new_password) < 6:
        return _response("新密码至少需要 6 位", 400)
    if not user.check_password(old_password):
        return _response("原密码不正确", 401)
    if user.check_password(new_password):
        return _response("新密码不能与原密码相同", 400)
    user.set_password(new_password)
    db.session.commit()
    return _response("密码已更新")


@bp.patch("/settings")
def update_settings():
    user, error = _require_parent()
    if error:
        return error
    data = request.get_json(silent=True) or {}
    setting = _setting_for(user)

    integer_fields = ("daily_limit_minutes", "max_continuous_minutes")
    for field in integer_fields:
        if field in data:
            try:
                value = int(data[field])
            except (TypeError, ValueError):
                return _response(f"{field} 必须是数字", 400)
            if value < 1 or value > 600:
                return _response(f"{field} 应在 1 到 600 分钟之间", 400)
            setattr(setting, field, value)

    if setting.max_continuous_minutes > setting.daily_limit_minutes:
        db.session.rollback()
        return _response("连续学习时长不能超过每日学习上限", 400)

    for field in ("disabled_start", "disabled_end"):
        if field in data:
            value = str(data[field] or "").strip()
            if value:
                try:
                    datetime.strptime(value, "%H:%M")
                except ValueError:
                    return _response("禁用时间格式应为 HH:mm", 400)
            setattr(setting, field, datetime.strptime(value, "%H:%M").strftime("%H:%M") if value else None)
    if bool(setting.disabled_start) != bool(setting.disabled_end) or (
            setting.disabled_start and setting.disabled_start == setting.disabled_end):
        return _response("请选择不同的开始和结束时间，或清除禁用时段", 400)

    db.session.commit()
    return _response("学习设置已保存", settings=_setting_payload(setting))


@bp.post("/study-sync")
def study_sync():
    user = study.study_user()
    if not user:
        return _response("请重新登录", 401)
    child = _get_child(user)
    setting = _setting_for(user)
    now = datetime.utcnow()
    items = (request.get_json(silent=True) or {}).get("items", [])
    if not isinstance(items, list) or len(items) > 100:
        return _response("学习记录格式错误", 400)
    try:
        study.save_batch(child, items, now, _STUDY_TYPE_LABELS)
        db.session.commit()
    except (ValueError, KeyError, TypeError, OverflowError, OSError):
        db.session.rollback()
        return _response("学习记录格式错误", 400)
    logs = (StudyLog.query.filter_by(child_id=child.id)
            .filter(StudyLog.ended_at >= now - timedelta(days=2))
            .order_by(StudyLog.started_at).all())
    policy = study.limits(logs, setting, now)
    if policy["reason"]:
        midnight = (now + study.LOCAL).replace(hour=0, minute=0, second=0, microsecond=0) - study.LOCAL
        rows = (db.session.query(study.StudyEvent.kind, db.func.count(study.StudyEvent.id))
                .filter(study.StudyEvent.child_id == child.id, study.StudyEvent.created_at >= midnight)
                .group_by(study.StudyEvent.kind).all())
        counts = dict(rows)
        policy["recap"] = {key: counts.get(key, 0) for key in ("drawing", "read", "replay")}
    return _response("同步成功", server_ms=int(time.time()*1000), **policy)


@bp.post("/study-logs")
def create_study_log():
    data = request.get_json(silent=True) or {}
    user = _get_user_by_phone(data.get("phone_number"))
    if not user:
        return _response("用户不存在", 404)

    study_type = str(data.get("study_type", "")).strip().lower()
    if not study_type:
        return _response("study_type 不能为空", 400)
    child = _get_child(user, data.get("child_id"))
    if not child:
        return _response("孩子信息不存在", 404)
    started_at = _parse_datetime(data.get("started_at"), datetime.utcnow())
    ended_at = _parse_datetime(data.get("ended_at"), datetime.utcnow())
    try:
        duration_seconds = int(data.get("duration_seconds", 0))
    except (TypeError, ValueError):
        duration_seconds = 0
    if duration_seconds <= 0 and started_at and ended_at:
        duration_seconds = max(1, int((ended_at - started_at).total_seconds()))
    duration_seconds = min(duration_seconds, 24 * 60 * 60)

    def _score(field):
        value = data.get(field)
        if value in (None, ""):
            return None
        try:
            return max(0, min(100, float(value)))
        except (TypeError, ValueError):
            return None

    log = StudyLog(
        child_id=child.id,
        study_type=study_type,
        content_name=str(data.get("content_name") or _STUDY_TYPE_LABELS.get(study_type, study_type)),
        started_at=started_at,
        ended_at=ended_at,
        duration_seconds=duration_seconds,
        performance=_score("performance"),
        progress=_score("progress"),
    )
    db.session.add(log)
    db.session.commit()
    return _response("学习记录已保存", log=_log_payload(log))


@bp.get("/report.pdf")
def export_report():
    user, error = _require_parent()
    if error:
        return error
    payload = _overview_payload(user)

    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        font_name = "Helvetica"
        for font_path in (
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\msyh.ttf",
            r"C:\Windows\Fonts\Deng.ttf",
        ):
            if os.path.exists(font_path):
                font_name = "DandanReportFont"
                pdfmetrics.registerFont(TTFont(font_name, font_path))
                break
        if font_name == "Helvetica":
            font_name = "STSong-Light"
            pdfmetrics.registerFont(UnicodeCIDFont(font_name))

        buffer = BytesIO()
        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=16 * mm,
            leftMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title="蛋蛋星球学习报告",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DandanTitle", parent=styles["Title"], fontName=font_name, alignment=TA_CENTER, fontSize=18
        )
        body_style = ParagraphStyle("DandanBody", parent=styles["BodyText"], fontName=font_name, fontSize=9, leading=14)
        heading_style = ParagraphStyle(
            "DandanHeading", parent=styles["Heading2"], fontName=font_name, fontSize=12, leading=16
        )
        story = [
            Paragraph("蛋蛋星球儿童学习报告", title_style),
            Spacer(1, 6 * mm),
            Paragraph(
                f"孩子：{html.escape(payload['profile']['username'])}　手机号：{html.escape(_masked_phone(payload['profile']['phone_number']))}",
                body_style,
            ),
            Paragraph(
                f"学习次数：{payload['summary']['sessions']}　累计时长：{payload['summary']['total_minutes']} 分钟　活跃天数：{payload['summary']['active_days']}",
                body_style,
            ),
            Spacer(1, 4 * mm),
            Paragraph("模块学习时长", heading_style),
        ]

        progress_rows = [["模块", "学习次数", "时长（分钟）"]]
        for item in payload["module_times"]:
            progress_rows.append(
                [
                    item["name"],
                    str(item["sessions"]),
                    str(item["minutes"]),
                ]
            )
        progress_table = Table(progress_rows, colWidths=[58 * mm, 32 * mm, 42 * mm])
        progress_table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d8f3ff")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9ec9d8")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.extend([progress_table, Spacer(1, 4 * mm), Paragraph("成长建议", heading_style)])
        for suggestion in payload["suggestions"]:
            story.append(Paragraph(f"• {html.escape(suggestion)}", body_style))

        story.extend([Spacer(1, 4 * mm), Paragraph("探索足迹 · 最近 12 条", heading_style)])
        for event in payload["events"][:12]:
            text = f"{event['time']}　{event['title']}　{event['label']}"
            story.append(Paragraph(html.escape(text), body_style))
        story.extend([Spacer(1, 4 * mm), Paragraph("最近学习记录", heading_style)])
        log_rows = [["日期时间", "模块", "内容", "时长"]]
        for item in payload["logs"][:20]:
            started = item["started_at"].replace("T", " ")[:16]
            log_rows.append(
                [
                    html.escape(started),
                    html.escape(item["study_type_label"]),
                    html.escape(item["content_name"]),
                    f"{item['duration_minutes']} 分钟",
                ]
            )
        logs_table = Table(log_rows, colWidths=[34 * mm, 28 * mm, 72 * mm, 25 * mm], repeatRows=1)
        logs_table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fff1c7")),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d8bf7a")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(logs_table)
        document.build(story)
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="dandan-planet-study-report.pdf",
        )
    except ImportError:
        return _response("当前环境缺少 PDF 导出依赖", 500)



@bp.get("/today")
def today():
    user = study.study_user()
    if not user:
        return _response("请重新登录", 401)
    return _response("今日探索", **study.today_choices(_get_child(user).id, datetime.utcnow()))

