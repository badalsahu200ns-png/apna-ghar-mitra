from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database.session import Base

IST = ZoneInfo("Asia/Kolkata")

VALID_DATA_SOURCES = (
    "Synthetic Demo Data",
    "Broker Supplied",
    "Builder Supplied",
    "Publicly Sourced — Pending Verification",
    "Verified by Authorized Source",
)

VALID_VERIFICATION_STATUSES = (
    "Synthetic Demo",
    "Pending Verification",
    "Verified",
    "Rejected",
)


def now_ist() -> datetime:
    return datetime.now(IST).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(80), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    business_name = Column(String(160), nullable=False, default="Odisha Homes & Associates (Demo)")
    phone = Column(String(24), nullable=True)
    email = Column(String(160), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="consultant")
    preferred_language = Column(String(32), nullable=False, default="hi-IN")
    preferred_en_voice = Column(String(32), nullable=False, default="af_heart")
    preferred_hi_voice = Column(String(32), nullable=False, default="hf_alpha")
    speech_speed = Column(Float, nullable=False, default=1.0)
    theme_preference = Column(String(24), nullable=False, default="light")
    notification_preferences = Column(
        JSON,
        nullable=False,
        default=lambda: {"in_app_reminders": True, "appointment_alerts": True, "voice_feedback": True},
    )
    is_demo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    learning_progress = relationship("LearningProgress", back_populates="user", cascade="all, delete-orphan")


