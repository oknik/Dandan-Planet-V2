from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import asyncio
import hashlib

from flask import Flask

import tts


def client(tmp_path):
    app = Flask(__name__)
    app.config["AUDIO_FOLDER"] = str(tmp_path)
    app.register_blueprint(tts.bp, url_prefix="/tts")
    return app.test_client()


def test_child_only_and_cache(tmp_path, monkeypatch):
    used = []

    async def synth(text, voice, target, proxy=None):
        used.append(voice)
        Path(target).write_bytes(b"x" * 800)

    monkeypatch.setattr(tts, "_synthesize_with_edge_tts", synth)
    monkeypatch.setattr(tts, "edge_tts", object())
    monkeypatch.delenv("DANDAN_DISABLE_EDGE_TTS", raising=False)
    http = client(tmp_path)
    for i in range(7):
        res = http.post("/tts/get-text", json={"text": "hello", "voice_type": i})
        assert res.json["response"]["data"].endswith(".mp3")
    assert used == ["zh-CN-YunxiaNeural", "en-GB-MaisieNeural"]
    assert http.post("/tts/get-text", json={"text": "hi", "voice_type": -1}).status_code == 400


def test_offline_never_uses_adult_wav(tmp_path, monkeypatch):
    monkeypatch.setenv("DANDAN_DISABLE_EDGE_TTS", "1")
    key = hashlib.sha256(b"kids-v1:en-GB-MaisieNeural:hello").hexdigest()
    (tmp_path / (key + ".wav")).write_bytes(b"old speech")
    res = client(tmp_path).post("/tts/get-text", json={"text": "hello", "voice_type": 5})
    assert res.status_code == 503


def test_concurrent_requests_share_synthesis(tmp_path, monkeypatch):
    calls = []

    async def synth(text, voice, target, proxy=None):
        calls.append(text)
        await asyncio.sleep(.02)
        Path(target).write_bytes(b"x" * 800)

    monkeypatch.setattr(tts, "_synthesize_with_edge_tts", synth)
    monkeypatch.setattr(tts, "edge_tts", object())
    monkeypatch.delenv("DANDAN_DISABLE_EDGE_TTS", raising=False)
    with ThreadPoolExecutor(4) as pool:
        paths = list(pool.map(lambda _: tts.child_audio(tmp_path, "猫", tts.ZH_CHILD), range(4)))
    assert len(set(paths)) == 1
    assert calls == ["猫"]
    assert not list(tmp_path.glob("*.part"))
