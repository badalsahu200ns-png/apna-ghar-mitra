import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, CheckCircle2, Clock, MapPin, Plus, XCircle } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatDateReadable, formatTime12h } from "../utils/format";
import { Badge, Button, Card, EmptyState, Modal, Skeleton } from "../components/ui/primitives";

const APPT_TYPES = ["Property Site Visit", "Customer Meeting", "Builder Meeting", "Property Consultation"];

export function AppointmentsPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [viewMode, setViewMode] = useState<"upcoming" | "completed" | "cancelled" | "monthly">("upcoming");
  const [modalOpen, setModalOpen] = useState(false);

  const todayIso = new Date().toISOString().slice(0, 10);
  const [selectedDate, setSelectedDate] = useState(todayIso);
  const [leadId, setLeadId] = useState("");
  const [propertyId, setPropertyId] = useState("");
  const [startTime, setStartTime] = useState("11:00");
  const [apptType, setApptType] = useState("Property Site Visit");
  const [location, setLocation] = useState("Patia, Bhubaneswar");
  const [notes, setNotes] = useState("");

  const { data: appointments = [], isLoading } = useQuery({
    queryKey: ["appointments"],
    queryFn: () => api.listAppointments(),
  });

  const { data: leads = [] } = useQuery({
    queryKey: ["leads-all-short"],
    queryFn: () => api.listLeads(),
  });

  const { data: properties = [] } = useQuery({
    queryKey: ["properties-all-short"],
    queryFn: () => api.listProperties({ availability: "Available" }),
  });

  const { data: slotsData } = useQuery({
    queryKey: ["available-slots", selectedDate],
    queryFn: () => api.getAvailableSlots(selectedDate),
    enabled: modalOpen && Boolean(selectedDate),
  });

  const filtered = appointments.filter((a) => {
    if (viewMode === "upcoming") return a.status === "Scheduled";
    if (viewMode === "completed") return a.status === "Completed";
    if (viewMode === "cancelled") return a.status === "Cancelled";
    return true;
  });

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!leadId) {
      notify("Select a Lead", "warning", "Please choose a customer lead.");
      return;
    }
    try {
      await api.createAppointment({
        lead_id: Number(leadId),
        property_id: propertyId ? Number(propertyId) : null,
        appointment_date: selectedDate,
        start_time: startTime,
        meeting_location: location,
        appointment_type: apptType,
        notes: notes || undefined,
      });
      notify("Appointment Confirmed", "success", `Booked on ${selectedDate} at ${formatTime12h(startTime)} IST.`);
      setModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ["appointments"] });
      queryClient.invalidateQueries({ queryKey: ["available-slots"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Booking Conflict / Error", "error", err?.message);
    }
  };

  const handleStatusChange = async (id: number, status: string) => {
    try {
      await api.updateAppointment(id, { status });
      notify("Appointment Updated", "success", `Marked as ${status}.`);
      queryClient.invalidateQueries({ queryKey: ["appointments"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  return (
    <div className="space-y-5">
      <Card className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {[
            { id: "upcoming", label: "Upcoming" },
            { id: "completed", label: "Completed" },
            { id: "cancelled", label: "Cancelled" },
            { id: "monthly", label: "All / Calendar View" },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setViewMode(tab.id as any)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors ${
                viewMode === tab.id
                  ? "bg-[#13856A] text-white"
                  : "bg-[#F7F8F5] text-[#495750] hover:bg-[#E7F4F0]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" /> Schedule Visit
        </Button>
      </Card>

      {isLoading ? (
        <Skeleton className="h-64" />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<CalendarDays className="h-6 w-6" />}
          title="No appointments in this view"
          description="Schedule a site visit or customer consultation using free Asia/Kolkata slots."
          action={<Button onClick={() => setModalOpen(true)}>Book Appointment</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((appt) => (
            <Card key={appt.id} className="p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-medium text-[#68766F]">{appt.appointment_code}</span>
                  <h3 className="text-sm font-bold text-[#192B25]">{appt.customer_name}</h3>
                  <p className="text-xs text-[#68766F]">{appt.appointment_type}</p>
                </div>
                <Badge
                  tone={
                    appt.status === "Scheduled"
                      ? "emerald"
                      : appt.status === "Completed"
                      ? "success"
                      : "danger"
                  }
                >
                  {appt.status}
                </Badge>
              </div>

              <div className="rounded-xl bg-[#F7F8F5] p-3 text-xs space-y-1.5">
                <p className="flex items-center gap-1.5 font-medium text-[#192B25]">
                  <Clock className="h-3.5 w-3.5 text-[#13856A]" />
                  {formatDateReadable(appt.appointment_date)} • {formatTime12h(appt.start_time)} – {formatTime12h(appt.end_time)} IST
                </p>
                <p className="flex items-center gap-1.5 text-[#495750]">
                  <MapPin className="h-3.5 w-3.5 text-[#13856A]" />
                  {appt.property_title ? `${appt.property_title} (${appt.meeting_location})` : appt.meeting_location}
                </p>
                {appt.notes && <p className="text-[#68766F]">{appt.notes}</p>}
              </div>

              {appt.status === "Scheduled" && (
                <div className="flex justify-end gap-2 pt-1">
                  <Button variant="outline" size="sm" onClick={() => void handleStatusChange(appt.id, "Cancelled")}>
                    <XCircle className="h-3.5 w-3.5 text-[#D9534F]" /> Cancel
                  </Button>
                  <Button size="sm" onClick={() => void handleStatusChange(appt.id, "Completed")}>
                    <CheckCircle2 className="h-3.5 w-3.5" /> Mark Completed
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      {/* Schedule Appointment Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Schedule Appointment / Site Visit"
        subtitle="Real-time conflict checking in Asia/Kolkata timezone"
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleBook} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Customer Lead *</label>
              <select
                required
                value={leadId}
                onChange={(e) => setLeadId(e.target.value)}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                <option value="">Select customer...</option>
                {leads.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.customer_name} ({l.lead_code})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Property (Optional)</label>
              <select
                value={propertyId}
                onChange={(e) => {
                  setPropertyId(e.target.value);
                  const found = properties.find((p) => String(p.id) === e.target.value);
                  if (found) setLocation(found.full_address);
                }}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                <option value="">Select property...</option>
                {properties.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title} ({p.location})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Date *</label>
              <input
                type="date"
                required
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Appointment Type</label>
              <select
                value={apptType}
                onChange={(e) => setApptType(e.target.value)}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {APPT_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Available Slots Picker */}
          <div>
            <p className="text-xs font-semibold mb-1.5">Available Slots on {formatDateReadable(selectedDate)} (IST)</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {(slotsData?.slots || []).map((slot) => (
                <button
                  key={slot.start_time}
                  type="button"
                  disabled={!slot.is_available}
                  onClick={() => setStartTime(slot.start_time)}
                  className={`rounded-xl border px-3 py-2 text-xs font-medium text-left ${
                    !slot.is_available
                      ? "bg-[#F2F4F2] text-[#9BA9A2] line-through cursor-not-allowed"
                      : startTime === slot.start_time
                      ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F] font-semibold"
                      : "bg-white hover:border-[#13856A]"
                  }`}
                >
                  {formatTime12h(slot.start_time)}
                  {!slot.is_available && " (Booked)"}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Meeting Location *</label>
            <input
              required
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Notes</label>
            <input
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Carry floor plan and cost sheet"
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-[#E5EAE6]">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Confirm Booking</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
