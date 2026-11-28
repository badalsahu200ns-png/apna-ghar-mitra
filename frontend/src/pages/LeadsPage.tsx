import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Building2,
  Edit3,
  Eye,
  PhoneCall,
  Plus,
  Search,
  Trash2,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatDateReadable, formatINR } from "../utils/format";
import { Badge, Button, Card, ConfirmDialog, EmptyState, Modal, Skeleton } from "../components/ui/primitives";
import { CallSimulatorModal } from "../components/leads/CallSimulatorModal";
import type { Lead, PropertyMatchResponse } from "../types";

const LEAD_STAGES = [
  "New",
  "Contacted",
  "Qualified",
  "Property Matched",
  "Site Visit Scheduled",
  "Negotiation",
  "Converted",
  "Lost",
];

const LOCALITIES = [
  "Patia",
  "Khandagiri",
  "Chandrasekharpur",
  "Nayapalli",
  "Saheed Nagar",
  "Tamando",
  "Hanspal",
  "Sundarpada",
  "Raghunathpur",
];

const leadSchema = z.object({
  customer_name: z.string().min(2, "Customer name must be at least 2 characters"),
  phone: z.string().optional(),
  email: z.string().optional(),
  preferred_language: z.string().default("Hinglish"),
  preferred_locality: z.string().min(2, "Locality is required"),
  property_type: z.string().default("Apartment"),
  configuration: z.string().min(2, "Configuration is required"),
  min_budget: z.coerce.number().min(0).optional(),
  max_budget: z.coerce.number().min(1000, "Enter a valid budget in INR"),
  transaction_type: z.string().default("Buy"),
  purpose: z.string().default("Self-Use"),
  lead_source: z.string().default("Direct"),
  status: z.string().default("New"),
  priority: z.string().default("Medium"),
  assigned_agent: z.string().default("Aarav Mohanty"),
  deal_value: z.coerce.number().min(0).optional(),
  notes: z.string().optional(),
});

type LeadFormValues = z.infer<typeof leadSchema>;

