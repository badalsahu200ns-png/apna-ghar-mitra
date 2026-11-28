# Apna Ghar Mitra — System Architecture

## 1. High-Level Flow

```
User (Voice / Text)
  │
  ▼
Frontend Web Speech Adapter (SpeechRecognition / SpeechSynthesis / Text Fallback)
  │  POST /api/assistant/message
  ▼
Assistant Orchestrator (backend/app/agents/orchestrator.py)
  ├─► Deterministic Multilingual Intent Parser & Entity Extractor
  ├─► Validation & Missing-Field Clarification Gate
  ├─► Confirmation Token Generator (for DB writes & call workflows)
  │
  ▼  POST /api/assistant/confirm (after explicit user approval)
Domain Agents & Services
  ├─► LeadManagementAgent       -> lead_service.py (duplicate protection + timeline)
  ├─► PropertyMatchingAgent     -> property_service.py (strict Available-only matching)
  ├─► CallingAgent              -> calling_service.py (DEMO SIMULATION — NO REAL CALL PLACED)
  ├─► AppointmentAgent          -> appointment_service.py (Asia/Kolkata slots + conflict check)
  ├─► FollowupAgent             -> reminder_service.py (reminders + in-app notifications)
  ├─► SalesIntelligenceAgent    -> analytics_service.py (live SQL KPIs & targets)
  └─► RealEstateMentorAgent     -> Mitra Academy modules + educational disclaimers
  │
  ▼
SQLAlchemy ORM + SQLite (Persistent Database)
```

## 2. Voice Responsibility Separation

1. Speech recognition (`WebSpeechRecognitionAdapter` in `frontend/src/services/voiceAdapter.ts`)
2. Live & editable transcription (`VoiceContext.tsx`)
3. Intent detection (`intent_parser.py`)
4. Entity extraction (`intent_parser.py`)
5. Validation & clarification (`orchestrator.py`)
6. Explicit confirmation gate (`AssistantLog` confirmation tokens)
7. Business operation execution (domain services)
8. Structured response generation (`AssistantResponse`)
9. Speech synthesis (`speakText` in `voiceAdapter.ts`)
