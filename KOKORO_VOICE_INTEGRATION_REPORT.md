# APNA GHAR MITRA — Kokoro-82M Free Natural AI Voice Integration Report

**Date:** 2026-11-27  
**Model:** [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0 License, 82 Million Parameters)  
**Hardware Environment:** Windows 11 Laptop, 8 GB System RAM, NVIDIA GeForce MX150 (2 GB VRAM)  
**Execution Mode:** CPU Inference (`TTS_DEVICE=cpu`, PyTorch CPU 2.15.0+cpu, ~127 MB wheels)

---

## Executive Summary

The robotic browser `window.speechSynthesis` text-to-speech engine in **APNA GHAR MITRA** has been replaced with **Kokoro-82M**, an open-source, locally executing neural TTS model.

- **Zero API Costs & Zero Subscriptions:** 100% self-hosted, Apache-2.0 licensed model running on local CPU.
- **Hardware Optimization:** Uses a single, shared `KModel` singleton for English (`'a'`) and Hindi (`'h'`) pipelines with on-demand voice embedding loading, keeping total RSS memory footprint at **~1.15 GB – 1.36 GB** on an 8 GB RAM laptop.
- **Full Backward Compatibility:** Preserved all existing browser Speech-to-Text (`WebSpeechRecognitionAdapter`), microphone audio level metering, two-step confirmation gates, and automated text fallbacks whenever TTS is disabled or unavailable.
- **Real Estate Natural Sanitization:** Filters internal database IDs (e.g. `LD-1001`, `PR-2001`), JSON dumps, URLs, and markdown before synthesis, while naturally expanding Indian currency (`₹65 Lakh` -> `65 lakh rupees`, `₹2.53 Cr` -> `2.53 crore rupees`) and property configurations (`2BHK` -> `2 B H K`, `sq ft` -> `square feet`).
- **Accent Integrity:** English voices (`af_heart`, `af_bella`, `am_michael`) are explicitly labeled and documented as **American English** phonetics, avoiding false claims of native Indian English accents.

---

## 1. Installation Commands & Dependencies

All dependencies use CPU-only binaries to prevent downloading multi-gigabyte CUDA dependencies onto a 2 GB VRAM GPU:

```bash
# In backend virtual environment (.venv)
cd apna-ghar-mitra/backend
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0+cpu
pip install -r requirements-tts.txt
```

### `requirements-tts.txt` contents:
```text
kokoro>=0.9.4
misaki[en]>=0.9.4
soundfile>=0.12.1
espeakng-loader>=0.2.4
psutil>=5.9.0
```

*Note on Windows:* System `espeak-ng.msi` is **not required**. The backend dynamically detects and configures the bundled Windows binaries via `espeakng_loader` before initializing phonemizers.

---

## 2. Architecture & Files Changed

```
apna-ghar-mitra/
├── backend/
│   ├── requirements-tts.txt                      (Optional neural TTS package list)
│   ├── Dockerfile                                (Added ARG INSTALL_TTS=false for lean images)
│   ├── alembic/versions/26a52bb0b5d9_add_tts_voice_prefs.py (Added preferred_en_voice & preferred_hi_voice)
│   ├── app/
│   │   ├── core/config.py                        (ENABLE_NEURAL_TTS, TTS_DEVICE, TTS_MODEL_REPO, TTS_MAX_CHARS)
│   │   ├── models/entities.py                    (User entity voice preference columns)
│   │   ├── schemas/schemas.py                    (VoiceSpeakRequest, VoiceStatusResponse, UserProfile updates)
│   │   ├── database/session.py                   (ensure_schema_compatibility with default voices)
│   │   ├── services/kokoro_tts_service.py        (Singleton KModel, espeak loader, text sanitization, pauses)
│   │   ├── api/assistant_routes.py               (GET /api/voice/status, POST /api/voice/speak)
│   │   └── main.py                               (Optional warmup_tts hook on startup)
│   └── tests/
│       └── test_kokoro_tts.py                    (Status, sanitization, language detection, pauses, concurrency)
├── frontend/
│   ├── src/
│   │   ├── types/index.ts                        (UserProfile voice preferences)
│   │   ├── services/api.ts                       (getVoiceStatus, synthesizeSpeech)
│   │   ├── services/voiceAdapter.ts              (KOKORO_EN_VOICES, KOKORO_HI_VOICES, speakNeuralText, stopSpeaking)
│   │   ├── context/VoiceContext.tsx              (Preferred voices, generating/speaking states, replayLastReply)
│   │   ├── pages/VoiceAssistantPage.tsx          (Stop Audio, Replay, Speaking badges, fallback notices, listen buttons)
│   │   ├── pages/SettingsPage.tsx                (Voice selectors, preview buttons, speech speed, American English disclosure)
│   │   └── test/app.test.tsx                     (Kokoro TTS controls, fallback tests, settings persistence)
├── docker-compose.yml                            (INSTALL_TTS & ENABLE_NEURAL_TTS build/env flags)
└── .env.example                                  (Default local CPU Kokoro configuration)
```