export function LeadsPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [localityFilter, setLocalityFilter] = useState("All");
  const [maxBudgetFilter, setMaxBudgetFilter] = useState("");
  const [sortBy, setSortBy] = useState("created_desc");

  const [formOpen, setFormOpen] = useState(false);
  const [editingLead, setEditingLead] = useState<Lead | null>(null);
  const [detailLeadId, setDetailLeadId] = useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Lead | null>(null);
  const [matchModal, setMatchModal] = useState<{ open: boolean; result: PropertyMatchResponse | null }>({
    open: false,
    result: null,
  });
  const [callTarget, setCallTarget] = useState<Lead | null>(null);
  const [noteInput, setNoteInput] = useState("");

  const { data: leads = [], isLoading } = useQuery({
    queryKey: ["leads", search, statusFilter, localityFilter, maxBudgetFilter, sortBy],
    queryFn: () => {
      const params: Record<string, string> = { sort_by: sortBy };
      if (search) params.search = search;
      if (statusFilter !== "All") params.status = statusFilter;
      if (localityFilter !== "All") params.locality = localityFilter;
      if (maxBudgetFilter) params.max_budget = maxBudgetFilter;
      return api.listLeads(params);
    },
  });

  const { data: detailLead } = useQuery({
    queryKey: ["lead-detail", detailLeadId],
    queryFn: () => api.getLead(detailLeadId!),
    enabled: detailLeadId !== null,
  });

  const { data: consultants = [] } = useQuery({
    queryKey: ["consultants-list"],
    queryFn: api.listConsultants,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<LeadFormValues>({
    resolver: zodResolver(leadSchema),
    defaultValues: {
      preferred_language: "Hinglish",
      property_type: "Apartment",
      configuration: "2BHK",
      transaction_type: "Buy",
      purpose: "Self-Use",
      lead_source: "Direct",
      status: "New",
      priority: "Medium",
      assigned_agent: "Aarav Mohanty",
    },
  });

  const openCreate = () => {
    setEditingLead(null);
    reset({
      customer_name: "",
      phone: "",
      email: "",
      preferred_language: "Hinglish",
      preferred_locality: "Patia",
      property_type: "Apartment",
      configuration: "2BHK",
      min_budget: 5000000,
      max_budget: 6500000,
      transaction_type: "Buy",
      purpose: "Self-Use",
      lead_source: "Direct",
      status: "New",
      priority: "Medium",
      assigned_agent: "Aarav Mohanty",
      notes: "",
    });
    setFormOpen(true);
  };

  const openEdit = (lead: Lead) => {
    setEditingLead(lead);
    reset({
      customer_name: lead.customer_name,
      phone: lead.phone || "",
      email: lead.email || "",
      preferred_language: lead.preferred_language,
      preferred_locality: lead.preferred_locality || "Patia",
      property_type: lead.property_type,
      configuration: lead.configuration || "2BHK",
      min_budget: lead.min_budget || undefined,
      max_budget: lead.max_budget || 6500000,
      transaction_type: lead.transaction_type,
      purpose: lead.purpose,
      lead_source: lead.lead_source,
      status: lead.status,
      priority: lead.priority,
      assigned_agent: lead.assigned_agent || "Aarav Mohanty",
      deal_value: lead.deal_value || undefined,
      notes: lead.notes || "",
    });
    setFormOpen(true);
  };

  const onSubmit = async (values: LeadFormValues) => {
    try {
      if (editingLead) {
        await api.updateLead(editingLead.id, values);
        notify("Lead Updated", "success", `${values.customer_name} updated in CRM.`);
      } else {
        await api.createLead(values);
        notify("Lead Created", "success", `${values.customer_name} added to CRM.`);
      }
      setFormOpen(false);
      queryClient.invalidateQueries({ queryKey: ["leads"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Save Failed", "error", err?.message || "Could not save lead");
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.deleteLead(deleteTarget.id);
      notify("Lead Deleted", "info", `${deleteTarget.customer_name} removed.`);
      setDeleteTarget(null);
      if (detailLeadId === deleteTarget.id) setDetailLeadId(null);
      queryClient.invalidateQueries({ queryKey: ["leads"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Delete Failed", "error", err?.message);
    }
  };

  const handleRunMatch = async (lead: Lead) => {
    try {
      const res = await api.matchProperties({ lead_id: lead.id });
      setMatchModal({ open: true, result: res });
    } catch (err: any) {
      notify("Matching Error", "error", err?.message);
    }
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detailLeadId || !noteInput.trim()) return;
    try {
      await api.addLeadInteraction(detailLeadId, {
        interaction_type: "Note",
        summary: noteInput.trim(),
      });
      setNoteInput("");
      queryClient.invalidateQueries({ queryKey: ["lead-detail", detailLeadId] });
      notify("Note Added", "success");
    } catch (err: any) {
      notify("Error", "error", err?.message);
    }
  };

  const priorityTone = (p: string) => (p === "High" ? "danger" : p === "Medium" ? "warning" : "neutral");

  return (
    <div className="space-y-5">
      {/* Header Actions & Filters */}
      <Card className="p-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div className="flex flex-1 flex-wrap items-center gap-2.5">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="h-4 w-4 text-[#68766F] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search leads by name, code, locality..."
                aria-label="Search leads"
                className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] pl-9 pr-3 py-2 text-sm"
              />
            </div>

            <select
              aria-label="Filter by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Stages</option>
              {LEAD_STAGES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by locality"
              value={localityFilter}
              onChange={(e) => setLocalityFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="All">All Localities</option>
              {LOCALITIES.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by max budget"
              value={maxBudgetFilter}
              onChange={(e) => setMaxBudgetFilter(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="">Any Budget</option>
              <option value="5000000">Up to ₹50 Lakh</option>
              <option value="6500000">Up to ₹65 Lakh</option>
              <option value="10000000">Up to ₹1 Cr</option>
            </select>

            <select
              aria-label="Sort leads"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-medium"
            >
              <option value="created_desc">Newest First</option>
              <option value="created_asc">Oldest First</option>
              <option value="budget_desc">Highest Budget</option>
              <option value="name_asc">Name A–Z</option>
            </select>
          </div>

          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" /> Add Lead
          </Button>
        </div>
      </Card>

      {/* Leads List */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-20" />
          ))}
        </div>
      ) : leads.length === 0 ? (
        <EmptyState
          icon={<Users className="h-6 w-6" />}
          title="No leads match your filters"
          description="Try clearing search filters or add a new buyer lead manually or via voice."
          action={<Button onClick={openCreate}>Add First Lead</Button>}
        />
      ) : (
        <Card className="overflow-hidden">
          {/* Mobile & Tablet Card View (no horizontal table overflow) */}
          <div className="md:hidden divide-y divide-[#E5EAE6]">
            {leads.map((lead) => (
              <div key={lead.id} className="p-4 space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold text-sm text-[#192B25]">{lead.customer_name}</p>
                    <p className="text-xs text-[#68766F]">
                      {lead.lead_code} • {lead.preferred_locality || "Bhubaneswar"} • {lead.configuration || "Any"}
                    </p>
                  </div>
                  <span className="text-sm font-bold text-[#08634F]">{formatINR(lead.max_budget)}</span>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge tone="emerald">{lead.status}</Badge>
                  <Badge tone={priorityTone(lead.priority)}>{lead.priority}</Badge>
                </div>
                <div className="flex items-center justify-end gap-1 pt-1">
                  <Button variant="ghost" size="sm" onClick={() => void handleRunMatch(lead)} title="Match Properties">
                    <Building2 className="h-4 w-4 text-[#13856A]" />
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setCallTarget(lead)} title="Simulate Call">
                    <PhoneCall className="h-4 w-4 text-[#13856A]" />
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setDetailLeadId(lead.id)} title="View Details">
                    <Eye className="h-4 w-4" />
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => openEdit(lead)} title="Edit Lead">
                    <Edit3 className="h-4 w-4" />
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setDeleteTarget(lead)} title="Delete Lead">
                    <Trash2 className="h-4 w-4 text-[#D9534F]" />
                  </Button>
                </div>
              </div>
            ))}
          </div>

          {/* Desktop Table View */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#E5EAE6] bg-[#FAFBF9] text-xs font-semibold text-[#68766F]">
                <tr>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3">Requirement</th>
                  <th className="px-4 py-3">Max Budget</th>
                  <th className="px-4 py-3">Stage</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Next Follow-up</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAE6]">
                {leads.map((lead) => (
                  <tr key={lead.id} className="hover:bg-[#FAFBF9]">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-[#192B25]">{lead.customer_name}</p>
                      <p className="text-xs text-[#68766F]">
                        {lead.lead_code} • {lead.preferred_language}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="text-[#192B25] font-medium">
                        {lead.configuration || "Any"} • {lead.property_type}
                      </p>
                      <p className="text-xs text-[#68766F]">{lead.preferred_locality || "Bhubaneswar"}</p>
                    </td>
                    <td className="px-4 py-3 font-semibold text-[#08634F]">{formatINR(lead.max_budget)}</td>
                    <td className="px-4 py-3">
                      <Badge tone="emerald">{lead.status}</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={priorityTone(lead.priority)}>{lead.priority}</Badge>
                    </td>
                    <td className="px-4 py-3 text-xs text-[#68766F]">
                      {formatDateReadable(lead.next_follow_up_date)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <Button variant="ghost" size="sm" onClick={() => void handleRunMatch(lead)} title="Match Properties">
                          <Building2 className="h-4 w-4 text-[#13856A]" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => setCallTarget(lead)} title="Simulate Call">
                          <PhoneCall className="h-4 w-4 text-[#13856A]" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => setDetailLeadId(lead.id)} title="View Details">
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => openEdit(lead)} title="Edit Lead">
                          <Edit3 className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => setDeleteTarget(lead)} title="Delete Lead">
                          <Trash2 className="h-4 w-4 text-[#D9534F]" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Add / Edit Lead Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingLead ? `Edit Lead — ${editingLead.customer_name}` : "Add New Customer Lead"}
        subtitle="All records are persisted in SQLite"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="lead-name" className="block text-xs font-semibold mb-1">
                Customer Name *
              </label>
              <input
                id="lead-name"
                {...register("customer_name")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
              {errors.customer_name && <p className="text-xs text-[#D9534F] mt-1">{errors.customer_name.message}</p>}
            </div>
            <div>
              <label htmlFor="lead-phone" className="block text-xs font-semibold mb-1">
                Phone Number
              </label>
              <input
                id="lead-phone"
                {...register("phone")}
                placeholder="+91-98610-XXXXX"
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="lead-locality" className="block text-xs font-semibold mb-1">
                Preferred Locality *
              </label>
              <select
                id="lead-locality"
                {...register("preferred_locality")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {LOCALITIES.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="lead-config" className="block text-xs font-semibold mb-1">
                Configuration *
              </label>
              <select
                id="lead-config"
                {...register("configuration")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {["1BHK", "2BHK", "3BHK", "4BHK", "Plot", "Commercial"].map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="lead-max-budget" className="block text-xs font-semibold mb-1">
                Maximum Budget (INR) *
              </label>
              <input
                id="lead-max-budget"
                type="number"
                {...register("max_budget")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
              {errors.max_budget && <p className="text-xs text-[#D9534F] mt-1">{errors.max_budget.message}</p>}
            </div>
            <div>
              <label htmlFor="lead-status" className="block text-xs font-semibold mb-1">
                Lead Stage
              </label>
              <select
                id="lead-status"
                {...register("status")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {LEAD_STAGES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="lead-priority" className="block text-xs font-semibold mb-1">
                Priority
              </label>
              <select
                id="lead-priority"
                {...register("priority")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {["High", "Medium", "Low"].map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="lead-language" className="block text-xs font-semibold mb-1">
                Preferred Language
              </label>
              <select
                id="lead-language"
                {...register("preferred_language")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {["Hinglish", "Hindi", "English", "Odia", "Bengali", "Marathi", "Tamil"].map((lang) => (
                  <option key={lang} value={lang}>
                    {lang}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="lead-consultant" className="block text-xs font-semibold mb-1">
                Assigned Consultant
              </label>
              <select
                id="lead-consultant"
                {...register("assigned_agent")}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {consultants.length > 0 ? (
                  consultants.map((c) => (
                    <option key={c.id} value={c.full_name}>
                      {c.full_name} ({c.consultant_code})
                    </option>
                  ))
                ) : (
                  <option value="Aarav Mohanty">Aarav Mohanty</option>
                )}
              </select>
            </div>
            <div>
              <label htmlFor="lead-deal-value" className="block text-xs font-semibold mb-1">
                Deal Value (INR, optional)
              </label>
              <input
                id="lead-deal-value"
                type="number"
                {...register("deal_value")}
                placeholder="Used when Converted"
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label htmlFor="lead-notes" className="block text-xs font-semibold mb-1">
              Notes
            </label>
            <textarea
              id="lead-notes"
              rows={2}
              {...register("notes")}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-[#E5EAE6]">
            <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving..." : editingLead ? "Update Lead" : "Save Lead"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Lead Detail & Activity Timeline Modal */}
      <Modal
        open={detailLeadId !== null}
        onClose={() => setDetailLeadId(null)}
        title={detailLead ? `${detailLead.customer_name} (${detailLead.lead_code})` : "Lead Details"}
        subtitle={detailLead ? `${detailLead.preferred_locality || "Bhubaneswar"} • ${detailLead.configuration || ""} • ${formatINR(detailLead.max_budget)}` : ""}
        maxWidth="max-w-2xl"
      >
        {detailLead && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              <Badge tone="emerald">Stage: {detailLead.status}</Badge>
              <Badge tone={priorityTone(detailLead.priority)}>Priority: {detailLead.priority}</Badge>
              <Badge tone="neutral">Consultant: {detailLead.assigned_agent}</Badge>
              <Badge tone="neutral">Source: {detailLead.lead_source}</Badge>
              <Badge tone="neutral">Phone: {detailLead.phone || "Not provided"}</Badge>
            </div>

            {detailLead.notes && (
              <div className="rounded-xl bg-[#F7F8F5] p-3 text-xs text-[#192B25]">{detailLead.notes}</div>
            )}

            <form onSubmit={handleAddNote} className="flex gap-2">
              <input
                type="text"
                value={noteInput}
                onChange={(e) => setNoteInput(e.target.value)}
                placeholder="Add interaction note..."
                className="flex-1 rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
              <Button type="submit" size="sm">
                Add Note
              </Button>
            </form>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#68766F] mb-2">
                Activity Timeline ({detailLead.interactions?.length || 0})
              </h3>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {(detailLead.interactions || []).map((item) => (
                  <div key={item.id} className="rounded-xl border border-[#E5EAE6] p-3 text-xs">
                    <div className="flex justify-between font-semibold text-[#192B25]">
                      <span>{item.interaction_type}</span>
                      <span className="text-[#68766F]">{new Date(item.created_at).toLocaleString("en-IN")}</span>
                    </div>
                    <p className="mt-1 text-[#192B25]">{item.summary}</p>
                    {item.notes && <p className="mt-0.5 text-[#68766F]">{item.notes}</p>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Property Matching Results Modal */}
      <Modal
        open={matchModal.open}
        onClose={() => setMatchModal({ open: false, result: null })}
        title={`Matching Properties — ${matchModal.result?.customer_name || ""}`}
        subtitle={matchModal.result?.explanation}
        maxWidth="max-w-2xl"
      >
        {matchModal.result && (
          <div className="space-y-4">
            {matchModal.result.exact_matches.length > 0 ? (
              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase text-[#08634F]">Exact Available Matches</h4>
                {matchModal.result.exact_matches.map((m) => (
                  <div key={m.property.id} className="rounded-xl border border-[#C6E6DC] bg-[#F4FAF8] p-3.5">
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-semibold text-sm">{m.property.title}</p>
                        <p className="text-xs text-[#68766F]">
                          {m.property.location} • {m.property.configuration} • {m.property.area_sqft} sq ft
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-sm text-[#08634F]">{formatINR(m.property.price)}</p>
                        <Badge tone="success">{m.match_score}% Match</Badge>
                      </div>
                    </div>
                    <p className="mt-2 text-xs text-[#495750]">{m.match_reasons.join(" • ")}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-[#68766F]">No exact match found in active inventory.</p>
            )}

            {matchModal.result.nearby_alternatives.length > 0 && (
              <div className="space-y-2 pt-2 border-t border-[#E5EAE6]">
                <h4 className="text-xs font-semibold uppercase text-[#9A6315]">Nearby Alternatives</h4>
                {matchModal.result.nearby_alternatives.map((m) => (
                  <div key={m.property.id} className="rounded-xl border border-[#E5EAE6] p-3 text-xs">
                    <div className="flex justify-between font-semibold">
                      <span>{m.property.title} ({m.property.location})</span>
                      <span>{formatINR(m.property.price)}</span>
                    </div>
                    <p className="text-[#68766F] mt-1">{m.mismatch_notes.join(" • ")}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Modal>

      <CallSimulatorModal
        open={callTarget !== null}
        onClose={() => setCallTarget(null)}
        leadId={callTarget?.id ?? null}
        customerName={callTarget?.customer_name || ""}
        phone={callTarget?.phone}
        onCompleted={() => queryClient.invalidateQueries({ queryKey: ["leads"] })}
      />

      <ConfirmDialog
        open={deleteTarget !== null}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        title="Delete Customer Lead"
        message={`Are you sure you want to permanently delete ${deleteTarget?.customer_name} (${deleteTarget?.lead_code}) and their activity history?`}
        confirmLabel="Delete Lead"
        danger
      />
    </div>
  );
}
