from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# --- Common / Health ---
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=1, max_length=128)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: Optional[str] = Field(default=None, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    business_name: str = Field(default="Odisha Homes & Associates", min_length=2, max_length=160)
    role: str = Field(default="consultant", pattern=r"^(consultant|manager|admin)$")


class AdminSetupRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: Optional[str] = Field(default=None, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    business_name: str = Field(default="Apna Ghar Mitra Agency", min_length=2, max_length=160)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str
    full_name: str
    role: str
    is_demo: bool


class AuthConfigResponse(BaseModel):
    auth_required: bool
    demo_mode: bool
    app_env: str
    allow_registration: bool
    has_admin: bool = True
    needs_setup: bool = False


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    timezone: str
    database_connected: bool
    timestamp: str


# --- User & Settings ---
class UserProfileOut(BaseModel):
    id: int
    username: str
    full_name: str
    business_name: str
    role: str = "consultant"
    phone: Optional[str] = None
    email: Optional[str] = None
    preferred_language: str
    preferred_en_voice: str = "af_heart"
    preferred_hi_voice: str = "hf_alpha"
    speech_speed: float
    theme_preference: str
    notification_preferences: Dict[str, Any]
    is_demo: bool

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    business_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=24)
    email: Optional[str] = Field(default=None, max_length=160)
    preferred_language: Optional[str] = None
    preferred_en_voice: Optional[str] = Field(default=None, pattern=r"^(af_heart|af_bella|am_michael)$")
    preferred_hi_voice: Optional[str] = Field(default=None, pattern=r"^(hf_alpha|hf_beta|hm_omega)$")
    speech_speed: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    theme_preference: Optional[str] = None
    notification_preferences: Optional[Dict[str, Any]] = None


# --- Neural TTS (Kokoro-82M) ---
class VoiceSpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    language: Optional[str] = Field(default=None, max_length=32)
    voice: Optional[str] = Field(default=None, max_length=32)
    speed: Optional[float] = Field(default=None, ge=0.5, le=2.0)


class VoiceOptionInfo(BaseModel):
    id: str
    label: str
    language: str
    accent_note: str
    gender: str


class VoiceStatusResponse(BaseModel):
    enabled: bool
    available: bool
    model_loaded: bool
    model_id: str
    license: str
    device: str
    ram_rss_mb: Optional[float] = None
    last_generation_ms: Optional[int] = None
    last_error: Optional[str] = None
    voices: List[VoiceOptionInfo]


# --- Consultants & Builder Projects ---
class ConsultantOut(BaseModel):
    id: int
    consultant_code: str
    full_name: str
    role: str
    specialization_localities: List[str]
    phone_demo: Optional[str] = None
    email_demo: Optional[str] = None
    active: bool
    data_source: str
    verification_status: str

    model_config = {"from_attributes": True}


class BuilderProjectOut(BaseModel):
    id: int
    project_code: str
    project_name: str
    builder_name: str
    locality: str
    rera_status_note: str
    unit_configurations: List[str]
    starting_price: Optional[int] = None
    completion_stage: str
    total_demo_units: int
    data_source: str
    verification_status: str
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    verification_date: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Interactions ---
class InteractionCreate(BaseModel):
    interaction_type: str = Field(default="Note", max_length=48)
    direction: str = Field(default="Internal", max_length=24)
    summary: str = Field(..., min_length=2, max_length=280)
    outcome: Optional[str] = Field(default=None, max_length=64)
    duration_seconds: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None


class InteractionOut(BaseModel):
    id: int
    lead_id: int
    interaction_type: str
    direction: str
    summary: str
    outcome: Optional[str] = None
    duration_seconds: Optional[int] = None
    notes: Optional[str] = None
    metadata_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Leads ---
class LeadBase(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=160)
    preferred_language: str = Field(default="Hinglish", max_length=32)
    preferred_locality: Optional[str] = Field(default=None, max_length=120)
    property_type: str = Field(default="Apartment", max_length=64)
    configuration: Optional[str] = Field(default=None, max_length=32)
    min_budget: Optional[int] = Field(default=None, ge=0)
    max_budget: Optional[int] = Field(default=None, ge=0)
    transaction_type: str = Field(default="Buy", max_length=16)
    purpose: str = Field(default="Self-Use", max_length=64)
    scenario: Optional[str] = Field(default="First-time homebuyer", max_length=80)
    buying_timeline: Optional[str] = Field(default="3-6 months", max_length=64)
    lead_source: str = Field(default="Direct", max_length=64)
    status: str = Field(default="New", max_length=40)
    priority: str = Field(default="Medium", max_length=16)
    assigned_agent: str = Field(default="Badal Sahu", max_length=120)
    consultant_id: Optional[int] = None
    consent_status: str = Field(default="Opted In (Demo)", max_length=48)
    next_follow_up_date: Optional[str] = Field(default=None, max_length=20)
    deal_value: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None
    data_source: str = Field(default="Broker Supplied", max_length=64)
    verification_status: str = Field(default="Pending Verification", max_length=32)
    source_name: Optional[str] = Field(default=None, max_length=160)
    source_date: Optional[str] = Field(default=None, max_length=20)
    verification_date: Optional[str] = Field(default=None, max_length=20)

    @field_validator("max_budget")
    @classmethod
    def check_budget_range(cls, v, info):
        min_b = info.data.get("min_budget")
        if v is not None and min_b is not None and v < min_b:
            raise ValueError("max_budget cannot be lower than min_budget")
        return v


class LeadCreate(LeadBase):
    allow_duplicate: bool = False


class LeadUpdate(BaseModel):
    customer_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=160)
    preferred_language: Optional[str] = None
    preferred_locality: Optional[str] = None
    property_type: Optional[str] = None
    configuration: Optional[str] = None
    min_budget: Optional[int] = Field(default=None, ge=0)
    max_budget: Optional[int] = Field(default=None, ge=0)
    transaction_type: Optional[str] = None
    purpose: Optional[str] = None
    scenario: Optional[str] = None
    buying_timeline: Optional[str] = None
    lead_source: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_agent: Optional[str] = None
    consultant_id: Optional[int] = None
    consent_status: Optional[str] = None
    next_follow_up_date: Optional[str] = None
    deal_value: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = None
    data_source: Optional[str] = None
    verification_status: Optional[str] = None
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    verification_date: Optional[str] = None

    @field_validator("max_budget")
    @classmethod
    def check_update_budget_range(cls, v, info):
        min_b = info.data.get("min_budget")
        if v is not None and min_b is not None and v < min_b:
            raise ValueError("max_budget cannot be lower than min_budget")
        return v


