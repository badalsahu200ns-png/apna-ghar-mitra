from __future__ import annotations

import importlib.util
import io
import logging
import os
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import soundfile as sf

from app.core.config import settings

logger = logging.getLogger("apna_ghar_mitra.tts")

SAMPLE_RATE = 24000
INTER_SENTENCE_PAUSE_SEC = 0.25

VOICE_CATALOG: Dict[str, Dict[str, str]] = {
    "af_heart": {
        "id": "af_heart",
        "label": "Heart — Female (American English)",
        "language": "en",
        "kokoro_lang": "a",
        "gender": "Female",
        "accent_note": "American English (Kokoro-82M; not Indian English)",
    },
    "af_bella": {
        "id": "af_bella",
        "label": "Bella — Female (American English)",
        "language": "en",
        "kokoro_lang": "a",
        "gender": "Female",
        "accent_note": "American English (Kokoro-82M; not Indian English)",
    },
    "am_michael": {
        "id": "am_michael",
        "label": "Michael — Male (American English)",
        "language": "en",
        "kokoro_lang": "a",
        "gender": "Male",
        "accent_note": "American English (Kokoro-82M; not Indian English)",
    },
    "hf_alpha": {
        "id": "hf_alpha",
        "label": "Alpha — Female (Hindi)",
        "language": "hi",
        "kokoro_lang": "h",
        "gender": "Female",
        "accent_note": "Hindi (Devanagari best; Kokoro-82M)",
    },
    "hf_beta": {
        "id": "hf_beta",
        "label": "Beta — Female (Hindi)",
        "language": "hi",
        "kokoro_lang": "h",
        "gender": "Female",
        "accent_note": "Hindi (Devanagari best; Kokoro-82M)",
    },
    "hm_omega": {
        "id": "hm_omega",
        "label": "Omega — Male (Hindi)",
        "language": "hi",
        "kokoro_lang": "h",
        "gender": "Male",
        "accent_note": "Hindi (Devanagari best; Kokoro-82M)",
    },
}

HINGLISH_MARKERS = {
    "karo", "chahiye", "dikhao", "mujhe", "yaad", "dilana", "kitna", "hua",
    "karke", "baare", "poochho", "puchho", "mein", "kal", "parso", "aaj",
    "kya", "hota", "samjhao", "doon", "karun", "gaya", "gayi", "hain", "hai",
    "nahi", "mila", "mili", "mile", "kripya", "batayein", "chunein", "aur",
    "bhi", "apna", "aapke", "aapka", "keemat", "mahine", "dinon", "sabhi",
    "se", "ka", "ki", "ke", "ko", "wala", "theek",
}


class TTSUnavailableError(RuntimeError):
    """Raised when Kokoro neural TTS is disabled, missing dependencies, or failed to load."""


@dataclass
class SpeechSynthesisResult:
    wav_bytes: bytes
    voice_used: str
    kokoro_lang: str
    detected_language: str
    sanitized_text: str
    duration_sec: float
    generation_ms: int


_load_lock = threading.Lock()
_infer_lock = threading.Lock()
_model: Any = None
_pipelines: Dict[str, Any] = {}
_last_error: Optional[str] = None
_last_generation_ms: Optional[int] = None


def _packages_installed() -> bool:
    return (
        importlib.util.find_spec("kokoro") is not None
        and importlib.util.find_spec("torch") is not None
    )


def _configure_espeak() -> None:
    """Bind espeakng_loader DLL and data path on Windows/Linux when system espeak-ng is absent."""
    if importlib.util.find_spec("espeakng_loader") is None:
        return
    try:
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper

        lib_path = espeakng_loader.get_library_path()
        data_path = espeakng_loader.get_data_path()
        if lib_path and os.path.exists(lib_path):
            os.environ.setdefault("PHONEMIZER_ESPEAK_LIBRARY", lib_path)
            EspeakWrapper.set_library(lib_path)
        if data_path and os.path.exists(data_path):
            os.environ.setdefault("ESPEAK_DATA_PATH", data_path)
            if hasattr(EspeakWrapper, "set_data_path"):
                EspeakWrapper.set_data_path(data_path)
    except Exception as exc:
        logger.warning("Failed to configure espeakng_loader: %s", exc)


