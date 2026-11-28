export type VoiceState =
  | "Idle"
  | "Microphone permission required"
  | "Listening"
  | "Transcribing"
  | "Processing"
  | "Awaiting confirmation"
  | "Executing"
  | "Completed"
  | "Failed";

export interface UserProfile {
  id: number;
  username: string;
  full_name: string;
  business_name: string;
  role?: string;
  phone?: string | null;
  email?: string | null;
  preferred_language: string;
  preferred_en_voice?: string;
  preferred_hi_voice?: string;
  speech_speed: number;
  theme_preference: string;
  notification_preferences: {
    in_app_reminders?: boolean;
    appointment_alerts?: boolean;
    voice_feedback?: boolean;
  };
  is_demo: boolean;
}

export interface Interaction {
  id: number;
  lead_id: number;
  interaction_type: string;
  direction: string;
  summary: string;
  outcome?: string | null;
  duration_seconds?: number | null;
  notes?: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface Lead {
  id: number;
  lead_code: string;
  customer_name: string;
  phone?: string | null;
  email?: string | null;
  preferred_language: string;
  preferred_locality?: string | null;
  property_type: string;
  configuration?: string | null;
  min_budget?: number | null;
  max_budget?: number | null;
  transaction_type: string;
  purpose: string;
  scenario?: string | null;
  buying_timeline?: string | null;
  lead_source: string;
  status: string;
  priority: string;
  assigned_agent: string;
  consultant_id?: number | null;
  consent_status?: string;
  last_interaction_at?: string | null;
  next_follow_up_date?: string | null;
  deal_value?: number | null;
  notes?: string | null;
  data_source?: string;
  verification_status?: string;
  source_name?: string | null;
  source_date?: string | null;
  verification_date?: string | null;
  created_at: string;
  updated_at: string;
  interactions?: Interaction[];
}

export interface Property {
  id: number;
  property_code: string;
  title: string;
  project_id?: number | null;
  project_name?: string | null;
  property_type: string;
  transaction_type: string;
  configuration: string;
  location: string;
  full_address: string;
  price: number;
  price_note?: string;
  area_sqft: number;
  carpet_area_sqft?: number | null;
  built_up_area_sqft?: number | null;
  bedrooms: number;
  bathrooms: number;
  furnishing: string;
  facing?: string;
  parking: string;
  amenities: string[];
  description: string;
  builder_or_owner: string;
  contact_details: string;
  availability_status: string;
  listing_date: string;
  images: string[];
  notes?: string | null;
  is_demo: boolean;
  data_source?: string;
  verification_status?: string;
  source_name?: string | null;
  source_date?: string | null;
  verification_date?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Consultant {
  id: number;
  consultant_code: string;
  full_name: string;
  role: string;
  specialization_localities: string[];
  phone_demo?: string | null;
  email_demo?: string | null;
  active: boolean;
  data_source: string;
  verification_status: string;
}

export interface BuilderProject {
  id: number;
  project_code: string;
  project_name: string;
  builder_name: string;
  locality: string;
  rera_status_note: string;
  unit_configurations: string[];
  starting_price?: number | null;
  completion_stage: string;
  total_demo_units: number;
  data_source: string;
  verification_status: string;
  source_name?: string | null;
  source_date?: string | null;
  verification_date?: string | null;
  updated_at: string;
}

export interface ImportPreviewResponse {
  entity_type: string;
  filename: string;
  total_rows: number;
  valid_count: number;
  duplicate_count: number;
  error_count: number;
  preview_rows: Array<{
    row_number: number;
    status: "valid" | "duplicate" | "invalid";
    reason?: string | null;
    data: Record<string, any>;
  }>;
  errors: Array<{ row_number: number; identifier: string; error: string }>;
}

export interface ImportCommitResponse {
  entity_type: string;
  imported_count: number;
  skipped_duplicates: number;
  error_count: number;
  errors: Array<{ row_number: number; identifier: string; error: string }>;
  created_codes: string[];
}

export interface DataOverview {
  counts: Record<string, number>;
  lead_provenance: Record<string, number>;
  lead_verification: Record<string, number>;
  property_provenance: Record<string, number>;
  property_verification: Record<string, number>;
}

export interface MatchedPropertyItem {
  property: Property;
  match_score: number;
  is_exact_match: boolean;
  match_reasons: string[];
  mismatch_notes: string[];
}

export interface PropertyMatchResponse {
  lead_id?: number | null;
  customer_name?: string | null;
  criteria_summary: string;
  exact_matches: MatchedPropertyItem[];
  nearby_alternatives: MatchedPropertyItem[];
  explanation: string;
}

export interface Appointment {
  id: number;
  appointment_code: string;
  lead_id: number;
  property_id?: number | null;
  customer_name: string;
  property_title?: string | null;
  appointment_date: string;
  start_time: string;
  end_time: string;
  meeting_location: string;
  appointment_type: string;
  assigned_agent: string;
  status: string;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface SlotOption {
  start_time: string;
  end_time: string;
  label: string;
  is_available: boolean;
  conflict_reason?: string | null;
}

export interface AvailableSlotsResponse {
  date: string;
  timezone: string;
  assigned_agent: string;
  slots: SlotOption[];
}

export interface Reminder {
  id: number;
  reminder_code: string;
  lead_id?: number | null;
  customer_name?: string | null;
  title: string;
  description?: string | null;
  due_date: string;
  due_time: string;
  priority: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
  related_entity_type?: string | null;
  related_entity_id?: number | null;
  created_at: string;
}

export interface LearningModule {
  id: number;
  slug: string;
  title: string;
  category: string;
  summary: string;
  content_markdown: string;
  practical_example: string;
  conversation_script: string;
  quiz_question: string;
  quiz_options: string[];
  quiz_correct_index: number;
  quiz_explanation: string;
  disclaimer: string;
  sort_order: number;
  completed: boolean;
  quiz_score?: number | null;
}

export interface AssistantResponse {
  status: "completed" | "awaiting_confirmation" | "clarification_needed" | "cancelled" | "failed";
  intent: string;
  recognized_language: string;
  reply: string;
  spoken_reply: string;
  requires_confirmation: boolean;
  confirmation_token?: string | null;
  extracted_entities: Record<string, any>;
  missing_fields: string[];
  data: Record<string, any>;
  suggested_actions: Array<{ label: string; action: string; path?: string }>;
}

export interface TargetProgress {
  id: number;
  period_type: "Monthly" | "Quarterly";
  period_label: string;
  sales: { target: number; achieved: number; remaining: number; completion_pct: number };
  revenue: { target: number; achieved: number; remaining: number; completion_pct: number };
  site_visits: { target: number; achieved: number; remaining: number; completion_pct: number };
  conversion_rate: { target_pct: number; achieved_pct: number };
}

export interface DashboardSummary {
  kpis: {
    total_leads: number;
    new_leads: number;
    qualified_leads: number;
    active_properties: number;
    total_properties: number;
    property_matches: number;
    site_visits: number;
    completed_appointments: number;
    conversions: number;
    closed_deals: number;
    conversion_rate_pct?: number;
    revenue: number;
    pending_followups: number;
    overdue_followups: number;
    today_followups: number;
  };
  target_summary: TargetProgress | null;
  filter_options?: {
    consultants: string[];
    localities: string[];
    stages: string[];
  };
  upcoming_appointments: Array<{
    id: number;
    appointment_code: string;
    customer_name: string;
    property_title?: string | null;
    appointment_date: string;
    start_time: string;
    appointment_type: string;
    meeting_location: string;
  }>;
  priority_reminders: Array<{
    id: number;
    reminder_code: string;
    customer_name?: string | null;
    title: string;
    due_date: string;
    due_time: string;
    priority: string;
    is_overdue: boolean;
  }>;
  recent_leads: Array<{
    id: number;
    lead_code: string;
    customer_name: string;
    preferred_locality?: string | null;
    configuration?: string | null;
    max_budget?: number | null;
    status: string;
    priority: string;
  }>;
  unread_notifications_count: number;
}

export interface PortalIntegration {
  id: number;
  portal_key: string;
  portal_name: string;
  brand_color: string;
  status: "Not Configured" | "Manual Import Available" | "Requires Partner Approval" | "Connected";
  connection_method: string;
  api_endpoint?: string | null;
  api_key_masked?: string | null;
  webhook_url?: string | null;
  feed_format: string;
  auto_sync: boolean;
  sync_interval_hours: number;
  last_sync_at?: string | null;
  total_leads_imported: number;
  total_properties_imported: number;
  capabilities: string[];
  notes?: string | null;
  latest_sync_status?: string | null;
  latest_sync_details?: string | null;
}

export interface PortalSyncLog {
  id: number;
  operation: string;
  status: string;
  records_processed: number;
  leads_added: number;
  properties_added: number;
  duplicates_skipped: number;
  details?: string | null;
  created_at: string;
}

export interface PortalImportResult {
  portal_key: string;
  portal_name: string;
  import_type: string;
  records_processed: number;
  leads_added: number;
  properties_added: number;
  duplicates_skipped: number;
  data_source: string;
  verification_status: string;
  message: string;
}

