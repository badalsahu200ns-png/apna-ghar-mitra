from concurrent.futures import ThreadPoolExecutor
import io
import wave
import numpy as np

from app.core.config import settings
from app.services import kokoro_tts_service


def test_voice_status_lists_kokoro_voices_and_honest_accents(client):
    resp = client.get("/api/voice/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["model_id"] == "hexgrad/Kokoro-82M"
    assert data["license"] == "Apache-2.0"
    assert isinstance(data["enabled"], bool)
    assert isinstance(data["available"], bool)

    voice_ids = {v["id"]: v for v in data["voices"]}
    assert {"af_heart", "af_bella", "am_michael", "hf_alpha", "hf_beta", "hm_omega"} == set(voice_ids.keys())
    for en_id in ("af_heart", "af_bella", "am_michael"):
        assert voice_ids[en_id]["language"] == "en"
        assert "American English" in voice_ids[en_id]["accent_note"]
        assert "not Indian English" in voice_ids[en_id]["accent_note"]
    for hi_id in ("hf_alpha", "hf_beta", "hm_omega"):
        assert voice_ids[hi_id]["language"] == "hi"


def test_speech_sanitization_strips_ids_json_markdown_and_expands_units():
    raw = (
        "**Done!** Rahul `(LD-1022)` matched `PR-2001` in *Patia*.\n"
        "Budget: ₹65 Lakh, 2BHK, 1,140 sq ft. "
        '{"internal": 123} https://example.com/debug (DEMO SIMULATION — NO REAL CALL PLACED)'
    )
    sanitized = kokoro_tts_service.sanitize_text_for_speech(raw)
    assert "LD-1022" not in sanitized
    assert "PR-2001" not in sanitized
    assert "123" not in sanitized
    assert "https://" not in sanitized
    assert "*" not in sanitized
    assert "65 lakh rupees" in sanitized
    assert "2 B H K" in sanitized
    assert "1,140 square feet" in sanitized or "square feet" in sanitized
    assert "no real call is placed" in sanitized.lower()


def test_language_detection_en_hi_hinglish():
    assert kokoro_tts_service.detect_speech_language("Showing 3 properties below 60 lakh rupees.") == "en"
    assert kokoro_tts_service.detect_speech_language("नमस्ते, आपका स्वागत है।") == "hi"
    assert (
        kokoro_tts_service.detect_speech_language(
            "Rahul ka lead add karo, Patia mein 2BHK chahiye.", hint="hi-IN"
        )
        == "hinglish"
    )


def test_voice_speak_validation_and_disabled_fallback(client, monkeypatch):
    # Unsupported voice -> 400
    bad_voice = client.post("/api/voice/speak", json={"text": "Hello", "voice": "invalid_voice"})
    assert bad_voice.status_code == 400

    # Metadata-only / empty text after sanitization -> 400
    empty_meta = client.post("/api/voice/speak", json={"text": "LD-1001 https://example.com {}"})
    assert empty_meta.status_code == 400

    # TTS disabled -> 503 so frontend cleanly retains text fallback
    monkeypatch.setattr(settings, "ENABLE_NEURAL_TTS", False)
    disabled = client.post("/api/voice/speak", json={"text": "Hello Rahul"})
    assert disabled.status_code == 503
    assert "disabled" in disabled.json()["detail"].lower()


def test_voice_speak_multi_sentence_pauses_settings_and_concurrency(client, monkeypatch):
    calls = []

    def fake_pipe(sentence, voice, speed):
        calls.append((sentence, voice, speed))
        # Return 0.1s sine wave chunk at 24 kHz
        t = np.linspace(0, 0.1, int(kokoro_tts_service.SAMPLE_RATE * 0.1), dtype=np.float32)
        yield ("gs", "ps", 0.25 * np.sin(2 * np.pi * 440 * t))

    monkeypatch.setattr(settings, "ENABLE_NEURAL_TTS", True)
    monkeypatch.setattr(kokoro_tts_service, "_ensure_loaded", lambda: None)
    monkeypatch.setitem(kokoro_tts_service._pipelines, "a", fake_pipe)
    monkeypatch.setitem(kokoro_tts_service._pipelines, "h", fake_pipe)

    # Save user voice preferences first
    prof_resp = client.put(
        "/api/settings/profile",
        json={"preferred_en_voice": "am_michael", "preferred_hi_voice": "hm_omega", "speech_speed": 1.2},
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["preferred_en_voice"] == "am_michael"
    assert prof_resp.json()["preferred_hi_voice"] == "hm_omega"

    # English multi-sentence response uses saved am_michael & includes 0.25s pause between 2 sentences
    res_en = client.post(
        "/api/voice/speak",
        json={"text": "First property in Patia. Second property in Khandagiri.", "language": "en-IN"},
    )
    assert res_en.status_code == 200
    assert res_en.headers["content-type"].startswith("audio/wav")
    assert res_en.headers["x-voice-used"] == "am_michael"
    with wave.open(io.BytesIO(res_en.content), "rb") as wf:
        assert wf.getframerate() == 24000
        # 2 * 0.1s + 0.25s pause = 0.45s
        dur = wf.getnframes() / wf.getframerate()
        assert 0.40 <= dur <= 0.50

    # Devanagari Hindi uses saved hm_omega
    res_hi = client.post(
        "/api/voice/speak",
        json={"text": "राहुल की विज़िट शनिवार को तय है।", "language": "hi-IN"},
    )
    assert res_hi.status_code == 200
    assert res_hi.headers["x-voice-used"] == "hm_omega"
    assert res_hi.headers["x-voice-language"] == "hi"

    # Concurrent calls remain thread-safe
    def _speak_task(idx: int):
        r = client.post(
            "/api/voice/speak",
            json={"text": f"Lead number {idx} created in Patia.", "language": "en-IN"},
        )
        return r.status_code, r.content[:4]

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(_speak_task, range(6)))
    assert all(code == 200 and header == b"RIFF" for code, header in results)