class LeadOut(BaseModel):
    id: int
    lead_code: str
    customer_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    preferred_language: str
    preferred_locality: Optional[str] = None
    property_type: str
    configuration: Optional[str] = None
    min_budget: Optional[int] = None
    max_budget: Optional[int] = None
    transaction_type: str
    purpose: str
    scenario: Optional[str] = None
    buying_timeline: Optional[str] = None
    lead_source: str
    status: str
    priority: str
    assigned_agent: str
    consultant_id: Optional[int] = None
    consent_status: str
    last_interaction_at: Optional[datetime] = None
    next_follow_up_date: Optional[str] = None
    deal_value: Optional[int] = None
    notes: Optional[str] = None
    data_source: str
    verification_status: str
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    verification_date: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LeadDetailOut(LeadOut):
    interactions: List[InteractionOut] = Field(default_factory=list)


# --- Properties ---
class PropertyBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    project_id: Optional[int] = None
    project_name: Optional[str] = Field(default=None, max_length=180)
    property_type: str = Field(..., max_length=64)
    transaction_type: str = Field(default="Buy", max_length=16)
    configuration: str = Field(..., max_length=32)
    location: str = Field(..., max_length=120)
    full_address: str = Field(..., max_length=300)
    price: int = Field(..., gt=0)
    price_note: str = Field(default="Illustrative Demo Price", max_length=80)
    area_sqft: int = Field(..., gt=0)
    carpet_area_sqft: Optional[int] = Field(default=None, gt=0)
    built_up_area_sqft: Optional[int] = Field(default=None, gt=0)
    bedrooms: int = Field(default=2, ge=0)
    bathrooms: int = Field(default=2, ge=0)
    furnishing: str = Field(default="Semi-Furnished", max_length=32)
    facing: str = Field(default="East", max_length=24)
    parking: str = Field(default="1 Covered Car Parking", max_length=64)
    amenities: List[str] = Field(default_factory=list)
    description: str = Field(..., min_length=5)
    builder_or_owner: str = Field(..., max_length=160)
    contact_details: str = Field(..., max_length=160)
    availability_status: str = Field(default="Available", max_length=32)
    listing_date: Optional[str] = None
    images: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    data_source: str = Field(default="Broker Supplied", max_length=64)
    verification_status: str = Field(default="Pending Verification", max_length=32)
    source_name: Optional[str] = Field(default=None, max_length=160)
    source_date: Optional[str] = Field(default=None, max_length=20)
    verification_date: Optional[str] = Field(default=None, max_length=20)