class Consultant(Base):
    __tablename__ = "consultants"

    id = Column(Integer, primary_key=True, index=True)
    consultant_code = Column(String(24), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False, unique=True, index=True)
    role = Column(String(80), nullable=False, default="Property Consultant")
    specialization_localities = Column(JSON, nullable=False, default=list)
    phone_demo = Column(String(32), nullable=True)
    email_demo = Column(String(160), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    data_source = Column(String(64), nullable=False, default="Synthetic Demo Data")
    verification_status = Column(String(32), nullable=False, default="Synthetic Demo")
    source_name = Column(String(160), nullable=True)
    source_date = Column(String(20), nullable=True)
    verification_date = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    leads = relationship("Lead", back_populates="consultant")
    conversions = relationship("Conversion", back_populates="consultant")


class BuilderProject(Base):
    __tablename__ = "builder_projects"

    id = Column(Integer, primary_key=True, index=True)
    project_code = Column(String(24), unique=True, nullable=False, index=True)
    project_name = Column(String(180), nullable=False, index=True)
    builder_name = Column(String(160), nullable=False)
    locality = Column(String(120), nullable=False, index=True)
    rera_status_note = Column(String(160), nullable=False, default="Synthetic Demo Project — Verify on State RERA Portal")
    unit_configurations = Column(JSON, nullable=False, default=list)
    starting_price = Column(Integer, nullable=True)
    completion_stage = Column(String(64), nullable=False, default="Ready to Move")
    total_demo_units = Column(Integer, nullable=False, default=10)
    data_source = Column(String(64), nullable=False, default="Synthetic Demo Data")
    verification_status = Column(String(32), nullable=False, default="Synthetic Demo")
    source_name = Column(String(160), nullable=True)
    source_date = Column(String(20), nullable=True)
    verification_date = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    properties = relationship("Property", back_populates="project")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    lead_code = Column(String(24), unique=True, nullable=False, index=True)
    customer_name = Column(String(120), nullable=False, index=True)
    phone = Column(String(32), nullable=True)
    email = Column(String(160), nullable=True)
    preferred_language = Column(String(32), nullable=False, default="Hinglish")
    preferred_locality = Column(String(120), nullable=True, index=True)
    property_type = Column(String(64), nullable=False, default="Apartment")
    configuration = Column(String(32), nullable=True, index=True)
    min_budget = Column(Integer, nullable=True)
    max_budget = Column(Integer, nullable=True, index=True)
    transaction_type = Column(String(16), nullable=False, default="Buy")
    purpose = Column(String(64), nullable=False, default="Self-Use")
    scenario = Column(String(80), nullable=True, default="First-time homebuyer")
    buying_timeline = Column(String(64), nullable=True, default="3-6 months")
    lead_source = Column(String(64), nullable=False, default="Voice Assistant")
    status = Column(String(40), nullable=False, default="New", index=True)
    priority = Column(String(16), nullable=False, default="Medium", index=True)
    assigned_agent = Column(String(120), nullable=False, default="Aarav Mohanty", index=True)
    consultant_id = Column(Integer, ForeignKey("consultants.id", ondelete="SET NULL"), nullable=True, index=True)
    consent_status = Column(String(48), nullable=False, default="Opted In (Demo)")
    last_interaction_at = Column(DateTime, nullable=True)
    next_follow_up_date = Column(String(20), nullable=True)
    deal_value = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    # Data Provenance
    data_source = Column(String(64), nullable=False, default="Broker Supplied", index=True)
    verification_status = Column(String(32), nullable=False, default="Pending Verification", index=True)
    source_name = Column(String(160), nullable=True)
    source_date = Column(String(20), nullable=True)
    verification_date = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    consultant = relationship("Consultant", back_populates="leads")
    appointments = relationship("Appointment", back_populates="lead", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="lead", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="lead", cascade="all, delete-orphan", order_by="desc(Interaction.created_at)")
    conversion = relationship("Conversion", back_populates="lead", uselist=False, cascade="all, delete-orphan")


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    property_code = Column(String(24), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("builder_projects.id", ondelete="SET NULL"), nullable=True, index=True)
    project_name = Column(String(180), nullable=True)
    property_type = Column(String(64), nullable=False, index=True)
    transaction_type = Column(String(16), nullable=False, default="Buy", index=True)
    configuration = Column(String(32), nullable=False, index=True)
    location = Column(String(120), nullable=False, index=True)
    full_address = Column(String(300), nullable=False)
    price = Column(Integer, nullable=False, index=True)
    price_note = Column(String(80), nullable=False, default="Illustrative Demo Price")
    area_sqft = Column(Integer, nullable=False)
    carpet_area_sqft = Column(Integer, nullable=True)
    built_up_area_sqft = Column(Integer, nullable=True)
    bedrooms = Column(Integer, nullable=False, default=2)
    bathrooms = Column(Integer, nullable=False, default=2)
    furnishing = Column(String(32), nullable=False, default="Semi-Furnished")
    facing = Column(String(24), nullable=False, default="East")
    parking = Column(String(64), nullable=False, default="1 Covered Car Parking")
    amenities = Column(JSON, nullable=False, default=list)
    description = Column(Text, nullable=False)
    builder_or_owner = Column(String(160), nullable=False)
    contact_details = Column(String(160), nullable=False)
    availability_status = Column(String(32), nullable=False, default="Available", index=True)
    listing_date = Column(String(20), nullable=False)
    images = Column(JSON, nullable=False, default=list)
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, nullable=False, default=True)
    # Data Provenance
    data_source = Column(String(64), nullable=False, default="Broker Supplied", index=True)
    verification_status = Column(String(32), nullable=False, default="Pending Verification", index=True)
    source_name = Column(String(160), nullable=True)
    source_date = Column(String(20), nullable=True)
    verification_date = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    project = relationship("BuilderProject", back_populates="properties")
    appointments = relationship("Appointment", back_populates="property")


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    appointment_code = Column(String(24), unique=True, nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_name = Column(String(120), nullable=False)
    property_title = Column(String(200), nullable=True)
    appointment_date = Column(String(20), nullable=False, index=True)
    start_time = Column(String(10), nullable=False)
    end_time = Column(String(10), nullable=False)
    meeting_location = Column(String(240), nullable=False)
    appointment_type = Column(String(64), nullable=False, default="Property Site Visit")
    assigned_agent = Column(String(120), nullable=False, default="Aarav Mohanty", index=True)
    status = Column(String(32), nullable=False, default="Scheduled", index=True)
    notes = Column(Text, nullable=True)
    data_source = Column(String(64), nullable=False, default="Broker Supplied")
    verification_status = Column(String(32), nullable=False, default="Pending Verification")
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    lead = relationship("Lead", back_populates="appointments")
    property = relationship("Property", back_populates="appointments")

    __table_args__ = (
        Index("ix_appointment_slot_lookup", "assigned_agent", "appointment_date", "start_time", "status"),
    )


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    reminder_code = Column(String(24), unique=True, nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, index=True)
    customer_name = Column(String(120), nullable=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(String(20), nullable=False, index=True)
    due_time = Column(String(10), nullable=False, default="10:30")
    priority = Column(String(16), nullable=False, default="Medium", index=True)
    status = Column(String(24), nullable=False, default="Pending", index=True)
    data_source = Column(String(64), nullable=False, default="Broker Supplied")
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    lead = relationship("Lead", back_populates="reminders")


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type = Column(String(48), nullable=False, index=True)
    direction = Column(String(24), nullable=False, default="Outbound")
    summary = Column(String(280), nullable=False)
    outcome = Column(String(64), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=now_ist, index=True)

    lead = relationship("Lead", back_populates="interactions")


class Conversion(Base):
    __tablename__ = "conversions"

    id = Column(Integer, primary_key=True, index=True)
    conversion_code = Column(String(24), unique=True, nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="SET NULL"), nullable=True, index=True)
    consultant_id = Column(Integer, ForeignKey("consultants.id", ondelete="SET NULL"), nullable=True, index=True)
    deal_value = Column(Integer, nullable=False)
    booking_date = Column(String(20), nullable=False)
    agreement_stage = Column(String(64), nullable=False, default="Booking Token (Demo)")
    notes = Column(Text, nullable=True)
    data_source = Column(String(64), nullable=False, default="Synthetic Demo Data")
    verification_status = Column(String(32), nullable=False, default="Synthetic Demo")
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    lead = relationship("Lead", back_populates="conversion")
    consultant = relationship("Consultant", back_populates="conversions")


class SalesTarget(Base):
    __tablename__ = "sales_targets"

    id = Column(Integer, primary_key=True, index=True)
    period_type = Column(String(24), nullable=False, index=True)
    period_label = Column(String(24), nullable=False, unique=True)
    sales_target_count = Column(Integer, nullable=False, default=5)
    revenue_target = Column(Integer, nullable=False, default=30000000)
    site_visit_target = Column(Integer, nullable=False, default=18)
    conversion_target_pct = Column(Float, nullable=False, default=20.0)
    created_at = Column(DateTime, nullable=False, default=now_ist)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(32), nullable=False, default="Reminder")
    is_read = Column(Boolean, nullable=False, default=False, index=True)
    related_entity_type = Column(String(32), nullable=True)
    related_entity_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist, index=True)


