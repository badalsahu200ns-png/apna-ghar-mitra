import type {
  Appointment,
  AssistantResponse,
  AvailableSlotsResponse,
  BuilderProject,
  Consultant,
  DashboardSummary,
  DataOverview,
  ImportCommitResponse,
  ImportPreviewResponse,
  Lead,
  LearningModule,
  NotificationItem,
  Property,
  PropertyMatchResponse,
  PortalImportResult,
  PortalIntegration,
  PortalSyncLog,
  Reminder,
  TargetProgress,
  UserProfile,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

let authTokenGetter: () => string | null = () => null;
let unauthorizedHandler: () => void = () => {};

export function setApiAuthHandlers(getToken: () => string | null, onUnauthorized: () => void): void {
  authTokenGetter = getToken;
  unauthorizedHandler = onUnauthorized;
}

function authHeaders(extra?: HeadersInit): Record<string, string> {
  const headers: Record<string, string> = {};
  const token = authTokenGetter();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (extra && typeof extra === "object" && !Array.isArray(extra)) {
    Object.assign(headers, extra as Record<string, string>);
  }
  return headers;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(options?.headers),
    },
  });

  if (res.status === 401 && !path.startsWith("/auth/login") && !path.startsWith("/auth/register")) {
    unauthorizedHandler();
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        message = errBody.detail.map((e: { msg?: string }) => e.msg || "Validation error").join(", ");
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export interface AuthConfig {
  auth_required: boolean;
  demo_mode: boolean;
  app_env: string;
  allow_registration: boolean;
  has_admin?: boolean;
  needs_setup?: boolean;
}

export interface AuthLoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  username: string;
  full_name: string;
  role: string;
  is_demo: boolean;
}