class PropertyCreate(PropertyBase):
    pass


class PropertyUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    property_type: Optional[str] = None
    transaction_type: Optional[str] = None
    configuration: Optional[str] = None
    location: Optional[str] = None
    full_address: Optional[str] = None
    price: Optional[int] = Field(default=None, gt=0)
    price_note: Optional[str] = None
    area_sqft: Optional[int] = Field(default=None, gt=0)
    carpet_area_sqft: Optional[int] = Field(default=None, gt=0)
    built_up_area_sqft: Optional[int] = Field(default=None, gt=0)
    bedrooms: Optional[int] = Field(default=None, ge=0)
    bathrooms: Optional[int] = Field(default=None, ge=0)
    furnishing: Optional[str] = None
    facing: Optional[str] = None
    parking: Optional[str] = None
    amenities: Optional[List[str]] = None
    description: Optional[str] = None
    builder_or_owner: Optional[str] = None
    contact_details: Optional[str] = None
    availability_status: Optional[str] = None
    listing_date: Optional[str] = None
    images: Optional[List[str]] = None
    notes: Optional[str] = None
    data_source: Optional[str] = None
    verification_status: Optional[str] = None
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    verification_date: Optional[str] = None


class PropertyOut(BaseModel):
    id: int
    property_code: str
    title: str
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    property_type: str
    transaction_type: str
    configuration: str
    location: str
    full_address: str
    price: int
    price_note: str
    area_sqft: int
    carpet_area_sqft: Optional[int] = None
    built_up_area_sqft: Optional[int] = None
    bedrooms: int
    bathrooms: int
    furnishing: str
    facing: str
    parking: str
    amenities: List[str]
    description: str
    builder_or_owner: str
    contact_details: str
    availability_status: str
    listing_date: str
    images: List[str]
    notes: Optional[str] = None
    is_demo: bool
    data_source: str
    verification_status: str
    source_name: Optional[str] = None
    source_date: Optional[str] = None
    verification_date: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PropertyMatchRequest(BaseModel):
    lead_id: Optional[int] = None
    preferred_locality: Optional[str] = None
    configuration: Optional[str] = None
    property_type: Optional[str] = None
    min_budget: Optional[int] = None
    max_budget: Optional[int] = None
    transaction_type: str = "Buy"


class MatchedPropertyItem(BaseModel):
    property: PropertyOut
    match_score: int
    is_exact_match: bool
    match_reasons: List[str]
    mismatch_notes: List[str] = Field(default_factory=list)


class PropertyMatchResponse(BaseModel):
    lead_id: Optional[int] = None
    customer_name: Optional[str] = None
    criteria_summary: str
    exact_matches: List[MatchedPropertyItem]
    nearby_alternatives: List[MatchedPropertyItem]
    explanation: str


class PropertyCompareRequest(BaseModel):
    property_ids: List[int] = Field(default_factory=list)
    preferred_locality: Optional[str] = None
    configuration: Optional[str] = None
    max_budget: Optional[int] = Field(default=None, ge=0)


class ComparedPropertyItem(BaseModel):
    property: PropertyOut
    price_per_sqft: int
    amenity_count: int


class PropertyCompareResponse(BaseModel):
    compared_properties: List[ComparedPropertyItem]
    highlights: Dict[str, Any]
    summary: str


# --- Appointments ---
class AppointmentBase(BaseModel):
    lead_id: int
    property_id: Optional[int] = None
    appointment_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    meeting_location: str = Field(..., min_length=2, max_length=240)
    appointment_type: str = Field(default="Property Site Visit", max_length=64)
    assigned_agent: Optional[str] = Field(default=None, max_length=120)
    status: str = Field(default="Scheduled", max_length=32)
    notes: Optional[str] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    property_id: Optional[int] = None
    appointment_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    start_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    end_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    meeting_location: Optional[str] = None
    appointment_type: Optional[str] = None
    assigned_agent: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AppointmentOut(BaseModel):
    id: int
    appointment_code: str
    lead_id: int
    property_id: Optional[int] = None
    customer_name: str
    property_title: Optional[str] = None
    appointment_date: str
    start_time: str
    end_time: str
    meeting_location: str
    appointment_type: str
    assigned_agent: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SlotOption(BaseModel):
    start_time: str
    end_time: str
    label: str
    is_available: bool
    conflict_reason: Optional[str] = None


class AvailableSlotsResponse(BaseModel):
    date: str
    timezone: str
    assigned_agent: str
    slots: List[SlotOption]