class LearningModule(Base):
    __tablename__ = "learning_modules"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    content_markdown = Column(Text, nullable=False)
    practical_example = Column(Text, nullable=False)
    conversation_script = Column(Text, nullable=False)
    quiz_question = Column(Text, nullable=False)
    quiz_options = Column(JSON, nullable=False, default=list)
    quiz_correct_index = Column(Integer, nullable=False, default=0)
    quiz_explanation = Column(Text, nullable=False)
    disclaimer = Column(
        String(300),
        nullable=False,
        default="Educational reference only. Consult a qualified legal or RERA advisor before executing property transactions.",
    )
    sort_order = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=now_ist)

    progress_records = relationship("LearningProgress", back_populates="module", cascade="all, delete-orphan")


class LearningProgress(Base):
    __tablename__ = "learning_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    completed = Column(Boolean, nullable=False, default=False)
    quiz_score = Column(Integer, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    user = relationship("User", back_populates="learning_progress")
    module = relationship("LearningModule", back_populates="progress_records")

    __table_args__ = (UniqueConstraint("user_id", "module_id", name="uq_user_module_progress"),)


class AssistantLog(Base):
    __tablename__ = "assistant_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), nullable=False, index=True)
    user_message = Column(Text, nullable=False)
    recognized_language = Column(String(32), nullable=False, default="hi-IN")
    intent = Column(String(64), nullable=False)
    entities_json = Column(JSON, nullable=False, default=dict)
    status = Column(String(32), nullable=False, default="completed")
    confirmation_token = Column(String(64), nullable=True, unique=True, index=True)
    assistant_reply = Column(Text, nullable=False)
    action_summary = Column(String(240), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist, index=True)


class PortalIntegration(Base):
    __tablename__ = "portal_integrations"

    id = Column(Integer, primary_key=True, index=True)
    portal_key = Column(String(40), unique=True, nullable=False, index=True)  # housing, 99acres, magicbricks
    portal_name = Column(String(80), nullable=False)
    brand_color = Column(String(20), nullable=False, default="#13856A")
    status = Column(String(50), nullable=False, default="Manual Import Available")
    connection_method = Column(String(80), nullable=False, default="Manual CSV/Excel Import & Authorized Feed")
    api_key_masked = Column(String(80), nullable=True)
    api_endpoint = Column(String(255), nullable=True)
    webhook_url = Column(String(255), nullable=True)
    feed_format = Column(String(40), nullable=False, default="JSON / XML Feed")
    auto_sync = Column(Boolean, nullable=False, default=False)
    sync_interval_hours = Column(Integer, nullable=False, default=12)
    last_sync_at = Column(DateTime, nullable=True)
    total_leads_imported = Column(Integer, nullable=False, default=0)
    total_properties_imported = Column(Integer, nullable=False, default=0)
    capabilities = Column(JSON, nullable=False, default=list)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=now_ist, onupdate=now_ist)
    created_at = Column(DateTime, nullable=False, default=now_ist)

    sync_logs = relationship("PortalSyncLog", back_populates="portal", cascade="all, delete-orphan", order_by="desc(PortalSyncLog.id)")


class PortalSyncLog(Base):
    __tablename__ = "portal_sync_logs"

    id = Column(Integer, primary_key=True, index=True)
    portal_id = Column(Integer, ForeignKey("portal_integrations.id", ondelete="CASCADE"), nullable=False, index=True)
    operation = Column(String(40), nullable=False)
    status = Column(String(20), nullable=False)
    records_processed = Column(Integer, nullable=False, default=0)
    leads_added = Column(Integer, nullable=False, default=0)
    properties_added = Column(Integer, nullable=False, default=0)
    duplicates_skipped = Column(Integer, nullable=False, default=0)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_ist, index=True)

    portal = relationship("PortalIntegration", back_populates="sync_logs")