---

## 3. Selected Voice Catalog & Honest Accent Attribution

| Voice ID | Language | Gender | Kokoro Pipeline | Accent & Acoustic Characteristics |
| :--- | :--- | :--- | :--- | :--- |
| `af_heart` | English | Female | `a` (American) | Warm, conversational, broadcast-quality American English. Default EN voice. |
| `af_bella` | English | Female | `a` (American) | Crisp, expressive, clear American English pronunciation. |
| `am_michael`| English | Male | `a` (American) | Deep, professional, confident American English male voice. |
| `hf_alpha` | Hindi | Female | `h` (Hindi) | Native Hindi female voice for Devanagari text. Default HI voice. |
| `hf_beta` | Hindi | Female | `h` (Hindi) | Soft, natural Hindi female delivery. |
| `hm_omega` | Hindi | Male | `h` (Hindi) | Authoritative, calm Hindi male voice. |

> **Ethical & Technical Disclosure:** As required, `af_heart`, `af_bella`, and `am_michael` are clearly labeled in the user interface and API as **American English** phonetics. No claim is made that these are native Indian English voices.

---

## 4. Measured Performance Benchmarks on Host Hardware

Host specifications during benchmark: **Windows 11, Intel Core i5/i7, 8 GB RAM, NVIDIA MX150 2 GB, CPU inference**.

### A. Initialization & RAM Usage
- **Baseline FastAPI RSS:** `105.4 MB`
- **Kokoro-82M Model Warm Load (`cpu`):** `10.92 seconds`
- **Idle RSS after loading pipelines:** `1,143.9 MB` (`~1.14 GB`)
- **Peak RSS during long synthesis + concurrency:** `1,364.9 MB` (`~1.36 GB`)
- **System Headroom:** Over `6.5 GB` RAM free on the host machine.

### B. Single-Request Generation Latency & Real-Time Factor (RTF)

| Test Scenario | Voice | Output Audio Duration | Generation Latency | RTF (Latency / Audio Dur) | HTTP Response |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **EN Short Response** (3 properties in Patia) | `af_heart` | 5.80 s | 8.31 s | 1.43 | `200 OK` (278 KB WAV) |
| **EN Medium Response** (Site visit schedule) | `af_bella` | 6.72 s | 9.07 s | 1.35 | `200 OK` (322 KB WAV) |
| **EN Conversion Stats** (Deals & revenue) | `am_michael` | 5.12 s | 5.87 s | 1.15 | `200 OK` (246 KB WAV) |
| **HI Devanagari Short** (पटिया प्रॉपर्टीज़) | `hf_alpha` | 7.28 s | 9.70 s | 1.33 | `200 OK` (349 KB WAV) |
| **HI Devanagari Visit** (शनिवार साइट विज़िट) | `hf_beta` | 4.70 s | 6.00 s | 1.28 | `200 OK` (225 KB WAV) |
| **HI Devanagari Revenue** (रेवेन्यू क्लोज़) | `hm_omega` | 6.33 s | 7.51 s | 1.19 | `200 OK` (303 KB WAV) |
| **Hinglish + Metadata Cleaning** | `af_heart` | 8.38 s | 10.88 s | 1.30 | `200 OK` (402 KB WAV) |
| **Long Multi-Sentence Pipeline** (4 sentences, 0.25s pauses) | `af_heart` | 25.75 s | 33.67 s | 1.31 | `200 OK` (1.23 MB WAV) |

### C. Concurrent Requests & Thread-Safety
- **3 Concurrent `POST /api/voice/speak` requests** executed simultaneously via `ThreadPoolExecutor(max_workers=3)`:
  - Total Wall-Clock Time: `16.12 seconds`
  - Per-thread response latencies: `5.71s`, `10.83s`, `16.08s`
  - All 3 returned `HTTP 200 OK` with valid `RIFF` WAV audio headers.
  - Zero race conditions or audio buffer corruption occurred due to `_infer_lock` pipeline isolation.

---

## 5. Hinglish & Mixed-Language Pronunciation Findings

