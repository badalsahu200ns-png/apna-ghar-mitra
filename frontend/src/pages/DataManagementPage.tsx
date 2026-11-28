import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Database,
  Download,
  FileSpreadsheet,
  ShieldCheck,
  Upload,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatDateReadable, formatINR } from "../utils/format";
import { Badge, Button, Card, Modal, Skeleton } from "../components/ui/primitives";
import type { ImportCommitResponse, ImportPreviewResponse } from "../types";

const DATA_SOURCES = [
  "Synthetic Demo Data",
  "Broker Supplied",
  "Builder Supplied",
  "Publicly Sourced — Pending Verification",
  "Verified by Authorized Source",
];

const VERIFICATION_STATUSES = ["Synthetic Demo", "Pending Verification", "Verified", "Rejected"];

export function DataManagementPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [tab, setTab] = useState<"import" | "leads" | "properties" | "consultants" | "projects">("import");
  const [importEntity, setImportEntity] = useState<"leads" | "properties">("leads");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<ImportPreviewResponse | null>(null);
  const [commitResult, setCommitResult] = useState<ImportCommitResponse | null>(null);
  const [busy, setBusy] = useState(false);

  const [provModal, setProvModal] = useState<{
    open: boolean;
    entityType: "lead" | "property" | "project";
    entityId: number;
    label: string;
    data_source: string;
    verification_status: string;
    source_name: string;
    source_date: string;
    verification_date: string;
  } | null>(null);

  const { data: overview, isLoading: loadingOverview } = useQuery({
    queryKey: ["data-overview"],
    queryFn: api.getDataOverview,
  });

  const { data: leads = [] } = useQuery({
    queryKey: ["dm-leads"],
    queryFn: () => api.listLeads(),
    enabled: tab === "leads",
  });

  const { data: properties = [] } = useQuery({
    queryKey: ["dm-properties"],
    queryFn: () => api.listProperties(),
    enabled: tab === "properties",
  });

  const { data: consultants = [] } = useQuery({
    queryKey: ["dm-consultants"],
    queryFn: api.listConsultants,
    enabled: tab === "consultants",
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["dm-projects"],
    queryFn: api.listBuilderProjects,
    enabled: tab === "projects",
  });

  const handleDownloadTemplate = (entity: "leads" | "properties") => {
    const csv =
      entity === "leads"
        ? "customer_name,phone,preferred_locality,property_type,configuration,min_budget,max_budget,lead_source,status,scenario,data_source,source_name\nDemo Buyer,+91-98611-00099,Patia,Apartment,2BHK,5500000,6500000,Broker Referral,Qualified,First-time homebuyer,Broker Supplied,Local Partner\n"
        : "title,project_name,property_type,configuration,location,full_address,price,area_sqft,carpet_area_sqft,built_up_area_sqft,facing,furnishing,availability_status,data_source,source_name\nDemo Patia 2BHK,Kalinga GreenView Residency,Apartment,2BHK,Patia,Plot 12 Patia Bhubaneswar,6200000,1140,845,1005,East,Semi-Furnished,Available,Builder Supplied,Builder Sheet\n";
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${entity}_import_template.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handlePreview = async () => {
    if (!selectedFile) {
      notify("Select File", "warning", "Choose a .csv or .xlsx file first.");
      return;
    }
    setBusy(true);
    setCommitResult(null);
    try {
      const res = await api.previewImport(importEntity, selectedFile);
      setPreview(res);
      notify("Preview Ready", "info", `${res.valid_count} valid, ${res.duplicate_count} duplicate, ${res.error_count} invalid.`);
    } catch (err: any) {
      notify("Preview Failed", "error", err?.message);
    } finally {
      setBusy(false);
    }
  };

  const handleCommitImport = async () => {
    if (!selectedFile) return;
    setBusy(true);
    try {
      const res = await api.commitImport(importEntity, selectedFile);
      setCommitResult(res);
      setPreview(null);
      queryClient.invalidateQueries();
      notify("Import Complete", "success", `Imported ${res.imported_count} ${importEntity} record(s).`);
    } catch (err: any) {
      notify("Import Failed", "error", err?.message);
    } finally {
      setBusy(false);
    }
  };

  const handleExportCsv = async (entity: "leads" | "properties") => {
    try {
      await api.downloadExportCsv(entity);
      notify("Export Ready", "success", `Downloaded ${entity} CSV.`);
    } catch (err: any) {
      notify("Export Failed", "error", err?.message);
    }
  };

  const handleSaveProvenance = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!provModal) return;
    try {
      await api.updateProvenance(provModal.entityType, provModal.entityId, {
        data_source: provModal.data_source,
        verification_status: provModal.verification_status,
        source_name: provModal.source_name || undefined,
        source_date: provModal.source_date || undefined,
        verification_date: provModal.verification_date || undefined,
      });
      notify("Provenance Updated", "success", `${provModal.label} updated.`);
      setProvModal(null);
      queryClient.invalidateQueries();
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  const verTone = (status?: string) => {
    if (status === "Verified") return "success";
    if (status === "Pending Verification") return "warning";
    if (status === "Rejected") return "danger";
    return "neutral";
  };

  return (
    <div className="space-y-6">
      {/* Dataset & Provenance Summary */}
      {loadingOverview ? (
        <Skeleton className="h-28" />
      ) : (
        overview && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            {[
              { label: "Leads", val: overview.counts.leads },
              { label: "Properties", val: overview.counts.properties },
              { label: "Appointments", val: overview.counts.appointments },
              { label: "Follow-ups", val: overview.counts.reminders },
              { label: "Interactions", val: overview.counts.interactions },
            ].map((item) => (
              <Card key={item.label} className="p-4">
                <p className="text-xs text-[#68766F]">{item.label}</p>
                <p className="text-2xl font-bold text-[#192B25] mt-1">{item.val}</p>
              </Card>
            ))}
          </div>
        )
      )}

      {/* Provenance Transparency Notice */}
      <Card className="p-4 border-l-4 border-l-[#13856A] bg-[#FAFBF9]">
        <div className="flex items-start gap-3">
          <ShieldCheck className="h-5 w-5 text-[#13856A] shrink-0 mt-0.5" />
          <div className="text-xs text-[#192B25] space-y-1">
            <p className="font-semibold">Data Provenance &amp; Verification Policy</p>
            <p className="text-[#68766F]">
              Seeded records are explicitly marked <strong>Synthetic Demo Data</strong>. Imported or manually entered records default to{" "}
              <strong>Pending Verification</strong> and are never automatically marked Verified without explicit authorized review.
            </p>
          </div>
        </div>
      </Card>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: "import", label: "CSV / Excel Import & Export", icon: FileSpreadsheet },
          { id: "leads", label: "Leads & Provenance", icon: Users },
          { id: "properties", label: "Properties & Provenance", icon: Building2 },
          { id: "consultants", label: `Consultants (${overview?.counts.consultants ?? 12})`, icon: Users },
          { id: "projects", label: `Builder Projects (${overview?.counts.builder_projects ?? 10})`, icon: Database },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id as any)}
              className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors ${
                tab === item.id ? "bg-[#13856A] text-white" : "bg-white border border-[#E5EAE6] text-[#495750] hover:bg-[#E7F4F0]"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Import & Export */}
      {tab === "import" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          <Card className="p-5 lg:col-span-2 space-y-4">
            <h2 className="text-sm font-bold text-[#192B25]">Import Leads or Property Inventory (.csv / .xlsx)</h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Target Dataset</label>
                <select
                  aria-label="Import target entity"
                  value={importEntity}
                  onChange={(e) => {
                    setImportEntity(e.target.value as any);
                    setPreview(null);
                    setCommitResult(null);
                  }}
                  className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
                >
                  <option value="leads">Customer Leads</option>
                  <option value="properties">Property Inventory</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Upload CSV or Excel (.xlsx)</label>
                <input
                  type="file"
                  accept=".csv,.xlsx"
                  aria-label="Choose CSV or Excel file"
                  onChange={(e) => {
                    setSelectedFile(e.target.files?.[0] || null);
                    setPreview(null);
                    setCommitResult(null);
                  }}
                  className="w-full rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
                />
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button onClick={handlePreview} disabled={busy || !selectedFile}>
                <Upload className="h-4 w-4" /> Preview &amp; Validate
              </Button>
              {preview && preview.valid_count > 0 && (
                <Button variant="secondary" onClick={handleCommitImport} disabled={busy}>
                  <CheckCircle2 className="h-4 w-4" /> Commit {preview.valid_count} Valid Row(s)
                </Button>
              )}
              <Button variant="outline" onClick={() => handleDownloadTemplate(importEntity)}>
                <Download className="h-4 w-4" /> Download Template
              </Button>
            </div>

            {/* Preview Table & Error Report */}
            {preview && (
              <div className="space-y-3 border-t border-[#E5EAE6] pt-4">
                <div className="flex flex-wrap gap-2">
                  <Badge tone="neutral">Total: {preview.total_rows}</Badge>
                  <Badge tone="success">Valid: {preview.valid_count}</Badge>
                  <Badge tone="warning">Duplicates Skipped: {preview.duplicate_count}</Badge>
                  <Badge tone="danger">Errors: {preview.error_count}</Badge>
                </div>

                {preview.errors.length > 0 && (
                  <div className="rounded-xl border border-[#F5C5C3] bg-[#FCECEC] p-3 text-xs text-[#A83834] space-y-1">
                    <p className="font-semibold flex items-center gap-1.5">
                      <AlertTriangle className="h-4 w-4" /> Import Validation Error Report
                    </p>
                    {preview.errors.map((err, i) => (
                      <p key={i}>
                        Row {err.row_number} ({err.identifier}): {err.error}
                      </p>
                    ))}
                  </div>
                )}

                <div className="overflow-x-auto max-h-64 border border-[#E5EAE6] rounded-xl">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-[#FAFBF9] border-b border-[#E5EAE6]">
                      <tr>
                        <th className="px-3 py-2">Row</th>
                        <th className="px-3 py-2">Status</th>
                        <th className="px-3 py-2">Record</th>
                        <th className="px-3 py-2">Notes / Provenance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5EAE6]">
                      {preview.preview_rows.slice(0, 25).map((r) => (
                        <tr key={r.row_number}>
                          <td className="px-3 py-2">{r.row_number}</td>
                          <td className="px-3 py-2">
                            <Badge tone={r.status === "valid" ? "success" : r.status === "duplicate" ? "warning" : "danger"}>
                              {r.status}
                            </Badge>
                          </td>
                          <td className="px-3 py-2 font-medium">
                            {r.data.customer_name || r.data.title || "—"} ({r.data.preferred_locality || r.data.location || "—"})
                          </td>
                          <td className="px-3 py-2 text-[#68766F]">
                            {r.reason || `${r.data.data_source} • ${r.data.verification_status}`}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {commitResult && (
              <div className="rounded-xl border border-[#BDE6D4] bg-[#E6F6EF] p-3.5 text-xs text-[#1A7454]">
                Imported <strong>{commitResult.imported_count}</strong> record(s) ({commitResult.created_codes.join(", ")}). Skipped{" "}
                {commitResult.skipped_duplicates} duplicate(s) and {commitResult.error_count} invalid row(s).
              </div>
            )}
          </Card>

          <Card className="p-5 space-y-4">
            <h2 className="text-sm font-bold text-[#192B25]">CSV Export &amp; Provenance Breakdown</h2>
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => void handleExportCsv("leads")}
                className="w-full flex items-center justify-between rounded-xl border border-[#E5EAE6] px-3.5 py-2.5 text-xs font-semibold hover:bg-[#F7F8F5]"
              >
                <span>Export All Leads (CSV)</span>
                <Download className="h-4 w-4 text-[#13856A]" />
              </button>
              <button
                type="button"
                onClick={() => void handleExportCsv("properties")}
                className="w-full flex items-center justify-between rounded-xl border border-[#E5EAE6] px-3.5 py-2.5 text-xs font-semibold hover:bg-[#F7F8F5]"
              >
                <span>Export All Properties (CSV)</span>
                <Download className="h-4 w-4 text-[#13856A]" />
              </button>
            </div>

            {overview && (
              <div className="border-t border-[#E5EAE6] pt-3 space-y-2 text-xs">
                <p className="font-semibold text-[#192B25]">Lead Provenance Sources</p>
                {Object.entries(overview.lead_provenance).map(([k, v]) => (
                  <div key={k} className="flex justify-between text-[#495750]">
                    <span>{k}</span>
                    <span className="font-semibold">{v}</span>
                  </div>
                ))}
                <p className="font-semibold text-[#192B25] pt-2">Property Provenance Sources</p>
                {Object.entries(overview.property_provenance).map(([k, v]) => (
                  <div key={k} className="flex justify-between text-[#495750]">
                    <span>{k}</span>
                    <span className="font-semibold">{v}</span>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}

      {/* Tab 2: Leads Provenance */}
      {tab === "leads" && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#FAFBF9] border-b border-[#E5EAE6] text-[#68766F]">
                <tr>
                  <th className="px-4 py-3">Lead</th>
                  <th className="px-4 py-3">Scenario / Stage</th>
                  <th className="px-4 py-3">Data Source</th>
                  <th className="px-4 py-3">Verification</th>
                  <th className="px-4 py-3">Last Updated</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAE6]">
                {leads.slice(0, 50).map((l) => (
                  <tr key={l.id}>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-[#192B25]">{l.customer_name}</p>
                      <p className="text-[#68766F]">{l.lead_code} • {l.preferred_locality}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p>{l.scenario || "General"}</p>
                      <p className="text-[#68766F]">{l.status} • {l.consent_status}</p>
                    </td>
                    <td className="px-4 py-3">{l.data_source}</td>
                    <td className="px-4 py-3">
                      <Badge tone={verTone(l.verification_status)}>{l.verification_status}</Badge>
                    </td>
                    <td className="px-4 py-3 text-[#68766F]">{new Date(l.updated_at).toLocaleDateString("en-IN")}</td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          setProvModal({
                            open: true,
                            entityType: "lead",
                            entityId: l.id,
                            label: `${l.customer_name} (${l.lead_code})`,
                            data_source: l.data_source || "Broker Supplied",
                            verification_status: l.verification_status || "Pending Verification",
                            source_name: l.source_name || "",
                            source_date: l.source_date || "",
                            verification_date: l.verification_date || "",
                          })
                        }
                      >
                        Provenance
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Tab 3: Properties Provenance */}
      {tab === "properties" && (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#FAFBF9] border-b border-[#E5EAE6] text-[#68766F]">
                <tr>
                  <th className="px-4 py-3">Property</th>
                  <th className="px-4 py-3">Carpet / Super Area</th>
                  <th className="px-4 py-3">Illustrative Price</th>
                  <th className="px-4 py-3">Data Source</th>
                  <th className="px-4 py-3">Verification</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAE6]">
                {properties.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-[#192B25]">{p.title}</p>
                      <p className="text-[#68766F]">{p.property_code} • {p.location} • {p.facing}</p>
                    </td>
                    <td className="px-4 py-3">
                      {p.carpet_area_sqft || "—"} / {p.area_sqft} sq ft
                    </td>
                    <td className="px-4 py-3 font-semibold text-[#08634F]">{formatINR(p.price)}</td>
                    <td className="px-4 py-3">{p.data_source}</td>
                    <td className="px-4 py-3">
                      <Badge tone={verTone(p.verification_status)}>{p.verification_status}</Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          setProvModal({
                            open: true,
                            entityType: "property",
                            entityId: p.id,
                            label: `${p.title} (${p.property_code})`,
                            data_source: p.data_source || "Broker Supplied",
                            verification_status: p.verification_status || "Pending Verification",
                            source_name: p.source_name || "",
                            source_date: p.source_date || "",
                            verification_date: p.verification_date || "",
                          })
                        }
                      >
                        Provenance
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Tab 4: Consultants */}
      {tab === "consultants" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {consultants.map((c) => (
            <Card key={c.id} className="p-4 space-y-2">
              <div className="flex justify-between items-start">
                <div>
                  <span className="text-[11px] font-mono text-[#68766F]">{c.consultant_code}</span>
                  <h3 className="text-sm font-bold text-[#192B25]">{c.full_name}</h3>
                  <p className="text-xs text-[#68766F]">{c.role}</p>
                </div>
                <Badge tone="neutral">{c.data_source}</Badge>
              </div>
              <p className="text-xs text-[#495750]">
                <strong>Localities:</strong> {c.specialization_localities.join(", ")}
              </p>
              <p className="text-[11px] text-[#68766F]">{c.phone_demo} • {c.email_demo}</p>
            </Card>
          ))}
        </div>
      )}

      {/* Tab 5: Builder Projects */}
      {tab === "projects" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {projects.map((bp) => (
            <Card key={bp.id} className="p-4 space-y-2">
              <div className="flex justify-between items-start">
                <div>
                  <span className="text-[11px] font-mono text-[#68766F]">{bp.project_code} • {bp.locality}</span>
                  <h3 className="text-sm font-bold text-[#192B25]">{bp.project_name}</h3>
                  <p className="text-xs text-[#68766F]">{bp.builder_name}</p>
                </div>
                <Badge tone={verTone(bp.verification_status)}>{bp.verification_status}</Badge>
              </div>
              <p className="text-xs text-[#192B25]">
                Configs: {bp.unit_configurations.join(", ")} • Stage: {bp.completion_stage} • Starting {formatINR(bp.starting_price)}
              </p>
              <p className="text-[11px] text-[#68766F]">{bp.rera_status_note}</p>
              <p className="text-[11px] text-[#68766F]">Updated: {formatDateReadable(bp.updated_at)}</p>
            </Card>
          ))}
        </div>
      )}

      {/* Provenance Edit Modal */}
      {provModal && (
        <Modal
          open={provModal.open}
          onClose={() => setProvModal(null)}
          title={`Update Data Provenance — ${provModal.label}`}
          subtitle="Explicit verification audit trail"
        >
          <form onSubmit={handleSaveProvenance} className="space-y-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Data Source</label>
              <select
                value={provModal.data_source}
                onChange={(e) => setProvModal({ ...provModal, data_source: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {DATA_SOURCES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Verification Status</label>
              <select
                value={provModal.verification_status}
                onChange={(e) => setProvModal({ ...provModal, verification_status: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
              >
                {VERIFICATION_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold mb-1">Source Name</label>
                <input
                  value={provModal.source_name}
                  onChange={(e) => setProvModal({ ...provModal, source_name: e.target.value })}
                  className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Source Date</label>
                <input
                  type="date"
                  value={provModal.source_date}
                  onChange={(e) => setProvModal({ ...provModal, source_date: e.target.value })}
                  className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" onClick={() => setProvModal(null)}>
                Cancel
              </Button>
              <Button type="submit">Save Provenance</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
