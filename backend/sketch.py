from datetime import datetime
from io import BytesIO
import tempfile
from PIL import Image
import study
from models import StudyEvent
from database import db
from parent_center import _get_child
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request


from sketch_recognizer import recognizer, render_cartoon_card

bp = Blueprint("sketch", __name__)


def _normalize_extension(filename: str) -> str:
    """Return a safe allowed image extension, defaulting extensionless WeChat temp files to png."""
    allowed = current_app.config.get("ALLOWED_EXTENSIONS", {"png", "jpg", "jpeg", "gif", "webp"})
    if "." in filename:
        ext = filename.rsplit(".", 1)[1].lower()
        return ext if ext in allowed else ""
    return "png"


@bp.post("/upload_image")
def upload_image():
    file = request.files.get("file")
    if file is None:
        return jsonify({"error": "No file part"}), 400
    if not file.filename:
        return jsonify({"error": "No selected file"}), 400

    ext = _normalize_extension(file.filename)
    if not ext:
        return jsonify({"error": "File type not allowed"}), 400

    # Originals stay outside the public uploads route. Only a parent can fetch the thumbnail.
    user = study.study_user()
    if request.headers.get("X-Study-Token") and not user:
        return jsonify({"error": "请重新登录"}), 401
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / ("drawing." + ext)
        file.save(path)
        try:
            ranked = recognizer.candidates(path)
            if not ranked:
                return jsonify(empty=True, entag="Draw something first!", chtag="请先画一幅画哦", image_url="")
            with Image.open(path) as img:
                img.thumbnail((160, 160))
                thumb = BytesIO()
                img.save(thumb, format="PNG")
        except (OSError, ValueError):
            return jsonify(error="图片读取失败，请再试一次"), 400

    upload_folder = Path(current_app.config["UPLOAD_FOLDER"])
    cards = []
    for en, cn, score in ranked:
        card = render_cartoon_card(en, upload_folder / "cards")
        cards.append(dict(entag=en, chtag=cn, confidence=round(score, 4),
                          image_path=f"/uploads/cards/{card.name}"))
    drawing_id = uuid.uuid4().hex
    if user:
        db.session.add(StudyEvent(child_id=_get_child(user).id, event_id=drawing_id,
                                  drawing_id=drawing_id, kind="drawing", created_at=datetime.utcnow(),
                                  label=" / ".join(c["chtag"] for c in cards),
                                  thumbnail=thumb.getvalue()))
        db.session.commit()
    # Similarity is a ranking score, not a calibrated probability.
    uncertain = ranked[0][2] < 0.67 or ranked[0][2] - ranked[1][2] < 0.045
    return jsonify(**cards[0], candidates=cards, uncertain=uncertain, drawing_id=drawing_id,
                   image_url=request.host_url.rstrip("/") + cards[0]["image_path"])


@bp.get("/gallery")
def gallery():
    import base64
    user = study.study_user()
    if not user:
        return jsonify(error="请重新登录"), 401
    child = _get_child(user)
    before = request.args.get("before", type=int)
    query = StudyEvent.query.filter_by(child_id=child.id, kind="drawing")
    if before is not None:
        query = query.filter(StudyEvent.id < before)
    rows = query.filter(StudyEvent.thumbnail.isnot(None)).order_by(StudyEvent.id.desc()).limit(13).all()
    pieces = rows[:12]
    # Only a child's explicit confirmation can name an artwork.
    confirmed = (StudyEvent.query.filter_by(child_id=child.id, kind="confirm")
                 .filter(StudyEvent.drawing_id.in_([r.drawing_id for r in pieces]))
                 .order_by(StudyEvent.id).all())
    titles = {event.drawing_id: event.label for event in confirmed}
    items = []
    for row in pieces:
        cn, _, en = titles.get(row.drawing_id, "").partition(" · ")
        items.append(dict(id=row.drawing_id, day=study.local_stamp(row.created_at)[:10],
                          cn=cn, en=en, image="data:image/png;base64," +
                          base64.b64encode(row.thumbnail).decode("ascii")))
    return jsonify(items=items, before=pieces[-1].id if len(rows)>12 else None)

