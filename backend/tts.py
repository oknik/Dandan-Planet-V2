"""Child voices only. Never substitute a system voice when synthesis fails."""
import asyncio
import hashlib
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request

try:
    import edge_tts
except ImportError:
    edge_tts = None


bp = Blueprint("tts", __name__)
ZH_CHILD = "zh-CN-YunxiaNeural"
EN_CHILD = "en-GB-MaisieNeural"
# Older clients use several different numbers for each language.
VOICES = (ZH_CHILD, ZH_CHILD, ZH_CHILD, EN_CHILD, EN_CHILD, EN_CHILD, ZH_CHILD)
_locks = [Lock() for _ in range(128)]


async def _synthesize_with_edge_tts(text, voice, output_file, proxy=None):
    speech = edge_tts.Communicate(
        text, voice, rate="-5%", pitch="+12Hz", proxy=proxy,
        connect_timeout=10, max_retries=2,
    )
    await speech.save(output_file)


def _ready(path):
    return path.is_file() and path.stat().st_size > 512


def child_audio(folder, text, voice):
    if voice not in (ZH_CHILD, EN_CHILD):
        raise ValueError("unsupported voice")
    key = hashlib.sha256(("kids-v1:" + voice + ":" + text).encode()).hexdigest()
    target = folder / (key + ".mp3")
    if _ready(target):
        return target
    if edge_tts is None or os.getenv("DANDAN_DISABLE_EDGE_TTS") == "1":
        return None
    # Deduplicate simultaneous taps without serializing unrelated requests.
    with _locks[int(key[:4], 16) % len(_locks)]:
        if _ready(target):
            return target
        folder.mkdir(parents=True, exist_ok=True)
        tmp = folder / (uuid4().hex + ".part")
        proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
        try:
            asyncio.run(asyncio.wait_for(
                _synthesize_with_edge_tts(text, voice, str(tmp), proxy=proxy), 30
            ))
            if not _ready(tmp):
                return None
            tmp.replace(target)
            return target
        finally:
            tmp.unlink(missing_ok=True)


@bp.post("/get-text")
def get_text():
    data = request.get_json(silent=True)
    text = data.get("text") if isinstance(data, dict) else None
    if not isinstance(text, str) or not text.strip():
        return jsonify(response=dict(isError=True, msg="text is required")), 400
    try:
        index = int(data.get("voice_type", 0))
        if not 0 <= index < len(VOICES):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        return jsonify(response=dict(isError=True, msg="invalid voice_type")), 400

    try:
        path = child_audio(Path(current_app.config["AUDIO_FOLDER"]), text.strip(), VOICES[index])
        if path:
            return jsonify(response=dict(isError=False, data=path.name))
    except Exception:
        current_app.logger.warning("Child speech unavailable", exc_info=True)
    return jsonify(response=dict(isError=True, msg="声音没连上，请重试")), 503