# --- Reminders / Follow-ups ---
class ReminderBase(BaseModel):
    lead_id: Optional[int] = None
    customer_name: Optional[str] = None
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    due_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    due_time: str = Field(default="10:30", pattern=r"^\d{2}:\d{2}$")
    priority: str = Field(default="Medium", max_length=16)
    status: str = Field(default="Pending", max_length=24)


class ReminderCreate(ReminderBase):
    pass


class ReminderUpdate(BaseModel):
    lead_id: Optional[int] = None
    customer_name: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    due_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    priority: Optional[str] = None
    status: Optional[str] = None


class ReminderOut(BaseModel):
    id: int
    reminder_code: str
    lead_id: Optional[int] = None
    customer_name: Optional[str] = None
    title: str
    description: Optional[str] = None
    due_date: str
    due_time: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Simulated Calling ---
class CallSimulateRequest(BaseModel):
    lead_id: int
    outcome: str = Field(..., max_length=64)
    duration_seconds: int = Field(default=95, ge=0, le=7200)
    notes: Optional[str] = None
    next_follow_up_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    script_topic: Optional[str] = None


class CallSimulateResponse(BaseModel):
    interaction: InteractionOut
    lead: LeadOut
    demo_notice: str
    suggested_next_action: str


# --- Sales Targets & Reports ---
class SalesTargetUpdate(BaseModel):
    period_type: str = Field(..., pattern=r"^(Monthly|Quarterly)$")
    period_label: Optional[str] = None
    sales_target_count: int = Field(..., ge=1)
    revenue_target: int = Field(..., ge=0)
    site_visit_target: int = Field(..., ge=1)
    conversion_target_pct: float = Field(..., ge=0.0, le=100.0)


class SalesTargetOut(BaseModel):
    id: int
    period_type: str
    period_label: str
    sales_target_count: int
    revenue_target: int
    site_visit_target: int
    conversion_target_pct: float

    model_config = {"from_attributes": True}


# --- Notifications ---
class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Academy ---
class LearningModuleOut(BaseModel):
    id: int
    slug: str
    title: str
    category: str
    summary: str
    content_markdown: str
    practical_example: str
    conversation_script: str
    quiz_question: str
    quiz_options: List[str]
    quiz_correct_index: int
    quiz_explanation: str
    disclaimer: str
    sort_order: int
    completed: bool = False
    quiz_score: Optional[int] = None


class LearningProgressSubmit(BaseModel):
    module_id: int
    selected_option_index: Optional[int] = None
    mark_completed: bool = True


# --- Assistant ---
class AssistantMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1200)
    language: str = Field(default="hi-IN")
    session_id: str = Field(default="default-session", max_length=64)


class AssistantConfirmRequest(BaseModel):
    confirmation_token: str = Field(..., min_length=6, max_length=64)
    approved: bool = True
    selected_slot: Optional[str] = None
    override_entities: Optional[Dict[str, Any]] = None


class AssistantResponse(BaseModel):
    status: str  # completed | awaiting_confirmation | clarification_needed | cancelled | failed
    intent: str
    recognized_language: str
    reply: str
    spoken_reply: str
    requires_confirmation: bool = False
    confirmation_token: Optional[str] = None
    extracted_entities: Dict[str, Any] = Field(default_factory=dict)
    missing_fields: List[str] = Field(default_factory=list)
    data: Dict[str, Any] = Field(default_factory=dict)
    suggested_actions: List[Dict[str, Any]] = Field(default_factory=list)


# --- Data Management & Provenance ---
class ImportRowError(BaseModel):
    row_number: int
    identifier: str
    error: str


class ImportPreviewRow(BaseModel):
    row_number: int
    status: str  # valid | duplicate | invalid
    reason: Optional[str] = None
    data: Dict[str, Any]


class ImportPreviewResponse(BaseModel):
    entity_type: str
    filename: str
    total_rows: int
    valid_count: int
    duplicate_count: int
    error_count: int
    preview_rows: List[ImportPreviewRow]
    errors: List[ImportRowError]


class ImportCommitResponse(BaseModel):
    entity_type: str
    imported_count: int
    skipped_duplicates: int
    error_count: int
    errors: List[ImportRowError]
    created_codes: List[str]


class ProvenanceUpdateRequest(BaseModel):
    data_source: str = Field(..., max_length=64)
    verification_status: str = Field(..., max_length=32)
    source_name: Optional[str] = Field(default=None, max_length=160)
    source_date: Optional[str] = Field(default=None, max_length=20)
    verification_date: Optional[str] = Field(default=None, max_length=20)