def _ensure_loaded() -> None:
    global _model, _last_error
    if not settings.ENABLE_NEURAL_TTS:
        raise TTSUnavailableError("Neural TTS is disabled by configuration (ENABLE_NEURAL_TTS=false).")
    if not _packages_installed():
        raise TTSUnavailableError("Kokoro TTS dependencies are not installed in this environment.")
    if _model is not None and "a" in _pipelines and "h" in _pipelines:
        return

    with _load_lock:
        if _model is not None and "a" in _pipelines and "h" in _pipelines:
            return
        try:
            _configure_espeak()
            from kokoro import KModel, KPipeline

            device = settings.TTS_DEVICE if settings.TTS_DEVICE in ("cpu", "cuda") else "cpu"
            logger.info("Loading Kokoro-82M model (%s) on %s...", settings.TTS_MODEL_REPO, device)
            t0 = time.perf_counter()
            model = KModel(repo_id=settings.TTS_MODEL_REPO).to(device).eval()
            pipe_en = KPipeline(lang_code="a", repo_id=settings.TTS_MODEL_REPO, model=model, device=device)
            pipe_hi = KPipeline(lang_code="h", repo_id=settings.TTS_MODEL_REPO, model=model, device=device)
            _model = model
            _pipelines["a"] = pipe_en
            _pipelines["h"] = pipe_hi
            _last_error = None
            logger.info("Kokoro-82M loaded and cached in %.2fs", time.perf_counter() - t0)
        except Exception as exc:
            _last_error = str(exc)
            logger.exception("Failed to initialize Kokoro-82M: %s", exc)
            raise TTSUnavailableError(f"Failed to load Kokoro-82M neural TTS: {exc}") from exc


def warmup_tts() -> bool:
    """Optionally pre-load Kokoro-82M during startup without blocking failure."""
    if not settings.ENABLE_NEURAL_TTS or not _packages_installed():
        return False
    try:
        _ensure_loaded()
        return True
    except Exception:
        return False


def detect_speech_language(text: str, hint: Optional[str] = None) -> str:
    """Return 'hi' for Devanagari Hindi, 'hinglish' for Romanized Hindi+English, else 'en'."""
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if words & HINGLISH_MARKERS:
        return "hinglish"
    if hint and hint.lower().startswith("hi") and (words & HINGLISH_MARKERS):
        return "hinglish"
    return "en"


