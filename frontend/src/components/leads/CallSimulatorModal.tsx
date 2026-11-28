import React, { useEffect, useState } from "react";
import { Phone, PhoneCall, PhoneOff, CheckCircle2, AlertCircle } from "lucide-react";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { Badge, Button, Modal } from "../ui/primitives";

const OUTCOMES = [
  "Interested",
  "Site visit requested",
  "Call back later",
  "Not interested",
  "No response",
];

export function CallSimulatorModal({
  open,
  onClose,
  leadId,
  customerName,
  phone,
  scriptText,
  onCompleted,
}: {
  open: boolean;
  onClose: () => void;
  leadId: number | null;
  customerName: string;
  phone?: string | null;
  scriptText?: string;
  onCompleted?: (result: any) => void;
}) {
  const { notify } = useToast();
  const [callStatus, setCallStatus] = useState<"ready" | "ringing" | "connected" | "ended">("ready");
  const [seconds, setSeconds] = useState(0);
  const [outcome, setOutcome] = useState("Site visit requested");
  const [notes, setNotes] = useState("");
  const [nextFollowUp, setNextFollowUp] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) {
      setCallStatus("ready");
      setSeconds(0);
      setNotes("");
      setNextFollowUp("");
      return;
    }
    setCallStatus("ringing");
    const ringTimer = window.setTimeout(() => {
      setCallStatus("connected");
    }, 1800);
    return () => window.clearTimeout(ringTimer);
  }, [open]);

  useEffect(() => {
    if (callStatus !== "connected") return;
    const interval = window.setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => window.clearInterval(interval);
  }, [callStatus]);

  const formatTimer = (sec: number) => {
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  };

  const handleSaveOutcome = async () => {
    if (!leadId) return;
    setSaving(true);
    try {
      const res = await api.simulateCall({
        lead_id: leadId,
        outcome,
        duration_seconds: Math.max(seconds, 15),
        notes: notes.trim() || undefined,
        next_follow_up_date: nextFollowUp || undefined,
        script_topic: "Site visit & requirement check",
      });
      notify("Simulated Call Logged", "success", `Outcome "${outcome}" saved to ${customerName}'s timeline.`);
      onCompleted?.(res);
      onClose();
    } catch (err: any) {
      notify("Call Log Failed", "error", err?.message || "Could not log simulated call");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Customer Calling Simulator"
      subtitle="Interactive call workflow — no real telephone network call is placed"
      maxWidth="max-w-lg"
    >
      <div className="space-y-3">
        {/* Explicit Demo Banner */}
        <div className="flex items-center gap-2 rounded-xl border border-[#F6DFB1] bg-[#FDF5E6] px-3 py-2 text-xs font-semibold text-[#9A6315]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>DEMO SIMULATION — NO REAL CALL PLACED</span>
        </div>

        {/* Caller Card */}
        <div className="flex items-center justify-between rounded-2xl border border-[#E5EAE6] bg-[#F7F8F5] p-3">
          <div className="flex items-center gap-3">
            <div
              className={`flex h-10 w-10 items-center justify-center rounded-full ${
                callStatus === "ringing"
                  ? "bg-[#FDF5E6] text-[#E8A23B] animate-pulse"
                  : callStatus === "connected"
                  ? "bg-[#E7F4F0] text-[#13856A]"
                  : "bg-[#E9EEEB] text-[#68766F]"
              }`}
            >
              {callStatus === "connected" ? <PhoneCall className="h-5 w-5" /> : <Phone className="h-5 w-5" />}
            </div>
            <div>
              <p className="text-sm font-semibold text-[#192B25]">{customerName}</p>
              <p className="text-xs text-[#68766F]">{phone || "+91-98610-DEMO (Fictional)"}</p>
            </div>
          </div>

          <div className="text-right">
            <Badge
              tone={
                callStatus === "ringing"
                  ? "warning"
                  : callStatus === "connected"
                  ? "success"
                  : "neutral"
              }
            >
              {callStatus === "ringing"
                ? "Simulated Ringing..."
                : callStatus === "connected"
                ? "Simulated Call Active"
                : "Call Ended"}
            </Badge>
            <p className="mt-1 font-mono text-xs font-semibold text-[#192B25]">{formatTimer(seconds)}</p>
          </div>
        </div>

        {/* Conversation Script */}
        <div className="rounded-xl border border-[#E5EAE6] bg-white p-3">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68766F]">Suggested Conversation Script</p>
          <p className="mt-1 text-xs sm:text-sm text-[#192B25] leading-relaxed">
            {scriptText ||
              `Namaste ${customerName} ji, main Aarav bol raha hoon Odisha Homes se. Aapke property requirement aur Saturday site visit ke baare mein baat karni thi. Kya 11:00 AM ya 3:00 PM aapke liye convenient rahega?`}
          </p>
        </div>

        {/* Controls */}
        <div className="flex items-center justify-between gap-2">
          {callStatus !== "ended" ? (
            <Button variant="danger" size="sm" onClick={() => setCallStatus("ended")}>
              <PhoneOff className="h-4 w-4" /> End Simulated Call
            </Button>
          ) : (
            <span className="text-xs text-[#68766F]">Select call outcome below to update CRM</span>
          )}
        </div>

        {/* Outcome Selection */}
        <div className="space-y-2">
          <label className="block text-xs font-semibold text-[#192B25]">Call Outcome</label>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {OUTCOMES.map((opt) => (
              <button
                key={opt}
                type="button"
                onClick={() => setOutcome(opt)}
                className={`rounded-xl border px-3 py-2 text-xs font-medium text-left transition-colors ${
                  outcome === opt
                    ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F]"
                    : "border-[#E5EAE6] bg-white text-[#495750] hover:bg-[#F7F8F5]"
                }`}
              >
                {opt}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label htmlFor="sim-followup-date" className="block text-xs font-semibold text-[#192B25] mb-1">
              Next Follow-up Date (Optional)
            </label>
            <input
              id="sim-followup-date"
              type="date"
              value={nextFollowUp}
              onChange={(e) => setNextFollowUp(e.target.value)}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="sim-call-notes" className="block text-xs font-semibold text-[#192B25] mb-1">
              Call Notes
            </label>
            <input
              id="sim-call-notes"
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Wants Saturday 11 AM visit in Patia"
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex justify-end gap-2 pt-2 border-t border-[#E5EAE6]">
          <Button variant="outline" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button onClick={handleSaveOutcome} disabled={saving}>
            <CheckCircle2 className="h-4 w-4" />
            {saving ? "Saving..." : "Save Call Outcome"}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
