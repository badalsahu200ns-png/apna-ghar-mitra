import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus, CheckCircle2, Clock, Plus, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatDateReadable, formatTime12h } from "../utils/format";
import { Badge, Button, Card, ConfirmDialog, EmptyState, Modal, Skeleton } from "../components/ui/primitives";
import type { Reminder } from "../types";

export function FollowupsPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [bucket, setBucket] = useState<"all" | "overdue" | "today" | "upcoming" | "completed">("all");
  const [priorityFilter, setPriorityFilter] = useState("All");
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Reminder | null>(null);

  const todayIso = new Date().toISOString().slice(0, 10);
  const [formState, setFormState] = useState({
    lead_id: "",
    title: "",
    description: "",
    due_date: todayIso,
    due_time: "11:00",
    priority: "High",
  });

  const { data: reminders = [], isLoading } = useQuery({
    queryKey: ["reminders", bucket, priorityFilter],
    queryFn: () => {
      const p: Record<string, string> = {};
      if (bucket !== "all") p.bucket = bucket;
      if (priorityFilter !== "All") p.priority = priorityFilter;
      return api.listReminders(p);
    },
  });

  const { data: leads = [] } = useQuery({
    queryKey: ["leads-for-reminders"],
    queryFn: () => api.listLeads(),
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const selectedLead = leads.find((l) => String(l.id) === formState.lead_id);
      await api.createReminder({
        lead_id: formState.lead_id ? Number(formState.lead_id) : null,
        customer_name: selectedLead?.customer_name || undefined,
        title: formState.title,
        description: formState.description || undefined,
        due_date: formState.due_date,
        due_time: formState.due_time,
        priority: formState.priority,
      });
      notify("Reminder Created", "success", "Follow-up persisted in database.");
      setCreateOpen(false);
      setFormState({ lead_id: "", title: "", description: "", due_date: todayIso, due_time: "11:00", priority: "High" });
      queryClient.invalidateQueries({ queryKey: ["reminders"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
    } catch (err: any) {
      notify("Create Failed", "error", err?.message);
    }
  };

  const handleComplete = async (r: Reminder) => {
    try {
      await api.updateReminder(r.id, { status: "Completed" });
      notify("Follow-up Completed", "success", r.title);
      queryClient.invalidateQueries({ queryKey: ["reminders"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Error", "error", err?.message);
    }
  };

  const handlePostponeOneDay = async (r: Reminder) => {
    const dt = new Date(`${r.due_date}T00:00:00`);
    dt.setDate(dt.getDate() + 1);
    const nextDate = dt.toISOString().slice(0, 10);
    try {
      await api.updateReminder(r.id, { due_date: nextDate, status: "Pending" });
      notify("Postponed", "info", `Moved to ${formatDateReadable(nextDate)}.`);
      queryClient.invalidateQueries({ queryKey: ["reminders"] });
    } catch (err: any) {
      notify("Error", "error", err?.message);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteReminder(deleteTarget.id);
      notify("Reminder Deleted", "info");
      setDeleteTarget(null);
      queryClient.invalidateQueries({ queryKey: ["reminders"] });
    } catch (err: any) {
      notify("Delete Failed", "error", err?.message);
    }
  };

  return (
    <div className="space-y-5">
      <Card className="p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: "all", label: "All" },
            { id: "overdue", label: "Overdue" },
            { id: "today", label: "Today" },
            { id: "upcoming", label: "Upcoming" },
            { id: "completed", label: "Completed" },
          ].map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => setBucket(b.id as any)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
                bucket === b.id ? "bg-[#13856A] text-white" : "bg-[#F7F8F5] text-[#495750] hover:bg-[#E7F4F0]"
              }`}
            >
              {b.label}
            </button>
          ))}

          <select
            aria-label="Filter by priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
          >
            <option value="All">All Priorities</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>

        <Button onClick={() => setCreateOpen(true)}>
          <Plus className="h-4 w-4" /> New Reminder
        </Button>
      </Card>

      {isLoading ? (
        <Skeleton className="h-64" />
      ) : reminders.length === 0 ? (
        <EmptyState
          icon={<Clock className="h-6 w-6" />}
          title="No follow-ups in this bucket"
          description="Create a follow-up reminder manually or tell Mitra 'Kal Rahul ko follow-up yaad dilana'."
          action={<Button onClick={() => setCreateOpen(true)}>Create Reminder</Button>}
        />
      ) : (
        <div className="space-y-3">
          {reminders.map((r) => {
            const isOverdue = r.status === "Pending" && r.due_date < todayIso;
            return (
              <Card key={r.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-mono text-[#68766F]">{r.reminder_code}</span>
                    <h3 className="text-sm font-semibold text-[#192B25]">{r.title}</h3>
                    <Badge tone={r.priority === "High" ? "danger" : r.priority === "Medium" ? "warning" : "neutral"}>
                      {r.priority}
                    </Badge>
                    {isOverdue && <Badge tone="danger">Overdue</Badge>}
                    {r.status === "Completed" && <Badge tone="success">Completed</Badge>}
                  </div>
                  <p className="text-xs text-[#68766F]">
                    Customer: <strong>{r.customer_name || "General"}</strong> • Due {formatDateReadable(r.due_date)} at{" "}
                    {formatTime12h(r.due_time)} IST
                  </p>
                  {r.description && <p className="text-xs text-[#495750]">{r.description}</p>}
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  {r.status !== "Completed" && (
                    <>
                      <Button size="sm" variant="secondary" onClick={() => void handleComplete(r)}>
                        <CheckCircle2 className="h-3.5 w-3.5" /> Complete
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => void handlePostponeOneDay(r)}>
                        <CalendarPlus className="h-3.5 w-3.5" /> +1 Day
                      </Button>
                    </>
                  )}
                  <Button size="sm" variant="ghost" onClick={() => setDeleteTarget(r)} title="Delete reminder">
                    <Trash2 className="h-4 w-4 text-[#D9534F]" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Follow-up Reminder"
        subtitle="Asia/Kolkata timezone • Triggers in-app dashboard alerts"
      >
        <form onSubmit={handleCreate} className="space-y-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Associate with Lead (Optional)</label>
            <select
              value={formState.lead_id}
              onChange={(e) => setFormState({ ...formState, lead_id: e.target.value })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
            >
              <option value="">General Reminder</option>
              {leads.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.customer_name} ({l.lead_code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Reminder Title *</label>
            <input
              required
              value={formState.title}
              onChange={(e) => setFormState({ ...formState, title: e.target.value })}
              placeholder="e.g. Call Rahul for site visit confirmation"
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Due Date *</label>
              <input
                type="date"
                required
                value={formState.due_date}
                onChange={(e) => setFormState({ ...formState, due_date: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Due Time *</label>
              <input
                type="time"
                required
                value={formState.due_time}
                onChange={(e) => setFormState({ ...formState, due_time: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Priority</label>
              <select
                value={formState.priority}
                onChange={(e) => setFormState({ ...formState, priority: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold mb-1">Notes</label>
            <textarea
              rows={2}
              value={formState.description}
              onChange={(e) => setFormState({ ...formState, description: e.target.value })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Reminder</Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        title="Delete Reminder"
        message={`Delete reminder "${deleteTarget?.title}"?`}
        confirmLabel="Delete"
        danger
      />
    </div>
  );
}