def sanitize_text_for_speech(text: str) -> str:
    """
    Strip internal IDs, JSON blocks, URLs, markdown syntax, and technical metadata
    while preserving natural spoken meaning and Indian currency/property units.
    """
    if not text or not text.strip():
        return ""

    cleaned = text.strip()
    # Remove URLs and inline JSON objects/arrays
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    cleaned = re.sub(r"\{[^{}]{0,400}\}", "", cleaned)
    # Remove markdown formatting characters
    cleaned = re.sub(r"[*_`#>~|]", " ", cleaned)
    # Remove internal record codes like (LD-1001), LD-1022, PR-2001, AP-3012, RM-4013, CV-001, CN-01, cnf_abc
    cleaned = re.sub(r"\(\s*(?:LD|PR|AP|RM|CV|CN|BP)-\d+\s*\)", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b(?:LD|PR|AP|RM|CV|CN|BP)-\d+\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bcnf_[a-f0-9]+\b", "", cleaned, flags=re.IGNORECASE)
    # Remove noisy all-caps simulation parenthetical so it's not yelled robotically; keep human disclosure
    cleaned = re.sub(
        r"\(\s*DEMO SIMULATION\s*[—-]\s*NO REAL CALL PLACED\s*\)",
        "Note: this is a demo simulation and no real call is placed.",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Expand Indian real estate & currency notations for natural speech
    cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*(?:Cr|Crore|Crores)\b", r"\1 crore rupees", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"₹\s*(\d+(?:\.\d+)?)\s*(?:Lakh|Lakhs|L)\b", r"\1 lakh rupees", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"₹\s*([\d,]+)", lambda m: f"{m.group(1).replace(',', '')} rupees", cleaned)
    cleaned = re.sub(r"\b([1-5])\s*[-]?\s*BHK\b", r"\1 B H K", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bsq\.?\s*ft\.?\b", "square feet", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bIST\b", "I S T", cleaned)
    cleaned = cleaned.replace("&", " and ").replace("—", ", ").replace("–", " to ")
    # Collapse leftover empty parens and whitespace
    cleaned = re.sub(r"\(\s*\)", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _normalize_hinglish_for_en_pipeline(text: str) -> str:
    """
    Improve English G2P pronunciation of common Hinglish words and Bhubaneswar localities
    without altering displayed text.
    """
    replacements = [
        (r"\bPatia\b", "Patiya"),
        (r"\bSaheed\b", "Shaheed"),
        (r"\bNamaste\b", "Namastay"),
        (r"\bmein\b", "may"),
        (r"\bhai\b", "hay"),
        (r"\bhain\b", "hain"),
        (r"\bnahi\b", "nahee"),
        (r"\bchahiye\b", "chaahiye"),
        (r"\bdikhao\b", "dikhaao"),
        (r"\bbatao\b", "bataao"),
        (r"\bbatayein\b", "bataayen"),
        (r"\bchunein\b", "chunen"),
        (r"\bpoochho\b", "poochho"),
        (r"\baaj\b", "aaj"),
        (r"\byaad\b", "yaad"),
        (r"\bkripya\b", "kripaya"),
        (r"\bdoon\b", "doon"),
    ]
    out = text
    for pat, repl in replacements:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    return out


def _split_sentences(text: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"(?<=[।.!?])\s+|\n+", text) if p.strip()]
    return parts if parts else [text]


def _resolve_voice(
    detected_lang: str,
    requested_voice: Optional[str],
    preferred_en_voice: Optional[str],
    preferred_hi_voice: Optional[str],
) -> tuple[str, str]:
    if requested_voice and requested_voice in VOICE_CATALOG:
        info = VOICE_CATALOG[requested_voice]
        return info["id"], info["kokoro_lang"]

    if detected_lang == "hi":
        hi_v = preferred_hi_voice if preferred_hi_voice in VOICE_CATALOG else settings.TTS_DEFAULT_HI_VOICE
        if VOICE_CATALOG[hi_v]["language"] != "hi":
            hi_v = settings.TTS_DEFAULT_HI_VOICE
        return hi_v, "h"

    # Both English and Romanized Hinglish use the English pipeline to preserve English real-estate terms
    en_v = preferred_en_voice if preferred_en_voice in VOICE_CATALOG else settings.TTS_DEFAULT_EN_VOICE
    if VOICE_CATALOG[en_v]["language"] != "en":
        en_v = settings.TTS_DEFAULT_EN_VOICE
    return en_v, "a"


def synthesize_speech(
    text: str,
    language_hint: Optional[str] = None,
    requested_voice: Optional[str] = None,
    speed: float = 1.0,
    preferred_en_voice: Optional[str] = None,
    preferred_hi_voice: Optional[str] = None,
) -> SpeechSynthesisResult:
    """Synthesize natural neural WAV audio using cached Kokoro-82M CPU pipelines."""
    global _last_generation_ms, _last_error

    sanitized = sanitize_text_for_speech(text)
    if not sanitized:
        raise ValueError("Text contains no speakable content after sanitization.")
    if len(sanitized) > settings.TTS_MAX_CHARS:
        sanitized = sanitized[: settings.TTS_MAX_CHARS]

    _ensure_loaded()

    detected_lang = detect_speech_language(sanitized, language_hint)
    voice_id, kokoro_lang = _resolve_voice(detected_lang, requested_voice, preferred_en_voice, preferred_hi_voice)

    spoken_input = (
        _normalize_hinglish_for_en_pipeline(sanitized)
        if kokoro_lang == "a" and detected_lang == "hinglish"
        else sanitized
    )
    sentences = _split_sentences(spoken_input)
    pause_samples = np.zeros(int(SAMPLE_RATE * INTER_SENTENCE_PAUSE_SEC), dtype=np.float32)

    clamped_speed = max(0.5, min(2.0, float(speed)))
    t0 = time.perf_counter()
    audio_segments: List[np.ndarray] = []

    with _infer_lock:
        pipe = _pipelines[kokoro_lang]
        for idx, sentence in enumerate(sentences):
            try:
                for _gs, _ps, audio in pipe(sentence, voice=voice_id, speed=clamped_speed):
                    if audio is not None:
                        arr = audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
                        audio_segments.append(arr.astype(np.float32))
                if idx < len(sentences) - 1 and audio_segments:
                    audio_segments.append(pause_samples)
            except Exception as exc:
                _last_error = str(exc)
                logger.warning("Kokoro synthesis skipped segment (%s): %s", sentence[:40], exc)

    if not audio_segments:
        raise TTSUnavailableError("Kokoro TTS produced no audio segments for the provided input.")

    combined = np.concatenate(audio_segments)
    buf = io.BytesIO()
    sf.write(buf, combined, SAMPLE_RATE, format="WAV", subtype="PCM_16")
    wav_bytes = buf.getvalue()

    gen_ms = int((time.perf_counter() - t0) * 1000)
    _last_generation_ms = gen_ms
    duration_sec = round(len(combined) / SAMPLE_RATE, 2)

    return SpeechSynthesisResult(
        wav_bytes=wav_bytes,
        voice_used=voice_id,
        kokoro_lang=kokoro_lang,
        detected_language=detected_lang,
        sanitized_text=spoken_input,
        duration_sec=duration_sec,
        generation_ms=gen_ms,
    )


def get_tts_status() -> Dict[str, Any]:
    ram_mb: Optional[float] = None
    try:
        import psutil
        ram_mb = round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        pass

    return {
        "enabled": settings.ENABLE_NEURAL_TTS,
        "available": settings.ENABLE_NEURAL_TTS and _packages_installed(),
        "model_loaded": _model is not None,
        "model_id": settings.TTS_MODEL_REPO,
        "license": "Apache-2.0",
        "device": settings.TTS_DEVICE,
        "ram_rss_mb": ram_mb,
        "last_generation_ms": _last_generation_ms,
        "last_error": _last_error,
        "voices": [
            {
                "id": v["id"],
                "label": v["label"],
                "language": v["language"],
                "accent_note": v["accent_note"],
                "gender": v["gender"],
            }
            for v in VOICE_CATALOG.values()
        ],
    }
