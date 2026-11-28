import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Building2,
  CalendarDays,
  Check,
  CheckCircle2,
  Clock,
  ExternalLink,
  Globe,
  MapPin,
  Mic,
  MicOff,
  Phone,
  PhoneCall,
  RotateCcw,
  Send,
  Sparkles,
  Square,
  User,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { useVoice } from "../context/VoiceContext";
import { SUPPORTED_LANGUAGES } from "../services/voiceAdapter";
import { formatINR, formatTime12h } from "../utils/format";
import { Badge, Button, Card } from "../components/ui/primitives";
import { CallSimulatorModal } from "../components/leads/CallSimulatorModal";
import type { MatchedPropertyItem, SlotOption } from "../types";

const QUICK_PROMPTS = [
  "Show me tomorrow's leads.",
  "Kal ke leads dikhao.",
  "Show tomorrow's site visits.",
  "Show overdue follow-ups.",
  "Show Rahul's lead details.",
  "Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai.",
  "Rahul ke liye matching properties dikhao.",
  "Rahul ko call karke Saturday ki site visit ke baare mein poochho.",
  "Saturday ko Rahul ke liye site visit schedule karo.",
  "Mera monthly sales target kitna complete hua?",
  "Agreement to Sale kya hota hai?",
];

export function VoiceAssistantPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const {
    voiceState,
    language,
    setLanguage,
    speechEnabled,
    setSpeechEnabled,
    isGeneratingVoice,
    isSpeaking,
    lastSpokenReply,
    ttsStatusNotice,
    clearTtsNotice,
    speakReply,
    stopVoicePlayback,
    replayLastReply,
    transcript,
    setTranscript,
    lastCommand,
    recognizedLanguage,
    errorMessage,
    micLevel,
    speechSupported,
    messages,
    activeConfirmation,
    startListening,
    stopListening,
    cancelListening,
    submitCommand,
    repeatLastCommand,
    confirmAction,
    clearError,
    resetConversation,
  } = useVoice();

  const [selectedSlot, setSelectedSlot] = useState<string>("11:00");
  const [callModalData, setCallModalData] = useState<{
    open: boolean;
    leadId: number | null;
    customerName: string;
    phone?: string;
    script?: string;
  }>({ open: false, leadId: null, customerName: "" });

  const isListening = voiceState === "Listening" || voiceState === "Transcribing";
  const isBusy = voiceState === "Processing" || voiceState === "Executing";

  const stateBadgeTone = () => {
    if (voiceState === "Listening" || voiceState === "Transcribing") return "emerald";
    if (voiceState === "Awaiting confirmation") return "warning";
    if (voiceState === "Completed") return "success";
    if (voiceState === "Failed" || voiceState === "Microphone permission required") return "danger";
    return "neutral";
  };

  const handleConfirm = async (approved: boolean) => {
    const slotToUse =
      activeConfirmation?.intent === "SCHEDULE_APPOINTMENT" ? selectedSlot : undefined;
    const res = await confirmAction(approved, slotToUse);
    if (res) {
      queryClient.invalidateQueries();
      if (res.data?.open_call_simulator && res.data?.call_context) {
        const ctx = res.data.call_context;
        setCallModalData({
          open: true,
          leadId: ctx.lead_id,
          customerName: ctx.customer_name,
          phone: ctx.phone,
          script: ctx.script,
        });
      }
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void submitCommand();
  };

  return (
    <div className="space-y-6">
      {/* Top Voice Control Card */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-[#E5EAE6] pb-4">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <Badge tone={stateBadgeTone()} data-testid="voice-state-badge">
                State: {voiceState}
              </Badge>
              <Badge tone="neutral">Recognized: {recognizedLanguage}</Badge>
              {(isGeneratingVoice || isSpeaking) && (
                <Badge tone="emerald" data-testid="voice-speaking-badge">
                  {isGeneratingVoice ? "Generating AI Voice..." : "Speaking (Kokoro-82M)"}
                </Badge>
              )}
              {!speechSupported && (
                <Badge tone="warning">Browser Speech API unavailable — Text mode active</Badge>
              )}
            </div>
            <p className="mt-2 text-xs text-[#68766F]">
              Regional &amp; Hinglish voice recognition depends on your browser&apos;s speech engine. Text input is always ready below.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 rounded-xl border border-[#E5EAE6] bg-[#F7F8F5] px-3 py-1.5">
              <Globe className="h-4 w-4 text-[#13856A]" />
              <label htmlFor="voice-lang-select" className="sr-only">
                Preferred speech language
              </label>
              <select
                id="voice-lang-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="bg-transparent text-xs font-medium text-[#192B25] focus:outline-none"
              >
                {SUPPORTED_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>
                    {l.label} ({l.nativeLabel})
                  </option>
                ))}
              </select>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={() => setSpeechEnabled(!speechEnabled)}
              title="Toggle spoken voice replies"
            >
              {speechEnabled ? <Volume2 className="h-4 w-4 text-[#13856A]" /> : <VolumeX className="h-4 w-4" />}
              <span>{speechEnabled ? "Voice Reply On" : "Muted"}</span>
            </Button>

            {(isGeneratingVoice || isSpeaking) && (
              <Button
                variant="outline"
                size="sm"
                onClick={stopVoicePlayback}
                data-testid="stop-audio-button"
              >
                <Square className="h-3.5 w-3.5 text-[#D9534F]" />
                Stop Audio
              </Button>
            )}

            {lastSpokenReply && !(isGeneratingVoice || isSpeaking) && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => void replayLastReply()}
                data-testid="replay-audio-button"
              >
                <Volume2 className="h-3.5 w-3.5 text-[#13856A]" />
                Replay
              </Button>
            )}

            {lastCommand && (
              <Button variant="outline" size="sm" onClick={() => void repeatLastCommand()} disabled={isBusy}>
                <RotateCcw className="h-3.5 w-3.5" />
                Repeat
              </Button>
            )}

            <Button variant="ghost" size="sm" onClick={resetConversation}>
              New Session
            </Button>
          </div>
        </div>

        {/* Central Microphone Interaction Area */}
        <div className="py-6 flex flex-col items-center text-center">
          <div className="relative flex items-center justify-center">
            {isListening && (
              <span className="mic-pulse-ring absolute h-28 w-28 rounded-full bg-[#13856A]/25 pointer-events-none" />
            )}
            <button
              type="button"
              onClick={isListening ? stopListening : startListening}
              disabled={isBusy}
              aria-label={isListening ? "Stop listening" : "Start voice command"}
              className={`relative z-10 flex h-24 w-24 items-center justify-center rounded-full shadow-elevated transition-all cursor-pointer ${
                isListening
                  ? "bg-[#D9534F] text-white hover:bg-[#b8403c]"
                  : "bg-[#13856A] text-white hover:bg-[#08634F]"
              } disabled:opacity-60`}
            >
              {isListening ? <MicOff className="h-9 w-9" /> : <Mic className="h-9 w-9" />}
            </button>
          </div>

          <p className="mt-3 text-sm font-semibold text-[#192B25]">
            {isListening
              ? "Listening... Tap to stop or speak clearly"
              : isBusy
              ? "Mitra is processing your request..."
              : "Tap the microphone to speak or type below"}
          </p>

          {isListening && (
            <div className="mt-3 flex items-center gap-3">
              <div className="h-2 w-40 rounded-full bg-[#E5EAE6] overflow-hidden">
                <div
                  className="h-full bg-[#13856A] transition-all duration-100"
                  style={{ width: `${Math.max(12, micLevel)}%` }}
                />
              </div>
              <Button variant="outline" size="sm" onClick={cancelListening}>
                Cancel
              </Button>
            </div>
          )}

          {/* Error Banner */}
          {errorMessage && (
            <div
              role="alert"
              className="mt-4 flex items-center justify-between gap-3 rounded-xl border border-[#F5C5C3] bg-[#FCECEC] px-4 py-2.5 text-left text-xs text-[#A83834] max-w-2xl w-full"
            >
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
              <button type="button" onClick={clearError} aria-label="Dismiss error">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {/* Neural TTS Fallback Banner */}
          {ttsStatusNotice && (
            <div
              data-testid="tts-fallback-banner"
              className="mt-3 flex items-center justify-between gap-3 rounded-xl border border-[#F0D9B5] bg-[#FFF8EB] px-4 py-2 text-left text-xs text-[#7D5312] max-w-2xl w-full"
            >
              <span>{ttsStatusNotice}</span>
              <button type="button" onClick={clearTtsNotice} aria-label="Dismiss audio notice">
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {/* Editable Transcript & Text Input Fallback */}
          <form onSubmit={handleFormSubmit} className="mt-5 w-full max-w-3xl">
            <label htmlFor="mitra-command-input" className="sr-only">
              Voice transcript or text command
            </label>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                id="mitra-command-input"
                type="text"
                value={transcript}
                onChange={(e) => setTranscript(e.target.value)}
                placeholder="Bolkar ya likhkar poochhein — e.g. 'Mitra, Rahul ka lead add karo. Usko Patia mein 2BHK chahiye, budget 65 lakh hai.'"
                className="flex-1 rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-4 py-3 text-sm text-[#192B25] placeholder:text-[#68766F] focus:border-[#13856A] focus:bg-white focus:outline-none"
              />
              <Button type="submit" size="lg" disabled={isBusy || !transcript.trim()}>
                <Send className="h-4 w-4" />
                Send Command
              </Button>
            </div>
          </form>

          {/* Demo Quick Prompts */}
          <div className="mt-4 flex flex-wrap justify-center gap-1.5 max-w-4xl">
            {QUICK_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                type="button"
                onClick={() => void submitCommand(prompt)}
                disabled={isBusy}
                className="rounded-full border border-[#E5EAE6] bg-[#F7F8F5] px-3 py-1 text-xs text-[#495750] hover:border-[#13856A] hover:bg-[#E7F4F0] hover:text-[#08634F] transition-colors"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {/* Active Confirmation Gate Card */}
      {activeConfirmation && (
        <Card className="border-2 border-[#E8A23B] bg-[#FFFDF8] p-5" data-testid="confirmation-gate">
          <div className="flex items-start gap-3">
            <div className="rounded-xl bg-[#FDF5E6] p-2.5 text-[#9A6315]">
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="flex-1 space-y-3">
              <div>
                <h2 className="text-sm font-bold text-[#192B25]">Action Confirmation Required</h2>
                <p className="text-sm text-[#192B25] mt-1">{activeConfirmation.reply}</p>
              </div>

              {/* Extracted Entities Preview */}
              <div className="flex flex-wrap gap-2">
                {Object.entries(activeConfirmation.extracted_entities || {})
                  .filter(([, v]) => v !== null && v !== undefined && v !== false && v !== "")
                  .map(([k, v]) => (
                    <Badge key={k} tone="emerald">
                      {k}: {k.includes("budget") && typeof v === "number" ? formatINR(v) : String(v)}
                    </Badge>
                  ))}
              </div>

              {/* Available Slots Selector when scheduling appointment */}
              {activeConfirmation.intent === "SCHEDULE_APPOINTMENT" &&
                Array.isArray(activeConfirmation.data?.slots) && (
                  <div className="space-y-2 pt-1">
                    <p className="text-xs font-semibold text-[#192B25]">
                      Select Available Slot ({activeConfirmation.data.date_label}):
                    </p>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                      {(activeConfirmation.data.slots as SlotOption[]).map((slot) => (
                        <button
                          key={slot.start_time}
                          type="button"
                          disabled={!slot.is_available}
                          onClick={() => setSelectedSlot(slot.start_time)}
                          className={`rounded-xl border px-3 py-2 text-xs font-medium text-left transition-colors ${
                            !slot.is_available
                              ? "border-[#E5EAE6] bg-[#F2F4F2] text-[#9BA9A2] line-through cursor-not-allowed"
                              : selectedSlot === slot.start_time
                              ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F] font-semibold"
                              : "border-[#E5EAE6] bg-white text-[#192B25] hover:border-[#13856A]"
                          }`}
                        >
                          {formatTime12h(slot.start_time)}
                          {!slot.is_available && " (Booked)"}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

              <div className="flex flex-wrap gap-2 pt-1">
                <Button onClick={() => void handleConfirm(true)} disabled={isBusy}>
                  <Check className="h-4 w-4" />
                  Approve &amp; Execute
                </Button>
                <Button variant="outline" onClick={() => void handleConfirm(false)} disabled={isBusy}>
                  <X className="h-4 w-4" />
                  Cancel
                </Button>
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Conversation Timeline */}
      <div className="space-y-3" aria-label="Assistant conversation history">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-3xl rounded-2xl px-4 py-3.5 text-sm shadow-card ${
                msg.role === "user"
                  ? "bg-[#13856A] text-white"
                  : "border border-[#E5EAE6] bg-white text-[#192B25]"
              }`}
            >
              <div className="flex items-center justify-between gap-4 mb-1">
                <span className={`text-[11px] font-semibold ${msg.role === "user" ? "text-white/80" : "text-[#13856A]"}`}>
                  {msg.role === "user" ? "You" : "Apna Ghar Mitra"}
                </span>
                <div className="flex items-center gap-2">
                  {msg.role === "assistant" && (
                    <button
                      type="button"
                      onClick={() => void speakReply(msg.spokenText || msg.text)}
                      title="Listen to this response"
                      aria-label="Listen to assistant response"
                      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium text-[#13856A] hover:bg-[#EAF4F0] cursor-pointer"
                    >
                      <Volume2 className="h-3 w-3" />
                      <span>Listen</span>
                    </button>
                  )}
                  <span className={`text-[11px] ${msg.role === "user" ? "text-white/75" : "text-[#68766F]"}`}>
                    {msg.timestamp}
                  </span>
                </div>
              </div>
              <p className="whitespace-pre-line leading-relaxed">{msg.text}</p>

              {/* Inline Property Match Results */}
              {msg.response?.intent === "MATCH_PROPERTIES" && msg.response.data?.match_result && (
                <div className="mt-3 space-y-2 border-t border-[#E5EAE6] pt-3">
                  <p className="text-xs font-semibold text-[#08634F]">
                    Verified Available Matches ({msg.response.data.match_result.exact_matches?.length || 0} exact):
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {(msg.response.data.match_result.exact_matches as MatchedPropertyItem[])?.map((item) => (
                      <div key={item.property.id} className="rounded-xl border border-[#C6E6DC] bg-[#F4FAF8] p-3">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-xs text-[#192B25] flex items-center gap-1">
                              <Building2 className="h-3.5 w-3.5 text-[#13856A]" />
                              {item.property.title}
                            </p>
                            <p className="text-[11px] text-[#68766F]">
                              {item.property.location} • {item.property.configuration} • {item.property.area_sqft} sq ft
                            </p>
                          </div>
                          <Badge tone="success">{item.match_score}% Match</Badge>
                        </div>
                        <p className="mt-1.5 text-sm font-bold text-[#08634F]">{formatINR(item.property.price)}</p>
                        <ul className="mt-1.5 space-y-0.5 text-[11px] text-[#495750]">
                          {item.match_reasons.slice(0, 3).map((r, idx) => (
                            <li key={idx} className="flex items-center gap-1">
                              <CheckCircle2 className="h-3 w-3 text-[#24966E] shrink-0" />
                              <span>{r}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Inline Property Comparison Table */}
              {msg.response?.intent === "COMPARE_PROPERTIES" && msg.response.data?.comparison?.compared_properties && (
                <div className="mt-3 overflow-x-auto border-t border-[#E5EAE6] pt-3">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="text-[#68766F]">
                        <th className="py-1 pr-3">Property</th>
                        <th className="py-1 pr-3">Price</th>
                        <th className="py-1 pr-3">Rate/sq ft</th>
                        <th className="py-1">Area</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5EAE6]">
                      {msg.response.data.comparison.compared_properties.map((item: any) => (
                        <tr key={item.property.id}>
                          <td className="py-1.5 pr-3 font-semibold">{item.property.title}</td>
                          <td className="py-1.5 pr-3 font-bold text-[#08634F]">{formatINR(item.property.price)}</td>
                          <td className="py-1.5 pr-3">₹{Number(item.price_per_sqft).toLocaleString("en-IN")}</td>
                          <td className="py-1.5">{item.property.area_sqft} sq ft</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* Inline Structured Visual Lead Cards for Date-based Retrieval & Search */}
              {Array.isArray(msg.response?.data?.leads) && msg.response.data.leads.length > 0 && msg.response?.intent !== "STALE_LEADS" && (
                <div className="mt-3 space-y-2.5 border-t border-[#E5EAE6] pt-3">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold text-[#08634F] flex items-center gap-1.5">
                      <User className="h-3.5 w-3.5 text-[#13856A]" />
                      <span>
                        Scheduled Customer Leads ({msg.response.data.count || msg.response.data.leads.length} found
                        {msg.response.data.date_label ? ` • ${msg.response.data.date_label}` : ""})
                      </span>
                    </p>
                    {msg.response.data.date && (
                      <span className="text-[11px] font-medium text-[#68766F] bg-[#F4F6F4] px-2 py-0.5 rounded-md">
                        {msg.response.data.date}
                      </span>
                    )}
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {msg.response.data.leads.map((lead: any) => (
                      <div
                        key={lead.id}
                        className="rounded-xl border border-[#C6E6DC] bg-[#FAFDFB] p-3 shadow-xs hover:border-[#13856A] transition-all"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-xs text-[#192B25] flex items-center gap-1.5">
                              <span>{lead.customer_name}</span>
                              <span className="text-[10px] font-normal text-[#68766F] bg-[#E8EFEA] px-1.5 py-0.5 rounded">
                                {lead.lead_code}
                              </span>
                            </p>
                            <p className="text-[11px] text-[#68766F] mt-0.5 flex items-center gap-1">
                              <MapPin className="h-3 w-3 text-[#13856A]" />
                              {lead.preferred_locality} • {lead.configuration}
                            </p>
                          </div>
                          <div className="flex flex-col items-end gap-1">
                            <Badge
                              tone={
                                lead.status === "New"
                                  ? "emerald"
                                  : lead.status === "Contacted"
                                  ? "warning"
                                  : "neutral"
                              }
                            >
                              {lead.status}
                            </Badge>
                            {lead.priority && (
                              <span
                                className={`text-[10px] font-medium px-1.5 py-0.5 rounded ${
                                  lead.priority === "High"
                                    ? "bg-[#FCECEC] text-[#A83834]"
                                    : "bg-[#F7F8F5] text-[#495750]"
                                }`}
                              >
                                {lead.priority} Priority
                              </span>
                            )}
                          </div>
                        </div>

                        <div className="mt-2 flex items-center justify-between text-xs border-t border-[#E5EAE6]/60 pt-2">
                          <div>
                            <span className="text-[10px] text-[#68766F] block">Budget</span>
                            <span className="font-bold text-[#08634F]">
                              {lead.max_budget ? formatINR(lead.max_budget) : "Flexible"}
                            </span>
                          </div>
                          {lead.follow_up_time && (
                            <div className="text-right">
                              <span className="text-[10px] text-[#68766F] block">Scheduled</span>
                              <span className="inline-flex items-center gap-1 font-semibold text-[#192B25] text-[11px] bg-[#EAF4F0] px-1.5 py-0.5 rounded">
                                <Clock className="h-2.5 w-2.5 text-[#13856A]" />
                                {lead.follow_up_time}
                              </span>
                            </div>
                          )}
                        </div>

                        {lead.action_detail && (
                          <p className="mt-1.5 text-[11px] text-[#495750] bg-white border border-[#E5EAE6] px-2 py-1 rounded">
                            <span className="font-medium text-[#13856A]">{lead.action_type || "Action"}:</span>{" "}
                            {lead.action_detail}
                          </p>
                        )}

                        <div className="mt-1 text-[10px] text-[#68766F]">
                          Consultant: <span className="font-medium text-[#192B25]">{lead.assigned_agent}</span>
                        </div>

                        {/* Action buttons */}
                        <div className="mt-2.5 flex items-center gap-1.5 pt-1.5 border-t border-[#E5EAE6]/50">
                          <button
                            type="button"
                            onClick={() =>
                              setCallModalData({
                                open: true,
                                leadId: lead.id,
                                customerName: lead.customer_name,
                                phone: lead.phone,
                                script: `Hello ${lead.customer_name}, this is regarding your ${lead.configuration} requirement in ${lead.preferred_locality}.`,
                              })
                            }
                            className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg bg-[#13856A] px-2 py-1 text-[11px] font-semibold text-white hover:bg-[#08634F] transition-colors cursor-pointer"
                          >
                            <Phone className="h-3 w-3" />
                            Call
                          </button>
                          <button
                            type="button"
                            onClick={() =>
                              void submitCommand(`${lead.customer_name} ke liye matching properties dikhao.`)
                            }
                            className="flex-1 inline-flex items-center justify-center gap-1 rounded-lg border border-[#C6E6DC] bg-white px-2 py-1 text-[11px] font-semibold text-[#08634F] hover:bg-[#EAF4F0] transition-colors cursor-pointer"
                          >
                            <Building2 className="h-3 w-3" />
                            Match
                          </button>
                          <button
                            type="button"
                            onClick={() => navigate("/leads")}
                            className="inline-flex items-center justify-center rounded-lg border border-[#E5EAE6] bg-white px-2 py-1 text-[11px] font-medium text-[#68766F] hover:text-[#192B25] transition-colors cursor-pointer"
                            title="View in CRM Leads"
                          >
                            <ExternalLink className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Inline Structured Visual Site Visit Cards */}
              {Array.isArray(msg.response?.data?.appointments) && msg.response.data.appointments.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-[#E5EAE6] pt-3">
                  <p className="text-xs font-semibold text-[#08634F] flex items-center gap-1.5">
                    <CalendarDays className="h-3.5 w-3.5 text-[#13856A]" />
                    <span>
                      Scheduled Site Visits ({msg.response.data.count || msg.response.data.appointments.length} total
                      {msg.response.data.date_label ? ` • ${msg.response.data.date_label}` : ""}):
                    </span>
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                    {msg.response.data.appointments.map((appt: any) => (
                      <div
                        key={appt.id}
                        className="rounded-xl border border-[#BDE6D4] bg-[#F4FAF8] p-3 shadow-xs hover:border-[#13856A] transition-all"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-xs text-[#192B25]">{appt.customer_name}</p>
                            <p className="text-[11px] text-[#08634F] font-medium">{appt.property_title}</p>
                          </div>
                          <Badge tone="emerald">{appt.status}</Badge>
                        </div>
                        <div className="mt-2 text-xs text-[#495750] space-y-0.5">
                          <p className="flex items-center gap-1 text-[11px]">
                            <Clock className="h-3 w-3 text-[#13856A]" />
                            <span>
                              {appt.appointment_date} at {formatTime12h(appt.start_time)} IST
                            </span>
                          </p>
                          <p className="flex items-center gap-1 text-[11px]">
                            <MapPin className="h-3 w-3 text-[#68766F]" />
                            <span className="truncate">{appt.meeting_location}</span>
                          </p>
                        </div>
                        <div className="mt-2.5 flex items-center justify-between border-t border-[#E5EAE6]/50 pt-1.5 text-[11px]">
                          <span className="text-[#68766F]">Agent: {appt.assigned_agent}</span>
                          <span className="font-mono text-[10px] text-[#68766F] bg-[#E8EFEA] px-1.5 py-0.5 rounded">
                            {appt.appointment_code}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Inline Structured Reminders / Overdue Cards */}
              {Array.isArray(msg.response?.data?.reminders) && msg.response.data.reminders.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-[#E5EAE6] pt-3">
                  <p className="text-xs font-semibold text-[#A83834] flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-[#D9534F]" />
                    <span>
                      {msg.response.data.overdue ? "Overdue Reminders (Action Required)" : "Pending Follow-up Reminders"}{" "}
                      ({msg.response.data.count || msg.response.data.reminders.length}):
                    </span>
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    {msg.response.data.reminders.map((rem: any) => (
                      <div
                        key={rem.id}
                        className={`rounded-xl border p-2.5 text-xs ${
                          msg.response?.data?.overdue
                            ? "border-[#F5C5C3] bg-[#FFF8F8]"
                            : "border-[#E5EAE6] bg-[#FAFBF9]"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-1.5">
                          <p className="font-semibold text-[#192B25]">{rem.customer_name || "Customer"}</p>
                          <span
                            className={`text-[10px] font-medium px-1.5 py-0.5 rounded ${
                              rem.priority === "High"
                                ? "bg-[#FCECEC] text-[#A83834]"
                                : "bg-[#F0F2EF] text-[#495750]"
                            }`}
                          >
                            {rem.priority}
                          </span>
                        </div>
                        <p className="text-[11px] text-[#495750] mt-1 line-clamp-2">{rem.title}</p>
                        <div className="mt-2 flex items-center justify-between text-[10px] text-[#68766F]">
                          <span>
                            Due: {rem.due_date} {rem.due_time}
                          </span>
                          <span className="font-mono">{rem.reminder_code}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Inline Single Lead Details Profile Card */}
              {msg.response?.data?.lead && (msg.response?.intent === "GET_LEAD_DETAILS" || msg.response?.intent === "GET_LEAD_STATUS") && (
                <div className="mt-3 rounded-xl border border-[#C6E6DC] bg-[#FAFDFB] p-3.5 text-xs space-y-2 border-t">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-bold text-[#192B25] flex items-center gap-1.5">
                        <User className="h-4 w-4 text-[#13856A]" />
                        <span>{msg.response.data.lead.customer_name}</span>
                        <span className="text-[10px] font-normal text-[#68766F] bg-[#E8EFEA] px-1.5 py-0.5 rounded">
                          {msg.response.data.lead.lead_code}
                        </span>
                      </p>
                      <p className="text-[11px] text-[#68766F]">
                        {msg.response.data.lead.preferred_locality} • {msg.response.data.lead.configuration}
                      </p>
                    </div>
                    <Badge tone="emerald">{msg.response.data.lead.status}</Badge>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 py-1.5 border-y border-[#E5EAE6]">
                    <div>
                      <span className="text-[10px] text-[#68766F] block">Budget</span>
                      <span className="font-semibold text-[#08634F]">
                        {msg.response.data.lead.max_budget ? formatINR(msg.response.data.lead.max_budget) : "Flexible"}
                      </span>
                    </div>
                    <div>
                      <span className="text-[10px] text-[#68766F] block">Priority</span>
                      <span className="font-semibold text-[#192B25]">
                        {msg.response.data.lead.priority || "Medium"}
                      </span>
                    </div>
                    <div>
                      <span className="text-[10px] text-[#68766F] block">Consultant</span>
                      <span className="font-semibold text-[#192B25]">
                        {msg.response.data.lead.assigned_agent}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() =>
                        setCallModalData({
                          open: true,
                          leadId: msg.response!.data.lead.id,
                          customerName: msg.response!.data.lead.customer_name,
                          phone: msg.response!.data.lead.phone,
                          script: `Hello ${msg.response!.data.lead.customer_name}, this is regarding your ${msg.response!.data.lead.configuration} requirement.`,
                        })
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-[#13856A] px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-[#08634F] cursor-pointer"
                    >
                      <Phone className="h-3 w-3" />
                      Call Customer
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void submitCommand(`${msg.response!.data.lead.customer_name} ke liye matching properties dikhao.`)
                      }
                      className="inline-flex items-center gap-1 rounded-lg border border-[#C6E6DC] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#08634F] hover:bg-[#EAF4F0] cursor-pointer"
                    >
                      <Building2 className="h-3 w-3" />
                      Match Properties
                    </button>
                    <button
                      type="button"
                      onClick={() => navigate("/leads")}
                      className="inline-flex items-center gap-1 rounded-lg border border-[#E5EAE6] bg-white px-2 py-1 text-[11px] font-medium text-[#68766F] hover:text-[#192B25] cursor-pointer"
                    >
                      <ExternalLink className="h-3 w-3" />
                      View in Leads
                    </button>
                  </div>
                </div>
              )}

              {/* Inline Stale / Uncontacted Leads */}
              {msg.response?.intent === "STALE_LEADS" && Array.isArray(msg.response.data?.leads) && msg.response.data.leads.length > 0 && (
                <div className="mt-3 space-y-1.5 border-t border-[#E5EAE6] pt-3 text-xs">
                  {msg.response.data.leads.slice(0, 5).map((l: any) => (
                    <div key={l.id} className="flex items-center justify-between rounded-lg bg-[#F7F8F5] px-2.5 py-1.5">
                      <span className="font-semibold text-[#192B25]">
                        {l.customer_name} ({l.lead_code})
                      </span>
                      <span className="text-[#68766F]">
                        {l.preferred_locality} • {l.status} • {l.assigned_agent}
                      </span>
                    </div>
                  ))}
                </div>
              )}

              {/* Inline Appointment Confirmation Badge */}
              {msg.response?.data?.appointment && (
                <div className="mt-3 flex items-center gap-2 rounded-xl border border-[#BDE6D4] bg-[#E6F6EF] p-3 text-xs text-[#1A7454]">
                  <CalendarDays className="h-4 w-4 shrink-0" />
                  <span>
                    Booked {msg.response.data.appointment.appointment_code}: {msg.response.data.appointment.appointment_date} at{" "}
                    {formatTime12h(msg.response.data.appointment.start_time)} IST
                    {msg.response.data.appointment.property_title ? ` (${msg.response.data.appointment.property_title})` : ""}
                  </span>
                </div>
              )}

              {/* Inline Call Simulator Quick Re-open */}
              {msg.response?.data?.open_call_simulator && msg.response.data.call_context && (
                <div className="mt-3">
                  <Button
                    size="sm"
                    onClick={() =>
                      setCallModalData({
                        open: true,
                        leadId: msg.response!.data.call_context.lead_id,
                        customerName: msg.response!.data.call_context.customer_name,
                        phone: msg.response!.data.call_context.phone,
                        script: msg.response!.data.call_context.script,
                      })
                    }
                  >
                    <PhoneCall className="h-3.5 w-3.5" /> Open Calling Simulator
                  </Button>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <CallSimulatorModal
        open={callModalData.open}
        onClose={() => setCallModalData((prev) => ({ ...prev, open: false }))}
        leadId={callModalData.leadId}
        customerName={callModalData.customerName}
        phone={callModalData.phone}
        scriptText={callModalData.script}
        onCompleted={() => queryClient.invalidateQueries()}
      />
    </div>
  );
}
