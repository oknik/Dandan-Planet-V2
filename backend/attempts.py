"""Block an account for ten minutes after five failures in a row (SRS Q4.4).

Kinds are counted separately, so a child guessing the parent sums does not
lock the family out of signing in. Counts live in the database and survive
restarts and multiple worker processes.
"""
import re
import time

from sqlalchemy.exc import IntegrityError

from database import db
from models import FailedAttempt

MAX_FAILURES = 5
BLOCK_SECONDS = 10 * 60


def _rows(kind, phone):
    return FailedAttempt.query.filter_by(phone_number=phone, kind=kind)


def blocked(kind, phone):
    return _rows(kind, phone).filter(FailedAttempt.blocked_until > int(time.time())).count() > 0


def failed(kind, phone):
    """Count one failure. Return True when the account is now blocked."""
    if not re.fullmatch(r"\d{11}", phone):
        return False
    if not _rows(kind, phone).count():
        try:
            db.session.add(FailedAttempt(phone_number=phone, kind=kind, failures=0, blocked_until=0))
            db.session.commit()
        except IntegrityError:  # another request created it first
            db.session.rollback()
    now = int(time.time())
    # Increment inside the database so simultaneous guesses are all counted.
    _rows(kind, phone).filter(FailedAttempt.blocked_until.between(1, now)).update(
        dict(failures=0, blocked_until=0))
    _rows(kind, phone).update({FailedAttempt.failures: FailedAttempt.failures + 1})
    _rows(kind, phone).filter(FailedAttempt.failures >= MAX_FAILURES,
                              FailedAttempt.blocked_until == 0).update(
        dict(blocked_until=now + BLOCK_SECONDS))
    db.session.commit()
    return blocked(kind, phone)


def clear(kind, phone):
    _rows(kind, phone).delete()
    db.session.commit()