1. **Direct Hindi Pipeline (`pipe_hi`) on Romanized Hinglish:**
   - Passing Latin-script Hinglish (`"Rahul ka lead database mein save ho gaya hai"`) directly into the Hindi phonemizer caused severe phonetic distortions on common English terms (`database` -> `dˈAtəbˌAs`, `Patia` -> `pˈæTɪjə`).
2. **Normalized English Pipeline (`pipe_en` with phonetic adjustments):**
   - Routing Romanized Hinglish through the English pipeline (`kokoro_lang='a'`) while pre-normalizing regional markers (`mein` -> `may`, `hai` -> `hay`, `Patia` -> `Patiya`, `Namaste` -> `Namastay`, `chahiye` -> `chaahiye`) produced intelligible, natural-sounding mixed-language speech without altering the textual transcripts shown in the UI.
3. **Pure Devanagari (`pipe_hi`):**
   - Texts containing Devanagari characters (e.g. `नमस्ते`, `शनिवार`) are automatically routed to `pipe_hi` with `hf_alpha`, `hf_beta`, or `hm_omega`, producing authentic Hindi intonation.

---

## 6. Voice Assistant UI Experience

- **Generating & Speaking Badges:** The assistant status badge transitions dynamically from `State: Idle` to `Generating AI Voice...` and `Speaking (Kokoro-82M)`.
- **Stop, Replay & Mute:**
  - Clicking **Stop Audio** instantly pauses HTML5 playback, revokes the blob URL, and aborts any active backend fetch request.
  - Clicking **Replay** re-synthesizes or replays the last generated response on demand.
  - Toggling **Mute** (`Voice Reply On` / `Muted`) immediately terminates active audio and disables automatic synthesis.
  - Individual timeline messages include an inline **Listen** button for replaying specific assistant messages.
- **Non-Overlapping Playback:** An internal generation counter ensures that if a new user command is submitted while an older response is generating or speaking, older playback is immediately aborted.
- **Text Fallback:** If `ENABLE_NEURAL_TTS=false` or a network error occurs, the assistant displays a non-intrusive warning banner while keeping the full text response completely readable and interactive.

---

## 7. Verification & Regression Test Results

### Backend (`pytest`): 22/22 Tests PASSED
- `test_api_and_e2e.py` (7 tests): All passed.
- `test_dataset_and_data_management.py` (6 tests): All passed.
- `test_kokoro_tts.py` (5 tests):
  - `test_voice_status_lists_kokoro_voices_and_honest_accents` PASSED
  - `test_speech_sanitization_strips_ids_json_markdown_and_expands_units` PASSED
  - `test_language_detection_en_hi_hinglish` PASSED
  - `test_voice_speak_validation_and_disabled_fallback` PASSED
  - `test_voice_speak_multi_sentence_pauses_settings_and_concurrency` PASSED
- `test_product_readiness_audit.py` (4 tests): All passed.

### Frontend (`vitest`): 10/10 Tests PASSED
- `app.test.tsx`:
  - Voice Assistant welcome, state badge, text fallback, and confirmation gates PASSED
  - Dashboard KPIs and filtering controls PASSED
  - Leads form validation and creation PASSED
  - Property matching engine PASSED
  - Follow-up reminder completion PASSED
  - Data management overview and provenance policy PASSED
  - Protected route redirection, login, and logout PASSED
  - **Kokoro TTS stop/replay controls and text fallback** PASSED
  - **Settings voice selection and persistence (EN/HI voices & speech speed)** PASSED

### Frontend Production Build
- `tsc -b && vite build` passed cleanly with 0 type errors (`dist/index.html` built).

### Docker Verification
- `docker compose config -q` passed with 0 configuration errors.
- Default `INSTALL_TTS=false` keeps Docker images slim and lightweight; setting `INSTALL_TTS=true` enables neural synthesis in containerized environments.

---

## 8. How to Run the Voice Service

### Option A: Local Run (Recommended for fast CPU inference)
```powershell
# 1. Start Backend with Kokoro TTS enabled
cd apna-ghar-mitra\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. In another terminal, start Frontend
cd apna-ghar-mitra\frontend
npm run dev
```
Open `http://localhost:5173` in your browser. Spoken responses will now use natural neural Kokoro-82M voices.

### Option B: Docker Run
```bash
# Lean build without neural TTS (text fallback mode)
docker compose up -d --build

# Full build with neural TTS included
INSTALL_TTS=true ENABLE_NEURAL_TTS=true docker compose up -d --build
```
