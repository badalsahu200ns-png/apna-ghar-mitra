import React from "react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import { VoiceProvider } from "../context/VoiceContext";
import { AppRoutes } from "../App";
import { api } from "../services/api";

vi.mock("../services/api", () => ({
  setApiAuthHandlers: vi.fn(),
  api: {
    getAuthConfig: vi.fn().mockResolvedValue({
      auth_required: true,
      demo_mode: true,
      app_env: "test",
      allow_registration: true,
    }),
    login: vi.fn().mockResolvedValue({
      access_token: "tok_test_123",
      token_type: "bearer",
      expires_in: 28800,
      username: "subham_test",
      full_name: "Subham Consultant",
      role: "consultant",
      is_demo: false,
    }),
    register: vi.fn().mockResolvedValue({
      access_token: "tok_reg_123",
      token_type: "bearer",
      expires_in: 28800,
      username: "new_user",
      full_name: "New Consultant",
      role: "consultant",
      is_demo: false,
    }),
    setupAdmin: vi.fn().mockResolvedValue({
      access_token: "tok_admin_init",
      token_type: "bearer",
      expires_in: 28800,
      username: "root_admin",
      full_name: "Root Administrator",
      role: "admin",
      is_demo: false,
    }),
    startDemoSession: vi.fn().mockResolvedValue({
      access_token: "tok_demo_123",
      token_type: "bearer",
      expires_in: 28800,
      username: "aarav_demo",
      full_name: "Aarav Mohanty",
      role: "admin",
      is_demo: true,
    }),
    getCurrentUser: vi.fn().mockResolvedValue({
      id: 1,
      username: "aarav_demo",
      full_name: "Aarav Mohanty",
      business_name: "Odisha Homes (Demo)",
      role: "admin",
      preferred_language: "hi-IN",
      speech_speed: 1.0,
      preferred_en_voice: "af_heart",
      preferred_hi_voice: "hf_alpha",
      theme_preference: "light",
      notification_preferences: {},
      is_demo: true,
    }),
    getProfile: vi.fn().mockResolvedValue({
      id: 1,
      username: "aarav_demo",
      full_name: "Aarav Mohanty",
      business_name: "Odisha Homes (Demo)",
      phone: "9861000001",
      email: "aarav@apnagharmitra.demo",
      role: "admin",
      preferred_language: "hi-IN",
      speech_speed: 1.0,
      preferred_en_voice: "af_heart",
      preferred_hi_voice: "hf_alpha",
      theme_preference: "light",
      notification_preferences: {
        in_app_reminders: true,
        appointment_alerts: true,
        voice_feedback: true,
      },
      is_demo: true,
    }),
    updateProfile: vi.fn().mockImplementation(async (payload: any) => ({
      id: 1,
      username: "aarav_demo",
      full_name: payload.full_name || "Aarav Mohanty",
      business_name: payload.business_name || "Odisha Homes (Demo)",
      phone: payload.phone || "9861000001",
      email: payload.email || "aarav@apnagharmitra.demo",
      role: "admin",
      preferred_language: payload.preferred_language || "hi-IN",
      speech_speed: payload.speech_speed ?? 1.0,
      preferred_en_voice: payload.preferred_en_voice || "af_heart",
      preferred_hi_voice: payload.preferred_hi_voice || "hf_alpha",
      theme_preference: payload.theme_preference || "light",
      notification_preferences: payload.notification_preferences || {},
      is_demo: true,
    })),
    getVoiceStatus: vi.fn().mockResolvedValue({
      available: true,
      enabled: true,
      mode: "kokoro-82m",
      model_repo: "hexgrad/Kokoro-82M",
      license: "Apache-2.0",
      device: "cpu",
      model_loaded: true,
      cached_voices: ["af_heart"],
      voices: [],
    }),
    synthesizeSpeech: vi.fn().mockResolvedValue({
      blob: new Blob(["RIFFtestWAVE"], { type: "audio/wav" }),
      voiceUsed: "af_heart",
      detectedLang: "hinglish",
    }),
    listNotifications: vi.fn().mockResolvedValue([]),
    markAllNotificationsRead: vi.fn().mockResolvedValue({ status: "ok" }),
    getDashboardSummary: vi.fn().mockResolvedValue({
      kpis: {
        total_leads: 21,
        new_leads: 2,
        qualified_leads: 15,
        active_properties: 20,
        total_properties: 22,
        property_matches: 11,
        site_visits: 6,
        completed_appointments: 4,
        conversions: 4,
        closed_deals: 4,
        revenue: 25300000,
        pending_followups: 10,
        overdue_followups: 1,
        today_followups: 3,
      },
      target_summary: {
        id: 1,
        period_type: "Monthly",
        period_label: "2026-11",
        sales: { target: 6, achieved: 4, remaining: 2, completion_pct: 66.7 },
        revenue: { target: 40000000, achieved: 25300000, remaining: 14700000, completion_pct: 63.3 },
        site_visits: { target: 16, achieved: 6, remaining: 10, completion_pct: 37.5 },
        conversion_rate: { target_pct: 25, achieved_pct: 19 },
      },
      upcoming_appointments: [],
      priority_reminders: [
        {
          id: 1,
          reminder_code: "RM-4001",
          customer_name: "Ananya Das",
          title: "Confirm Ananya Das site visit timing",
          due_date: "2026-11-27",
          due_time: "11:00",
          priority: "High",
          is_overdue: false,
        },
      ],
      recent_leads: [],
      unread_notifications_count: 0,
    }),
    listLeads: vi.fn().mockResolvedValue([
      {
        id: 1,
        lead_code: "LD-1001",
        customer_name: "Subham Patnaik",
        phone: "+91-98611-22001",
        preferred_language: "English",
        preferred_locality: "Patia",
        property_type: "Apartment",
        configuration: "2BHK",
        max_budget: 6500000,
        transaction_type: "Buy",
        purpose: "Self-Use",
        lead_source: "Website",
        status: "Qualified",
        priority: "High",
        assigned_agent: "Aarav Mohanty",
        created_at: "2026-11-20T10:00:00",
        updated_at: "2026-11-20T10:00:00",
      },
    ]),
    createLead: vi.fn().mockResolvedValue({ id: 99, lead_code: "LD-1099", customer_name: "Rahul" }),
    listProperties: vi.fn().mockResolvedValue([
      {
        id: 1,
        property_code: "PR-2001",
        title: "GreenView Residency 2BHK",
        property_type: "Apartment",
        transaction_type: "Buy",
        configuration: "2BHK",
        location: "Patia",
        full_address: "Plot 42, KIIT Road, Patia",
        price: 6200000,
        area_sqft: 1140,
        bedrooms: 2,
        bathrooms: 2,
        furnishing: "Semi-Furnished",
        parking: "1 Covered Car Parking",
        amenities: ["Lift"],
        description: "East facing 2BHK in Patia",
        builder_or_owner: "Kalinga Buildcon",
        contact_details: "Demo",
        availability_status: "Available",
        listing_date: "2026-11-10",
        images: [],
        is_demo: true,
        created_at: "2026-11-10T10:00:00",
        updated_at: "2026-11-10T10:00:00",
      },
    ]),
    matchProperties: vi.fn().mockResolvedValue({
      criteria_summary: "Buy 2BHK in Patia within ₹65 Lakh",
      exact_matches: [
        {
          property: {
            id: 1,
            property_code: "PR-2001",
            title: "GreenView Residency 2BHK",
            location: "Patia",
            configuration: "2BHK",
            price: 6200000,
            area_sqft: 1140,
          },
          match_score: 100,
          is_exact_match: true,
          match_reasons: ["Exact locality match: Patia", "Within budget at ₹62 Lakh"],
          mismatch_notes: [],
        },
      ],
      nearby_alternatives: [],
      explanation: "Found 1 exact available match(es).",
    }),
    listReminders: vi.fn().mockResolvedValue([
      {
        id: 1,
        reminder_code: "RM-4001",
        lead_id: 2,
        customer_name: "Ananya Das",
        title: "Confirm Ananya Das site visit timing",
        due_date: "2026-11-27",
        due_time: "11:00",
        priority: "High",
        status: "Pending",
        created_at: "2026-11-26T10:00:00",
        updated_at: "2026-11-26T10:00:00",
      },
    ]),
    updateReminder: vi.fn().mockResolvedValue({ id: 1, status: "Completed" }),
    sendAssistantMessage: vi.fn().mockResolvedValue({
      status: "awaiting_confirmation",
      intent: "CREATE_LEAD",
      recognized_language: "Hinglish",
      reply: "Rahul ka lead create kar doon? Patia mein 2BHK, budget ₹65 Lakh.",
      spoken_reply: "Rahul ka lead create kar doon?",
      requires_confirmation: true,
      confirmation_token: "cnf_test123",
      extracted_entities: {
        customer_name: "Rahul",
        preferred_locality: "Patia",
        configuration: "2BHK",
        max_budget: 6500000,
      },
      missing_fields: [],
      data: {},
      suggested_actions: [],
    }),
    confirmAssistantAction: vi.fn().mockResolvedValue({
      status: "completed",
      intent: "CREATE_LEAD",
      recognized_language: "Hinglish",
      reply: "Done! Rahul (LD-1022) ka lead database mein save ho gaya hai.",
      spoken_reply: "Done! Rahul ka lead save ho gaya hai.",
      requires_confirmation: false,
      extracted_entities: {},
      missing_fields: [],
      data: { lead: { id: 22, lead_code: "LD-1022", customer_name: "Rahul" } },
      suggested_actions: [],
    }),
    getDataOverview: vi.fn().mockResolvedValue({
      counts: {
        leads: 100,
        properties: 60,
        appointments: 40,
        reminders: 75,
        interactions: 150,
        consultants: 12,
        builder_projects: 10,
        conversions: 8,
        learning_modules: 20,
      },
      lead_provenance: { "Synthetic Demo Data": 100 },
      lead_verification: { "Synthetic Demo": 100 },
      property_provenance: { "Synthetic Demo Data": 60 },
      property_verification: { "Synthetic Demo": 60 },
    }),
    listConsultants: vi.fn().mockResolvedValue([
      {
        id: 1,
        consultant_code: "CN-01",
        full_name: "Aarav Mohanty",
        role: "Principal Property Advisor",
        specialization_localities: ["Patia"],
        active: true,
        data_source: "Synthetic Demo Data",
        verification_status: "Synthetic Demo",
      },
    ]),
    listBuilderProjects: vi.fn().mockResolvedValue([]),
    getExportCsvUrl: vi.fn().mockReturnValue("http://localhost:8000/api/data/leads/export"),
    listIntegrations: vi.fn().mockResolvedValue([
      {
        id: 1,
        portal_key: "housing",
        portal_name: "Housing.com",
        brand_color: "#E03C31",
        status: "Manual Import Available",
        connection_method: "Authorized Feed & Manual CSV/Excel Import",
        capabilities: ["Property listing import", "Lead capture attribution"],
        auto_sync: false,
        sync_interval_hours: 12,
        total_leads_imported: 0,
        total_properties_imported: 0,
      },
      {
        id: 2,
        portal_key: "99acres",
        portal_name: "99acres.com",
        brand_color: "#005CA8",
        status: "Manual Import Available",
        connection_method: "XML/JSON Property Feed & Webhook",
        capabilities: ["Property listing import", "Lead source identification"],
        auto_sync: false,
        sync_interval_hours: 12,
        total_leads_imported: 0,
        total_properties_imported: 0,
      },
      {
        id: 3,
        portal_key: "magicbricks",
        portal_name: "Magicbricks",
        brand_color: "#D8232A",
        status: "Manual Import Available",
        connection_method: "Magicbricks Lead Plus API & Feed Import",
        capabilities: ["Property listing import", "Property information synchronisation"],
        auto_sync: false,
        sync_interval_hours: 12,
        total_leads_imported: 0,
        total_properties_imported: 0,
      },
    ]),
    configureIntegration: vi.fn().mockResolvedValue({ portal_key: "housing", status: "Requires Partner Approval", message: "Saved" }),
    syncIntegration: vi.fn().mockResolvedValue({ portal_key: "housing", status: "Success", details: "Feed checked" }),
    disconnectIntegration: vi.fn().mockResolvedValue({ portal_key: "housing", status: "Not Configured", message: "Disconnected" }),
    getPortalLogs: vi.fn().mockResolvedValue([]),
    importPortalFile: vi.fn().mockResolvedValue({
      portal_key: "housing",
      portal_name: "Housing.com",
      import_type: "leads",
      records_processed: 2,
      leads_added: 2,
      properties_added: 0,
      duplicates_skipped: 0,
      data_source: "Housing.com Import",
      verification_status: "Pending Verification",
      message: "Import complete",
    }),
    uploadPropertyImage: vi.fn().mockResolvedValue({ filename: "sample.jpg", url: "/uploads/sample.jpg", size_bytes: 1024 }),
  },
}));