export const api = {
  health: () => request<{ status: string; timezone: string; database_connected: boolean }>("/health"),

  // Auth
  getAuthConfig: () => request<AuthConfig>("/auth/config"),
  login: (body: { username: string; password: string }) =>
    request<AuthLoginResponse>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  register: (body: {
    username: string;
    password: string;
    full_name: string;
    email?: string;
    business_name?: string;
    role?: string;
  }) => request<AuthLoginResponse>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  setupAdmin: (body: {
    username: string;
    password: string;
    full_name: string;
    email?: string;
    business_name?: string;
  }) => request<AuthLoginResponse>("/auth/setup-admin", { method: "POST", body: JSON.stringify(body) }),
  startDemoSession: () => request<AuthLoginResponse>("/auth/demo-session", { method: "POST" }),
  getCurrentUser: () => request<UserProfile>("/auth/me"),

  // Dashboard & Reports
  getDashboardSummary: (params?: {
    start_date?: string;
    end_date?: string;
    consultant?: string;
    locality?: string;
    stage?: string;
  }) => {
    const q = new URLSearchParams();
    if (params?.start_date) q.set("start_date", params.start_date);
    if (params?.end_date) q.set("end_date", params.end_date);
    if (params?.consultant && params.consultant !== "All") q.set("consultant", params.consultant);
    if (params?.locality && params.locality !== "All") q.set("locality", params.locality);
    if (params?.stage && params.stage !== "All") q.set("stage", params.stage);
    const qs = q.toString();
    return request<DashboardSummary>(qs ? `/dashboard/summary?${qs}` : "/dashboard/summary");
  },
  getAnalytics: (params?: { period?: string; start_date?: string; end_date?: string }) => {
    const q = new URLSearchParams();
    if (params?.period) q.set("period", params.period);
    if (params?.start_date) q.set("start_date", params.start_date);
    if (params?.end_date) q.set("end_date", params.end_date);
    return request<any>(`/reports/sales?${q.toString()}`);
  },
  getTargets: () => request<{ targets: TargetProgress[] }>("/reports/targets"),
  updateTarget: (body: {
    period_type: "Monthly" | "Quarterly";
    sales_target_count: number;
    revenue_target: number;
    site_visit_target: number;
    conversion_target_pct: number;
  }) => request("/reports/targets", { method: "PUT", body: JSON.stringify(body) }),

  // Leads
  listLeads: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params || {});
    return request<Lead[]>(`/leads?${q.toString()}`);
  },
  getLead: (id: number) => request<Lead>(`/leads/${id}`),
  createLead: (body: Partial<Lead> & { allow_duplicate?: boolean }) =>
    request<Lead>("/leads", { method: "POST", body: JSON.stringify(body) }),
  updateLead: (id: number, body: Partial<Lead>) =>
    request<Lead>(`/leads/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteLead: (id: number) => request<void>(`/leads/${id}`, { method: "DELETE" }),
  addLeadInteraction: (id: number, body: { interaction_type: string; summary: string; outcome?: string; notes?: string }) =>
    request(`/leads/${id}/interactions`, { method: "POST", body: JSON.stringify(body) }),

  // Properties
  listProperties: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params || {});
    return request<Property[]>(`/properties?${q.toString()}`);
  },
  createProperty: (body: Partial<Property>) =>
    request<Property>("/properties", { method: "POST", body: JSON.stringify(body) }),
  updateProperty: (id: number, body: Partial<Property>) =>
    request<Property>(`/properties/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteProperty: (id: number) => request<void>(`/properties/${id}`, { method: "DELETE" }),
  uploadPropertyImage: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const headers: Record<string, string> = {};
    const token = authTokenGetter();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    const res = await fetch(`${API_BASE}/properties/upload-image`, {
      method: "POST",
      headers,
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(err.detail || "Image upload failed");
    }
    return res.json() as Promise<{ filename: string; url: string; size_bytes: number }>;
  },
  matchProperties: (body: {
    lead_id?: number;
    preferred_locality?: string;
    configuration?: string;
    property_type?: string;
    min_budget?: number;
    max_budget?: number;
    transaction_type?: string;
  }) => request<PropertyMatchResponse>("/properties/match", { method: "POST", body: JSON.stringify(body) }),
  compareProperties: (body: {
    property_ids?: number[];
    preferred_locality?: string;
    configuration?: string;
    max_budget?: number;
  }) => request<any>("/properties/compare", { method: "POST", body: JSON.stringify(body) }),

  // Calling Simulator
  simulateCall: (body: {
    lead_id: number;
    outcome: string;
    duration_seconds: number;
    notes?: string;
    next_follow_up_date?: string;
    script_topic?: string;
  }) => request<any>("/calls/simulate", { method: "POST", body: JSON.stringify(body) }),

  // Appointments
  listAppointments: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params || {});
    return request<Appointment[]>(`/appointments?${q.toString()}`);
  },
  getAvailableSlots: (date: string) => request<AvailableSlotsResponse>(`/appointments/available-slots?date=${date}`),
  createAppointment: (body: Partial<Appointment>) =>
    request<Appointment>("/appointments", { method: "POST", body: JSON.stringify(body) }),
  updateAppointment: (id: number, body: Partial<Appointment>) =>
    request<Appointment>(`/appointments/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteAppointment: (id: number) => request<void>(`/appointments/${id}`, { method: "DELETE" }),

  // Reminders
  listReminders: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params || {});
    return request<Reminder[]>(`/reminders?${q.toString()}`);
  },
  createReminder: (body: Partial<Reminder>) =>
    request<Reminder>("/reminders", { method: "POST", body: JSON.stringify(body) }),
  updateReminder: (id: number, body: Partial<Reminder>) =>
    request<Reminder>(`/reminders/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  deleteReminder: (id: number) => request<void>(`/reminders/${id}`, { method: "DELETE" }),

  // Notifications
  listNotifications: () => request<NotificationItem[]>("/notifications"),
  markNotificationRead: (id: number) => request<NotificationItem>(`/notifications/${id}/read`, { method: "PUT" }),
  markAllNotificationsRead: () => request("/notifications/read-all", { method: "PUT" }),

  // Academy
  listAcademyModules: (params?: Record<string, string>) => {
    const q = new URLSearchParams(params || {});
    return request<LearningModule[]>(`/academy/modules?${q.toString()}`);
  },
  submitAcademyProgress: (body: { module_id: number; selected_option_index?: number; mark_completed?: boolean }) =>
    request<any>("/academy/progress", { method: "POST", body: JSON.stringify(body) }),

  // Settings
  getProfile: () => request<UserProfile>("/settings/profile"),
  updateProfile: (body: Partial<UserProfile>) =>
    request<UserProfile>("/settings/profile", { method: "PUT", body: JSON.stringify(body) }),
  resetDemoData: () => request<any>("/settings/reset-demo", { method: "POST" }),

  // Assistant & Neural TTS
  sendAssistantMessage: (body: { message: string; language: string; session_id: string }) =>
    request<AssistantResponse>("/assistant/message", { method: "POST", body: JSON.stringify(body) }),
  confirmAssistantAction: (body: {
    confirmation_token: string;
    approved: boolean;
    selected_slot?: string;
    override_entities?: Record<string, unknown>;
  }) => request<AssistantResponse>("/assistant/confirm", { method: "POST", body: JSON.stringify(body) }),
  getVoiceStatus: () =>
    request<{
      enabled: boolean;
      available: boolean;
      model_loaded: boolean;
      model_id: string;
      license: string;
      device: string;
      ram_rss_mb?: number | null;
      last_generation_ms?: number | null;
      last_error?: string | null;
      voices: Array<{ id: string; label: string; language: string; accent_note: string; gender: string }>;
    }>("/voice/status"),
  synthesizeSpeech: async (
    body: { text: string; language?: string; voice?: string; speed?: number },
    signal?: AbortSignal
  ): Promise<{ blob: Blob; voiceUsed: string | null; detectedLang: string | null }> => {
    const res = await fetch(`${API_BASE}/voice/speak`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...authHeaders(),
      },
      body: JSON.stringify(body),
      signal,
    });
    if (res.status === 401) {
      unauthorizedHandler();
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.detail || `Neural TTS unavailable (${res.status})`);
    }
    return {
      blob: await res.blob(),
      voiceUsed: res.headers.get("X-Voice-Used"),
      detectedLang: res.headers.get("X-Voice-Language"),
    };
  },

  // Data Management & Provenance
  getDataOverview: () => request<DataOverview>("/data/overview"),
  listConsultants: () => request<Consultant[]>("/data/consultants"),
  listBuilderProjects: () => request<BuilderProject[]>("/data/projects"),
  previewImport: async (entityType: "leads" | "properties", file: File): Promise<ImportPreviewResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API_BASE}/data/${entityType}/preview`, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    if (res.status === 401) unauthorizedHandler();
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.detail || `Preview failed (${res.status})`);
    }
    return res.json();
  },
  commitImport: async (entityType: "leads" | "properties", file: File): Promise<ImportCommitResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API_BASE}/data/${entityType}/import`, {
      method: "POST",
      headers: authHeaders(),
      body: formData,
    });
    if (res.status === 401) unauthorizedHandler();
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.detail || `Import failed (${res.status})`);
    }
    return res.json();
  },
  getExportCsvUrl: (entityType: "leads" | "properties") => `${API_BASE}/data/${entityType}/export`,
  downloadExportCsv: async (entityType: "leads" | "properties"): Promise<void> => {
    const res = await fetch(`${API_BASE}/data/${entityType}/export`, {
      headers: authHeaders(),
    });
    if (res.status === 401) unauthorizedHandler();
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.detail || `Export failed (${res.status})`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `apna_ghar_mitra_${entityType}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  },
  updateProvenance: (
    entityType: "lead" | "property" | "project",
    entityId: number,
    body: {
      data_source: string;
      verification_status: string;
      source_name?: string;
      source_date?: string;
      verification_date?: string;
    }
  ) => request(`/data/provenance/${entityType}/${entityId}`, { method: "PUT", body: JSON.stringify(body) }),

  // Portal Integrations
  listIntegrations: () => request<PortalIntegration[]>("/integrations"),
  configureIntegration: (
    portalKey: string,
    body: {
      api_endpoint?: string;
      api_key?: string;
      webhook_url?: string;
      feed_format?: string;
      auto_sync?: boolean;
      sync_interval_hours?: number;
    }
  ) => request<{ portal_key: string; status: string; message: string }>(`/integrations/${portalKey}/configure`, {
    method: "POST",
    body: JSON.stringify(body),
  }),
  syncIntegration: (portalKey: string) =>
    request<{ portal_key: string; last_sync_at: string; status: string; details: string }>(`/integrations/${portalKey}/sync`, {
      method: "POST",
    }),
  disconnectIntegration: (portalKey: string) =>
    request<{ portal_key: string; status: string; message: string }>(`/integrations/${portalKey}/disconnect`, {
      method: "POST",
    }),
  getPortalLogs: (portalKey: string) => request<PortalSyncLog[]>(`/integrations/${portalKey}/logs`),
  importPortalFile: async (portalKey: string, file: File, importType: "leads" | "properties" = "leads") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("import_type", importType);
    const headers: Record<string, string> = {};
    const token = authTokenGetter();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    const res = await fetch(`${API_BASE}/integrations/${portalKey}/import`, {
      method: "POST",
      headers,
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Import failed" }));
      throw new Error(err.detail || "Portal file import failed");
    }
    return res.json() as Promise<PortalImportResult>;
  },
};
