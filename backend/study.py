"""Store UTC timestamps. Family limits use China standard time."""
import base64
import os
import secrets
from datetime import datetime, timedelta

from flask import request
from itsdangerous import BadData, URLSafeTimedSerializer

from database import db
from models import StudyActivity, StudyEvent, StudyLog, StudyVisit, User

LOCAL = timedelta(hours=8)
REST = timedelta(minutes=10)
_signer = URLSafeTimedSerializer(os.getenv("DANDAN_STUDY_SECRET") or secrets.token_hex(32),
                                salt="child-study")


def issue_study_token(user_id):
    return _signer.dumps(user_id)


def study_user():
    try:
        uid = _signer.loads(request.headers.get("X-Study-Token", ""), max_age=86400 * 7)
        return db.session.get(User, uid)
    except BadData:
        return None


def local_stamp(utc):
    return (utc + LOCAL).strftime("%Y-%m-%d %H:%M:%S")


def limits(logs, setting, now):
    """Merge overlapping devices and preserve continuous use across midnight."""
    local = now + LOCAL
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0) - LOCAL
    until = midnight + timedelta(days=1)
    start, end = setting.disabled_start, setting.disabled_end
    if start and end and start != end:
        for offset in (-1, 0, 1):
            day = midnight + timedelta(days=offset)
            a = day + timedelta(minutes=minutes(start))
            b = day + timedelta(minutes=minutes(end))
            if b < a:
                b += timedelta(days=1)
            if a <= now < b:
                return dict(reason="disabled", resume=local_stamp(b), remaining_ms=0)
            if a > now:
                until = min(until, a)

    used, continuous, last = usage(logs, now)
    daily = timedelta(minutes=setting.daily_limit_minutes) - used
    stretch = timedelta(minutes=setting.max_continuous_minutes) - continuous
    if daily <= timedelta():
        return dict(reason="daily", remaining_ms=0)
    if stretch <= timedelta():
        return dict(reason="rest", resume=local_stamp(last + REST), remaining_ms=0)
    budget = min(daily, stretch, until-now)
    return dict(reason="", midnight=now+budget == midnight+timedelta(days=1),
                remaining_ms=max(1, round(budget.total_seconds()*1000)))


def usage(logs, now):
    midnight = (now + LOCAL).replace(hour=0, minute=0, second=0, microsecond=0) - LOCAL
    used = continuous = timedelta()
    last = None
    for log in logs:  # ordered by start
        begin = log.started_at
        finish = min(now, log.ended_at or begin)
        if finish <= begin or (last and finish <= last):
            continue
        if last and begin - last >= REST:
            continuous = timedelta()
        begin = max(last or begin, begin)
        continuous += finish - begin
        used += max(timedelta(), finish - max(begin, midnight))
        last = finish
    if last and now - last >= REST:
        continuous = timedelta()
    return used, continuous, last


def minutes(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h*60 + m


def save_batch(child, items, now, labels):
    for item in items:
        key = item["id"]
        if not isinstance(key, str) or not 1 <= len(key) <= 64:
            raise ValueError
        start = min(now, datetime.utcfromtimestamp(item["start"] / 1000))
        label = str(item["label"])[:128]
        kind = item["kind"]
        if kind in ("confirm", "reject", "replay", "read", "count_tap", "math_done", "write_done"):
            if not StudyEvent.query.filter_by(child_id=child.id, event_id=key).first():
                db.session.add(StudyEvent(child_id=child.id, event_id=key, kind=kind,
                                          label=label, created_at=start,
                                          drawing_id=str(item.get("drawing_id", ""))[:64]))
            continue
        if kind not in labels:
            raise ValueError
        end = min(now, start + timedelta(milliseconds=max(0, min(item["elapsed"], 36000000))))
        visit = db.session.get(StudyVisit, (child.id, key))
        if not visit:
            log = StudyLog(child_id=child.id, study_type=kind, content_name=label, started_at=start)
            db.session.add(StudyVisit(child_id=child.id, visit_id=key, log=log))
        else:
            log = visit.log
            if end <= log.ended_at:
                continue
        log.ended_at = end
        elapsed = (end-log.started_at).total_seconds()
        log.duration_seconds = round(elapsed)
        if "active" in item:
            if not log.activity:
                log.activity = StudyActivity()
            log.activity.active_ms = int(max(0, min(item["active"], elapsed*1000)))


EVENT_LABELS = {"count_tap": "逐一点数", "math_done": "数学练习完成", "write_done": "写完一个字", "drawing": "提交画作 · 系统猜测", "confirm": "自己选了",
                "reject": "都不像，继续画", "replay": "点击跟读", "read": "绘本点读"}


def recent_events(child):
    rows = (StudyEvent.query.filter_by(child_id=child.id)
            .order_by(StudyEvent.created_at.desc(), StudyEvent.id.desc()).limit(50).all())
    return [dict(title=EVENT_LABELS[row.kind], label=row.label,
                 time=local_stamp(row.created_at), id=row.id, drawing_id=row.drawing_id,
                 image=("data:image/png;base64," + base64.b64encode(row.thumbnail).decode()
                        if row.thumbnail else "")) for row in rows]


def today_choices(child_id, now):
    """Use only past days for ranking so completing an activity never moves the cards."""
    import random
    day = (now + LOCAL).date()
    midnight = datetime.combine(day, datetime.min.time()) - LOCAL
    weights = dict.fromkeys(("draw", "math", "english", "reading", "chinese"), 0)
    rows = (db.session.query(StudyLog.study_type, db.func.sum(StudyLog.duration_seconds))
            .filter(StudyLog.child_id == child_id, StudyLog.started_at >= midnight - timedelta(days=7),
                    StudyLog.started_at < midnight)
            .group_by(StudyLog.study_type).all())
    for kind, seconds in rows:
        if kind in weights:
            weights[kind] = seconds
    rng = random.Random(f"{day}/{child_id}")
    pool = list(weights)
    rng.shuffle(pool)
    favorite = max(pool, key=weights.get)
    pool.remove(favorite)
    discovery = min(pool, key=weights.get)
    pool.remove(discovery)
    picked = [favorite, discovery, rng.choice(pool)]
    completed = set()
    kinds = {"drawing":"draw", "math_done":"math", "read":"reading", "write_done":"chinese"}
    events = (db.session.query(StudyEvent.kind, StudyEvent.label, StudyEvent.drawing_id)
              .filter(StudyEvent.child_id == child_id, StudyEvent.created_at >= midnight,
                      StudyEvent.created_at <= now).all())
    for kind, label, drawing in events:
        if kind in kinds:
            completed.add(kinds[kind])
        elif kind == "replay" and not drawing and label.isascii():
            completed.add("english")
    return dict(day=day.isoformat(), cards=[dict(kind=k, done=k in completed) for k in picked])