function renderApp(initialRoute = "/", authenticated = true) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const initUser = authenticated
    ? { username: "aarav_demo", full_name: "Aarav Mohanty", role: "admin", is_demo: true }
    : null;
  const initTok = authenticated ? "tok_test_active" : null;
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider initialUser={initUser} initialToken={initTok}>
        <ToastProvider>
          <VoiceProvider>
            <MemoryRouter initialEntries={[initialRoute]}>
              <AppRoutes />
            </MemoryRouter>
          </VoiceProvider>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("Apna Ghar Mitra Frontend", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.sessionStorage.clear();
  });

  it("renders Voice Assistant welcome message, state badge, and handles text fallback + confirmation", async () => {
    const user = userEvent.setup();
    renderApp("/");

    expect(
      screen.getByText(/Namaste! Main Apna Ghar Mitra hoon/i)
    ).toBeInTheDocument();
    expect(screen.getByTestId("voice-state-badge")).toHaveTextContent("State: Idle");

    const input = screen.getByLabelText(/Voice transcript or text command/i);
    await user.type(input, "Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai.");
    await user.click(screen.getByRole("button", { name: /Send Command/i }));

    await waitFor(() => {
      expect(screen.getByTestId("voice-state-badge")).toHaveTextContent("State: Awaiting confirmation");
      expect(screen.getByTestId("confirmation-gate")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Approve & Execute/i }));

    await waitFor(() => {
      expect(api.confirmAssistantAction).toHaveBeenCalledWith({
        confirmation_token: "cnf_test123",
        approved: true,
        selected_slot: undefined,
      });
      expect(screen.getAllByText(/LD-1022/i).length).toBeGreaterThanOrEqual(1);
    });
  });

  it("navigates to Dashboard and displays KPI metrics", async () => {
    renderApp("/dashboard");
    await waitFor(() => {
      expect(screen.getByText("21")).toBeInTheDocument();
      expect(screen.getByText("₹2.53 Cr")).toBeInTheDocument();
    });
  });

  it("validates Add Lead form and creates a lead on Leads page", async () => {
    const user = userEvent.setup();
    renderApp("/leads");

    await waitFor(() => {
      expect(screen.getAllByText("Subham Patnaik").length).toBeGreaterThanOrEqual(1);
    });

    await user.click(screen.getByRole("button", { name: /Add Lead/i }));
    await user.click(screen.getByRole("button", { name: /Save Lead/i }));

    await waitFor(() => {
      expect(screen.getByText(/Customer name must be at least 2 characters/i)).toBeInTheDocument();
    });

    await user.type(screen.getByLabelText(/Customer Name/i), "Rahul Sharma");
    await user.click(screen.getByRole("button", { name: /Save Lead/i }));

    await waitFor(() => {
      expect(api.createLead).toHaveBeenCalled();
    });
  });

  it("runs Property Matching on Properties page and shows match results", async () => {
    const user = userEvent.setup();
    renderApp("/properties");

    await waitFor(() => {
      expect(screen.getByText("GreenView Residency 2BHK")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Match Finder/i }));
    await user.click(screen.getByRole("button", { name: /Find Matches/i }));

    await waitFor(() => {
      expect(screen.getByText(/100% Match/i)).toBeInTheDocument();
    });
  });

  it("completes a follow-up reminder on Follow-ups page", async () => {
    const user = userEvent.setup();
    renderApp("/followups");

    await waitFor(() => {
      expect(screen.getByText("Confirm Ananya Das site visit timing")).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /^Complete$/i }));

    await waitFor(() => {
      expect(api.updateReminder).toHaveBeenCalledWith(1, { status: "Completed" });
    });
  });

  it("renders Data Management overview, provenance policy, and consultants tab", async () => {
    const user = userEvent.setup();
    renderApp("/data-management");

    await waitFor(() => {
      expect(screen.getAllByText("100").length).toBeGreaterThanOrEqual(1);
      expect(screen.getAllByText("60").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText(/Data Provenance & Verification Policy/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole("button", { name: /Consultants/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Aarav Mohanty" })).toBeInTheDocument();
    });
  });

  it("renders Dashboard filter controls", async () => {
    renderApp("/dashboard");
    await waitFor(() => {
      expect(screen.getByLabelText(/Filter dashboard by consultant/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/Filter dashboard by locality/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/Filter dashboard by stage/i)).toBeInTheDocument();
    });
  });

  it("redirects unauthenticated users to login, supports credential login with error handling, and logs out", async () => {
    const user = userEvent.setup();
    renderApp("/dashboard", false);

    await waitFor(() => {
      expect(screen.getByText(/Secure Consultant Portal/i)).toBeInTheDocument();
    });

    // Invalid credential error display
    vi.mocked(api.login).mockRejectedValueOnce(new Error("Invalid username or password"));
    await user.type(screen.getByLabelText(/Username/i), "baduser");
    await user.type(screen.getByLabelText(/Password/i), "wrongpass");
    await user.click(screen.getByRole("button", { name: /Sign In to Workspace/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Invalid username or password/i);
    });

    // Valid credential login unlocks protected route
    vi.mocked(api.login).mockResolvedValueOnce({
      access_token: "tok_valid_123",
      token_type: "bearer",
      expires_in: 28800,
      username: "subham_test",
      full_name: "Subham Consultant",
      role: "consultant",
      is_demo: false,
    });
    await user.clear(screen.getByLabelText(/Username/i));
    await user.clear(screen.getByLabelText(/Password/i));
    await user.type(screen.getByLabelText(/Username/i), "subham_test");
    await user.type(screen.getByLabelText(/Password/i), "StrongPass!123");
    await user.click(screen.getByRole("button", { name: /Sign In to Workspace/i }));

    await waitFor(() => {
      expect(screen.getByText(/Monthly Target Progress/i)).toBeInTheDocument();
    });

    // Logout clears session and returns to login screen
    const signOutButtons = screen.getAllByRole("button", { name: /Sign Out/i });
    await user.click(signOutButtons[0]);
    await waitFor(() => {
      expect(screen.getByText(/Secure Consultant Portal/i)).toBeInTheDocument();
    });
  });

  it("handles Kokoro TTS stop/replay controls and falls back cleanly to text when TTS is unavailable", async () => {
    const user = userEvent.setup();
    vi.mocked(api.synthesizeSpeech).mockRejectedValueOnce(new Error("Neural TTS service unavailable"));
    renderApp("/");

    const input = screen.getByLabelText(/Voice transcript or text command/i);
    await user.type(input, "Rahul ka lead add karo");
    await user.click(screen.getByRole("button", { name: /Send Command/i }));

    await waitFor(() => {
      expect(screen.getAllByText(/Rahul ka lead create kar doon/i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getByTestId("tts-fallback-banner")).toHaveTextContent(
        /Voice audio fallback to text mode: Neural TTS service unavailable/i
      );
    });

    // Replay Last Reply triggers Kokoro synthesizeSpeech endpoint cleanly
    if (typeof window !== "undefined") {
      window.URL.createObjectURL = vi.fn(() => "blob:mock-wav");
      window.URL.revokeObjectURL = vi.fn();
      window.HTMLMediaElement.prototype.play = vi.fn().mockResolvedValue(undefined);
    }
    vi.mocked(api.synthesizeSpeech).mockResolvedValueOnce({
      blob: new Blob(["RIFFmockWAVE"], { type: "audio/wav" }),
      voiceUsed: "af_heart",
      detectedLang: "hinglish",
    });
    const replayBtn = screen.getByTestId("replay-audio-button");
    await user.click(replayBtn);

    await waitFor(() => {
      expect(api.synthesizeSpeech).toHaveBeenCalledTimes(2);
    });
  });

  it("lets consultants select English and Hindi Kokoro voices and speech speed in Settings", async () => {
    const user = userEvent.setup();
    renderApp("/settings");

    await waitFor(() => {
      expect(screen.getByLabelText(/English \/ Hinglish Neural Voice/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/Hindi Neural Voice/i)).toBeInTheDocument();
      expect(screen.getByText(/American English phonetics \(not Indian English\)/i)).toBeInTheDocument();
    });

    await user.selectOptions(screen.getByLabelText(/English \/ Hinglish Neural Voice/i), "am_michael");
    await user.selectOptions(screen.getByLabelText(/Hindi Neural Voice/i), "hm_omega");
    await user.click(screen.getByRole("button", { name: /Save Preferences/i }));

    await waitFor(() => {
      expect(api.updateProfile).toHaveBeenCalledWith(
        expect.objectContaining({
          preferred_en_voice: "am_michael",
          preferred_hi_voice: "hm_omega",
        })
      );
    });
  });

  it("guides first-time setup when no admin exists, rejecting mismatched passwords and creating admin", async () => {
    const user = userEvent.setup();
    vi.mocked(api.getAuthConfig).mockResolvedValueOnce({
      auth_required: true,
      demo_mode: false,
      app_env: "production",
      allow_registration: true,
      has_admin: false,
      needs_setup: true,
    });

    renderApp("/login", false);

    await waitFor(() => {
      expect(screen.getByText(/Initial Administrator Setup/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Initialize Administrator Account/i })).toBeInTheDocument();
    });

    await user.type(screen.getByLabelText(/Administrator Full Name/i), "Root Administrator");
    await user.type(screen.getByLabelText(/Administrator Email/i), "admin@apnagharmitra.com");
    await user.type(screen.getByLabelText(/Username/i), "root_admin");
    await user.type(screen.getByLabelText(/^Password \*/i), "SecureAdminPass!123");
    await user.type(screen.getByLabelText(/Confirm Password/i), "DifferentPass!999");
    await user.click(screen.getByRole("button", { name: /Initialize Administrator Account/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Passwords do not match/i);
    });

    await user.clear(screen.getByLabelText(/Confirm Password/i));
    await user.type(screen.getByLabelText(/Confirm Password/i), "SecureAdminPass!123");
    await user.click(screen.getByRole("button", { name: /Initialize Administrator Account/i }));

    await waitFor(() => {
      expect(api.setupAdmin).toHaveBeenCalledWith(
        expect.objectContaining({
          username: "root_admin",
          email: "admin@apnagharmitra.com",
          full_name: "Root Administrator",
          password: "SecureAdminPass!123",
        })
      );
    });
  });

  it("renders Real Estate Portal Integrations section with Housing.com, 99acres and Magicbricks", async () => {
    renderApp("/settings");

    await waitFor(() => {
      expect(screen.getByText(/Real Estate Portal Integrations/i)).toBeInTheDocument();
      expect(screen.getByText("Housing.com")).toBeInTheDocument();
      expect(screen.getByText("99acres.com")).toBeInTheDocument();
      expect(screen.getByText("Magicbricks")).toBeInTheDocument();
      expect(screen.getByText(/3 Major Portals Supported/i)).toBeInTheDocument();
    });
  });
});
