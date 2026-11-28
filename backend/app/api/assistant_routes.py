from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from app.agents import orchestrator
from app.core.security import get_optional_auth_user
from app.database.session import get_db
from app.models.entities import AssistantLog, User
from app.schemas.schemas import (
    AssistantConfirmRequest,
    AssistantMessageRequest,
    AssistantResponse,
    VoiceSpeakRequest,
    VoiceStatusResponse,
)
from app.services import kokoro_tts_service

router = APIRouter()


@router.post("/assistant/message", response_model=AssistantResponse, tags=["Assistant"])
def api_assistant_message(
    payload: AssistantMessageRequest,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return orchestrator.handle_message(db, payload)


@router.post("/assistant/confirm", response_model=AssistantResponse, tags=["Assistant"])
def api_assistant_confirm(
    payload: AssistantConfirmRequest,
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    return orchestrator.handle_confirmation(db, payload)


@router.get("/assistant/history", tags=["Assistant"])
def api_assistant_history(
    session_id: str = "default-session",
    db: Session = Depends(get_db),
    _auth_user=Depends(get_optional_auth_user),
):
    logs = (
        db.query(AssistantLog)
        .filter(AssistantLog.session_id == session_id)
        .order_by(AssistantLog.created_at.asc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": l.id,
            "user_message": l.user_message,
            "recognized_language": l.recognized_language,
            "intent": l.intent,
            "status": l.status,
            "assistant_reply": l.assistant_reply,
            "action_summary": l.action_summary,
            "created_at": l.created_at,
        }
        for l in logs
    ]


@router.get("/voice/status", response_model=VoiceStatusResponse, tags=["Voice TTS"])
def api_voice_status(_auth_user=Depends(get_optional_auth_user)):
    return kokoro_tts_service.get_tts_status()


@router.post("/voice/speak", tags=["Voice TTS"])
async def api_voice_speak(
    payload: VoiceSpeakRequest,
    db: Session = Depends(get_db),
    auth_user=Depends(get_optional_auth_user),
):
    profile = auth_user or db.query(User).first()
    speed = payload.speed if payload.speed is not None else (profile.speech_speed if profile else 1.0)
    pref_en = profile.preferred_en_voice if profile else None
    pref_hi = profile.preferred_hi_voice if profile else None

    if payload.voice and payload.voice not in kokoro_tts_service.VOICE_CATALOG:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported voice '{payload.voice}'. Allowed: {list(kokoro_tts_service.VOICE_CATALOG.keys())}",
        )

    try:
        result = await run_in_threadpool(
            kokoro_tts_service.synthesize_speech,
            payload.text,
            payload.language,
            payload.voice,
            speed,
            pref_en,
            pref_hi,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except kokoro_tts_service.TTSUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    return Response(
        content=result.wav_bytes,
        media_type="audio/wav",
        headers={
            "X-Voice-Used": result.voice_used,
            "X-Voice-Language": result.detected_language,
            "X-Generation-Ms": str(result.generation_ms),
            "X-Audio-Duration-Sec": str(result.duration_sec),
            "X-TTS-Mode": "kokoro-82m-cpu",
            "Cache-Control": "no-store",
        },
    )
