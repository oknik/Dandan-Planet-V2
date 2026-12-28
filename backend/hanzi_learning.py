import json
from pathlib import Path

from flask import Blueprint, abort, jsonify

from models import ChineseHanzi

bp = Blueprint("hanzi", __name__)

_DATA_PATH = Path(__file__).resolve().parent / "data" / "hanzi_writer_data.json"
_CHAR_DATA_CACHE = None


def _load_char_data() -> dict:
    global _CHAR_DATA_CACHE
    if _CHAR_DATA_CACHE is None:
        if _DATA_PATH.exists():
            _CHAR_DATA_CACHE = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
        else:
            _CHAR_DATA_CACHE = {}
    return _CHAR_DATA_CACHE


@bp.get("/char-data/<string:character>")
def get_char_data(character: str):
    data = _load_char_data().get(character)
    if data is None:
        abort(404, description=f"Stroke data not found for character: {character}")
    return jsonify(data)


@bp.get("/list")
def get_hanzi_list():
    level = "easy"
    records = ChineseHanzi.query.all()
    result = {}
    for record in records:
        try:
            result[record.difficulty] = json.loads(record.content)
        except Exception:
            result[record.difficulty] = []
    return jsonify({"status": "ok", "default": level, "data": result})
