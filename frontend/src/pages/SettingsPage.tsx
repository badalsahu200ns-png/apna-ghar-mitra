import React, { useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, RotateCcw, Save, ShieldCheck, Square } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { useVoice } from "../context/VoiceContext";
import { KOKORO_EN_VOICES, KOKORO_HI_VOICES, SUPPORTED_LANGUAGES } from "../services/voiceAdapter";
import { Badge, Button, Card, ConfirmDialog, Skeleton } from "../components/ui/primitives";
import { PortalIntegrationsSection } from "../components/integrations/PortalIntegrationsSection";

export function SettingsPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();
  const {
    setLanguage,
    setSpeechSpeed,
    speechEnabled,
    setSpeechEnabled,
    setPreferredEnVoice,
    setPreferredHiVoice,
    speakReply,
    stopVoicePlayback,
    isGeneratingVoice,
    isSpeaking,
  } = useVoice();

  const [resetOpen, setResetOpen] = useState(false);
  const [resetting, setResetting] = useState(false);

  const { data: profile, isLoading } = useQuery({
    queryKey: ["settings-profile"],
    queryFn: api.getProfile,
  });

  const [form, setForm] = useState({
    full_name: "",
    business_name: "",
    phone: "",
    email: "",
    preferred_language: "hi-IN",
    speech_speed: 1.0,
    preferred_en_voice: "af_heart",
    preferred_hi_voice: "hf_alpha",
    theme_preference: "light",
    in_app_reminders: true,
    appointment_alerts: true,
  });

  useEffect(() => {
    if (profile) {
      setForm({
        full_name: profile.full_name,
        business_name: profile.business_name,
        phone: profile.phone || "",
        email: profile.email || "",
        preferred_language: profile.preferred_language,
        speech_speed: profile.speech_speed,
        preferred_en_voice: profile.preferred_en_voice || "af_heart",
        preferred_hi_voice: profile.preferred_hi_voice || "hf_alpha",
        theme_preference: profile.theme_preference,
        in_app_reminders: profile.notification_preferences?.in_app_reminders ?? true,
        appointment_alerts: profile.notification_preferences?.appointment_alerts ?? true,
      });
    }
  }, [profile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateProfile({
        full_name: form.full_name,
        business_name: form.business_name,
        phone: form.phone,
        email: form.email,
        preferred_language: form.preferred_language,
        speech_speed: form.speech_speed,
        preferred_en_voice: form.preferred_en_voice,
        preferred_hi_voice: form.preferred_hi_voice,
        theme_preference: form.theme_preference,
        notification_preferences: {
          in_app_reminders: form.in_app_reminders,
          appointment_alerts: form.appointment_alerts,
          voice_feedback: speechEnabled,
        },
      });
      setLanguage(form.preferred_language);
      setSpeechSpeed(form.speech_speed);
      setPreferredEnVoice(form.preferred_en_voice);
      setPreferredHiVoice(form.preferred_hi_voice);
      document.documentElement.classList.toggle("dark", form.theme_preference === "dark");
      notify("Settings Saved", "success", "Profile & voice preferences updated.");
      queryClient.invalidateQueries({ queryKey: ["settings-profile"] });
    } catch (err: any) {
      notify("Save Failed", "error", err?.message);
    }
  };

  const handleResetDemo = async () => {
    setResetting(true);
    try {
      await api.resetDemoData();
      notify("Demo Data Reset", "success", "Database restored to initial fictional Bhubaneswar demonstration dataset.");
      setResetOpen(false);
      queryClient.invalidateQueries();
    } catch (err: any) {
      notify("Reset Failed", "error", err?.message);
    } finally {
      setResetting(false);
    }
  };

  if (isLoading) return <Skeleton className="h-80" />;

  return (
    <div className="space-y-6 max-w-4xl">
      <Card className="p-6">
        <div className="flex items-center justify-between border-b border-[#E5EAE6] pb-4 mb-5">
          <div>
            <h2 className="text-base font-bold text-[#192B25]">Consultant Profile &amp; Voice Preferences</h2>
            <p className="text-xs text-[#68766F] mt-0.5">
              Demo Profile Mode — local SQLite persistence, zero paid external API keys required
            </p>
          </div>
          <Badge tone="emerald">Demo Profile</Badge>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1">Agent Name</label>
              <input
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Business / Agency Name</label>
              <input
                value={form.business_name}
                onChange={(e) => setForm({ ...form, business_name: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Phone Number</label>
              <input
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Email</label>
              <input
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Preferred Speech Language</label>
              <select
                value={form.preferred_language}
                onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {SUPPORTED_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label} ({l.nativeLabel})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">
                Speech Synthesis Speed ({form.speech_speed.toFixed(1)}x)
              </label>
              <input
                type="range"
                min="0.7"
                max="1.5"
                step="0.1"
                value={form.speech_speed}
                onChange={(e) => setForm({ ...form, speech_speed: Number(e.target.value) })}
                className="w-full accent-[#13856A]"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label htmlFor="preferred-en-voice" className="block text-xs font-semibold">
                  English / Hinglish Neural Voice (Kokoro-82M)
                </label>
                <button
                  type="button"
                  onClick={() =>
                    isGeneratingVoice || isSpeaking
                      ? stopVoicePlayback()
                      : void speakReply(
                          "Namaste! Rahul's 2BHK property search in Patia is ready.",
                          form.preferred_en_voice,
                          "en-IN"
                        )
                  }
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#13856A] hover:underline cursor-pointer"
                >
                  {isGeneratingVoice || isSpeaking ? (
                    <>
                      <Square className="h-3 w-3" /> Stop
                    </>
                  ) : (
                    <>
                      <Play className="h-3 w-3" /> Preview EN
                    </>
                  )}
                </button>
              </div>
              <select
                id="preferred-en-voice"
                value={form.preferred_en_voice}
                onChange={(e) => setForm({ ...form, preferred_en_voice: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {KOKORO_EN_VOICES.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label} — {v.accentNote}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-[11px] text-[#68766F]">
                Note: Kokoro-82M English voices use American English phonetics (not Indian English).
              </p>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label htmlFor="preferred-hi-voice" className="block text-xs font-semibold">
                  Hindi Neural Voice (Kokoro-82M)
                </label>
                <button
                  type="button"
                  onClick={() =>
                    isGeneratingVoice || isSpeaking
                      ? stopVoicePlayback()
                      : void speakReply(
                          "नमस्ते! राहुल की प्रॉपर्टी विज़िट शनिवार सुबह तय है।",
                          form.preferred_hi_voice,
                          "hi-IN"
                        )
                  }
                  className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#13856A] hover:underline cursor-pointer"
                >
                  {isGeneratingVoice || isSpeaking ? (
                    <>
                      <Square className="h-3 w-3" /> Stop
                    </>
                  ) : (
                    <>
                      <Play className="h-3 w-3" /> Preview HI
                    </>
                  )}
                </button>
              </div>
              <select
                id="preferred-hi-voice"
                value={form.preferred_hi_voice}
                onChange={(e) => setForm({ ...form, preferred_hi_voice: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {KOKORO_HI_VOICES.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label} — {v.accentNote}
                  </option>
                ))}
              </select>
              <p className="mt-1 text-[11px] text-[#68766F]">
                Used automatically for Devanagari Hindi replies (Open-source Apache-2.0 local inference).
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-5 pt-2">
            <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={speechEnabled}
                onChange={(e) => setSpeechEnabled(e.target.checked)}
                className="accent-[#13856A]"
              />
              Enable Spoken Voice Replies
            </label>
            <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={form.in_app_reminders}
                onChange={(e) => setForm({ ...form, in_app_reminders: e.target.checked })}
                className="accent-[#13856A]"
              />
              In-App Reminder Alerts
            </label>
            <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={form.appointment_alerts}
                onChange={(e) => setForm({ ...form, appointment_alerts: e.target.checked })}
                className="accent-[#13856A]"
              />
              Appointment Notifications
            </label>
          </div>

          <div className="flex justify-end pt-3 border-t border-[#E5EAE6]">
            <Button type="submit">
              <Save className="h-4 w-4" /> Save Preferences
            </Button>
          </div>
        </form>
      </Card>

      {/* Real Estate Portal Integrations */}
      <PortalIntegrationsSection />

      <Card className="p-6 space-y-4">
        <div className="flex items-start gap-3">
          <ShieldCheck className="h-5 w-5 text-[#13856A] shrink-0 mt-0.5" />
          <div className="text-xs text-[#495750] space-y-1">
            <h3 className="text-sm font-bold text-[#192B25]">Privacy, Security &amp; Demo Disclosure</h3>
            <p>
              All customer leads, phone numbers, property listings, simulated telephone calls, and calendar slots seeded in this workspace are fictional Bhubaneswar demonstration data.
            </p>
            <p>
              No customer information is sent to external AI training pipelines, and no real phone calls, SMS, or WhatsApp messages are dispatched by this application.
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between pt-3 border-t border-[#E5EAE6]">
          <div>
            <p className="text-xs font-semibold text-[#192B25]">Reset Development Demo Data</p>
            <p className="text-[11px] text-[#68766F]">Restores the 100 demo leads, 60 properties, 40 appointments, 75 reminders, 12 consultants, and 20 academy modules.</p>
          </div>
          <Button variant="outline" onClick={() => setResetOpen(true)}>
            <RotateCcw className="h-4 w-4" /> Reset Demo Data
          </Button>
        </div>
      </Card>

      <ConfirmDialog
        open={resetOpen}
        onClose={() => setResetOpen(false)}
        onConfirm={handleResetDemo}
        title="Reset Demonstration Dataset"
        message="This will wipe your current local test changes and restore the default fictional Bhubaneswar demonstration dataset. Proceed?"
        confirmLabel="Reset Demo Data"
        loading={resetting}
      />
    </div>
  );
}
