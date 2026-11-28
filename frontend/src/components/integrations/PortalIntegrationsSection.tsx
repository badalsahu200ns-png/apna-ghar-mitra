import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  Download,
  FileSpreadsheet,
  Globe,
  Layers,
  RefreshCw,
  Settings,
  ShieldAlert,
  Unplug,
  Upload,
} from "lucide-react";
import { api } from "../../services/api";
import { useToast } from "../../context/ToastContext";
import { formatDateReadable, formatTime12h } from "../../utils/format";
import { Badge, Button, Card, Modal } from "../ui/primitives";
import type { PortalImportResult, PortalIntegration, PortalSyncLog } from "../../types";

const PORTAL_BRAND_THEMES: Record<
  string,
  { bg: string; text: string; border: string; badge: "danger" | "info" | "warning" | "neutral" | "success" }
> = {
  housing: {
    bg: "bg-[#FFF2F0]",
    text: "text-[#E03C31]",
    border: "border-[#FFCCC7]",
    badge: "danger",
  },
  "99acres": {
    bg: "bg-[#E6F4FF]",
    text: "text-[#005CA8]",
    border: "border-[#BAE0FF]",
    badge: "info",
  },
  magicbricks: {
    bg: "bg-[#FFF0F0]",
    text: "text-[#D8232A]",
    border: "border-[#FFD8D8]",
    badge: "danger",
  },
};

export function PortalIntegrationsSection() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [configurePortal, setConfigurePortal] = useState<PortalIntegration | null>(null);
  const [configForm, setConfigForm] = useState({
    api_endpoint: "",
    api_key: "",
    webhook_url: "",
    feed_format: "JSON / XML Feed",
    auto_sync: false,
    sync_interval_hours: 12,
  });

  const [importPortal, setImportPortal] = useState<PortalIntegration | null>(null);
  const [importType, setImportType] = useState<"leads" | "properties">("leads");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<PortalImportResult | null>(null);

  const [logsPortal, setLogsPortal] = useState<PortalIntegration | null>(null);
  const [syncingKey, setSyncingKey] = useState<string | null>(null);

  const { data: portals = [], isLoading } = useQuery({
    queryKey: ["portal-integrations"],
    queryFn: api.listIntegrations,
  });

  const { data: portalLogs = [], isLoading: logsLoading } = useQuery({
    queryKey: ["portal-logs", logsPortal?.portal_key],
    queryFn: () => (logsPortal ? api.getPortalLogs(logsPortal.portal_key) : Promise.resolve([])),
    enabled: Boolean(logsPortal),
  });

  const handleOpenConfigure = (portal: PortalIntegration) => {
    setConfigurePortal(portal);
    setConfigForm({
      api_endpoint: portal.api_endpoint || "",
      api_key: portal.api_key_masked || "",
      webhook_url: portal.webhook_url || "",
      feed_format: portal.feed_format || "JSON / XML Feed",
      auto_sync: portal.auto_sync,
      sync_interval_hours: portal.sync_interval_hours || 12,
    });
  };

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!configurePortal) return;
    try {
      await api.configureIntegration(configurePortal.portal_key, {
        api_endpoint: configForm.api_endpoint || undefined,
        api_key: configForm.api_key && !configForm.api_key.includes("****") ? configForm.api_key : undefined,
        webhook_url: configForm.webhook_url || undefined,
        feed_format: configForm.feed_format,
        auto_sync: configForm.auto_sync,
        sync_interval_hours: Number(configForm.sync_interval_hours),
      });
      notify("Integration Updated", "success", `${configurePortal.portal_name} configuration saved.`);
      setConfigurePortal(null);
      queryClient.invalidateQueries({ queryKey: ["portal-integrations"] });
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  const handleTriggerSync = async (portal: PortalIntegration) => {
    setSyncingKey(portal.portal_key);
    try {
      const res = await api.syncIntegration(portal.portal_key);
      notify("Sync Check Complete", "success", res.details);
      queryClient.invalidateQueries({ queryKey: ["portal-integrations"] });
    } catch (err: any) {
      notify("Sync Failed", "error", err?.message);
    } finally {
      setSyncingKey(null);
    }
  };

  const handleDisconnect = async (portal: PortalIntegration) => {
    try {
      await api.disconnectIntegration(portal.portal_key);
      notify("Portal Disconnected", "info", `${portal.portal_name} credentials cleared.`);
      queryClient.invalidateQueries({ queryKey: ["portal-integrations"] });
    } catch (err: any) {
      notify("Disconnect Failed", "error", err?.message);
    }
  };

  const handleExecuteImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importPortal || !selectedFile) {
      notify("File Required", "warning", "Please select a valid CSV or Excel file to import.");
      return;
    }
    setImporting(true);
    setImportResult(null);
    try {
      const result = await api.importPortalFile(importPortal.portal_key, selectedFile, importType);
      setImportResult(result);
      notify("Import Complete", "success", result.message);
      queryClient.invalidateQueries({ queryKey: ["portal-integrations"] });
      queryClient.invalidateQueries({ queryKey: ["leads"] });
      queryClient.invalidateQueries({ queryKey: ["properties"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Import Error", "error", err?.message);
    } finally {
      setImporting(false);
    }
  };

  const getStatusBadgeTone = (statusStr: string): "neutral" | "warning" | "success" | "danger" | "emerald" => {
    switch (statusStr) {
      case "Manual Import Available":
        return "neutral";
      case "Requires Partner Approval":
        return "warning";
      case "Connected":
        return "success";
      default:
        return "neutral";
    }
  };

  return (
    <Card className="p-6 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#E5EAE6] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <Globe className="h-5 w-5 text-[#13856A]" />
            <h2 className="text-lg font-bold text-[#192B25]">Real Estate Portal Integrations</h2>
          </div>
          <p className="text-xs text-[#68766F] mt-1">
            Connect Housing.com, 99acres, and Magicbricks via authorized partner feeds, LMS webhooks, and verified CSV/Excel data exchanges.
          </p>
        </div>
        <div className="flex items-center gap-1.5 self-start sm:self-auto">
          <span className="inline-flex items-center gap-1 rounded-full bg-[#E7F4F0] px-3 py-1 text-xs font-semibold text-[#08634F]">
            <CheckCircle2 className="h-3.5 w-3.5" /> 3 Major Portals Supported
          </span>
        </div>
      </div>

      {/* Compliance / Legal Disclosure Banner */}
      <div className="rounded-xl border border-[#FFE7BA] bg-[#FFFBE6] p-4 text-xs text-[#874D00] flex items-start gap-3">
        <ShieldAlert className="h-5 w-5 text-[#D46B08] shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-semibold text-[#D46B08]">Authorized Integration &amp; Compliance Policy</p>
          <p>
            Apna Ghar Mitra connects exclusively through official developer APIs, authorized partner XML feeds, and consultant-uploaded CSV/Excel exports.
            We never perform web scraping, credential automation, or CAPTCHA bypass on external real estate portals. All imported records preserve complete data provenance and require consultant verification before marking as verified.
          </p>
        </div>
      </div>

      {/* Portal Cards Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-64 rounded-2xl bg-slate-100 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {portals.map((portal) => {
            const theme = PORTAL_BRAND_THEMES[portal.portal_key] || PORTAL_BRAND_THEMES["housing"];
            return (
              <div
                key={portal.portal_key}
                className="rounded-2xl border border-[#E5EAE6] bg-white p-5 flex flex-col justify-between space-y-4 shadow-sm hover:shadow-md transition-shadow"
              >
                {/* Header */}
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-3">
                      <div
                        className={`h-11 w-11 rounded-xl flex items-center justify-center font-black text-sm tracking-tight border ${theme.bg} ${theme.text} ${theme.border} shadow-sm`}
                      >
                        {portal.portal_key === "housing"
                          ? "H."
                          : portal.portal_key === "99acres"
                          ? "99"
                          : "MB"}
                      </div>
                      <div>
                        <h3 className="text-base font-bold text-[#192B25]">{portal.portal_name}</h3>
                        <p className="text-[11px] text-[#68766F]">{portal.connection_method}</p>
                      </div>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-1.5 pt-1">
                    <Badge tone={getStatusBadgeTone(portal.status)}>
                      {portal.status}
                    </Badge>
                    {portal.auto_sync && (
                      <span className="rounded-md bg-[#E7F4F0] px-2 py-0.5 text-[10px] font-medium text-[#08634F]">
                        Auto-sync {portal.sync_interval_hours}h
                      </span>
                    )}
                  </div>

                  {/* Capabilities List */}
                  <div className="rounded-xl bg-[#F7F8F5] p-3 space-y-1.5">
                    <p className="text-[11px] font-semibold text-[#192B25] flex items-center gap-1">
                      <Layers className="h-3.5 w-3.5 text-[#13856A]" /> Supported Capabilities:
                    </p>
                    <ul className="text-[11px] text-[#495750] space-y-1 pl-4 list-disc">
                      {portal.capabilities.slice(0, 4).map((cap, idx) => (
                        <li key={idx}>{cap}</li>
                      ))}
                    </ul>
                  </div>

                  {/* Stats & Last Sync */}
                  <div className="text-[11px] text-[#68766F] space-y-1 pt-1 border-t border-[#F0F2EE]">
                    <div className="flex justify-between">
                      <span>Imported Records:</span>
                      <span className="font-semibold text-[#192B25]">
                        {portal.total_leads_imported} Leads • {portal.total_properties_imported} Properties
                      </span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3 text-[#68766F]" /> Last Synchronized:
                      </span>
                      <span className="font-medium text-[#192B25]">
                        {portal.last_sync_at ? formatDateReadable(portal.last_sync_at) : "Pending first run"}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="space-y-2 pt-2 border-t border-[#E5EAE6]">
                  <div className="grid grid-cols-2 gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setImportPortal(portal);
                        setSelectedFile(null);
                        setImportResult(null);
                      }}
                      className="text-xs"
                    >
                      <Upload className="h-3.5 w-3.5" /> Manual Import
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => handleOpenConfigure(portal)}
                      className="text-xs"
                    >
                      <Settings className="h-3.5 w-3.5" /> Configure
                    </Button>
                  </div>

                  <div className="flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setLogsPortal(portal)}
                      className="text-[11px] font-medium text-[#13856A] hover:underline"
                    >
                      View Sync Logs
                    </button>
                    <div className="flex items-center gap-1.5">
                      <Button
                        variant="ghost"
                        size="sm"
                        disabled={syncingKey === portal.portal_key}
                        onClick={() => void handleTriggerSync(portal)}
                        title="Run connectivity / sync check"
                      >
                        <RefreshCw className={`h-3.5 w-3.5 text-[#13856A] ${syncingKey === portal.portal_key ? "animate-spin" : ""}`} />
                      </Button>
                      {portal.status !== "Not Configured" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => void handleDisconnect(portal)}
                          title="Disconnect / clear credentials"
                        >
                          <Unplug className="h-3.5 w-3.5 text-[#D9534F]" />
                        </Button>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Configuration Modal */}
      <Modal
        open={configurePortal !== null}
        onClose={() => setConfigurePortal(null)}
        title={`Configure ${configurePortal?.portal_name || "Portal"}`}
        subtitle="Manage developer API credentials, authorized XML/JSON feeds, and scheduled auto-sync"
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleSaveConfig} className="space-y-4 text-sm">
          <div className="rounded-xl bg-[#F7F8F5] p-3 text-xs text-[#495750]">
            <p><strong>Partner Access Note:</strong> {configurePortal?.notes}</p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#192B25] mb-1">
              Authorized API Endpoint / Feed URL
            </label>
            <input
              type="url"
              placeholder={`https://partner-api.${configurePortal?.portal_key}.com/v1/feed`}
              value={configForm.api_endpoint}
              onChange={(e) => setConfigForm({ ...configForm, api_endpoint: e.target.value })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-xs bg-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#192B25] mb-1">
              Partner API Key / Developer Token (Encrypted at Rest)
            </label>
            <input
              type="password"
              placeholder={configurePortal?.api_key_masked || "Enter portal partner token"}
              value={configForm.api_key}
              onChange={(e) => setConfigForm({ ...configForm, api_key: e.target.value })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-xs bg-white"
            />
            <p className="text-[11px] text-[#68766F] mt-1">
              Never stored in plain text. Stored masked with role-based access.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#192B25] mb-1">
              Incoming Lead Webhook URL (For Real-Time Notifications)
            </label>
            <input
              type="url"
              placeholder="https://your-crm-domain.com/api/webhooks/portal-lead"
              value={configForm.webhook_url}
              onChange={(e) => setConfigForm({ ...configForm, webhook_url: e.target.value })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-xs bg-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#192B25] mb-1">Feed Format</label>
              <select
                value={configForm.feed_format}
                onChange={(e) => setConfigForm({ ...configForm, feed_format: e.target.value })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-xs bg-white"
              >
                <option value="JSON / XML Feed">JSON / XML Feed</option>
                <option value="JSON REST Feed">JSON REST Feed</option>
                <option value="XML Property Feed">XML Property Feed</option>
                <option value="CSV Data Exchange">CSV Data Exchange</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#192B25] mb-1">Sync Frequency</label>
              <select
                value={configForm.sync_interval_hours}
                onChange={(e) => setConfigForm({ ...configForm, sync_interval_hours: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-xs bg-white"
              >
                <option value={6}>Every 6 Hours</option>
                <option value={12}>Every 12 Hours</option>
                <option value={24}>Every 24 Hours</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2 pt-2">
            <input
              type="checkbox"
              id="auto-sync-check"
              checked={configForm.auto_sync}
              onChange={(e) => setConfigForm({ ...configForm, auto_sync: e.target.checked })}
              className="accent-[#13856A]"
            />
            <label htmlFor="auto-sync-check" className="text-xs font-medium text-[#192B25] cursor-pointer">
              Enable automated background synchronization
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-[#E5EAE6]">
            <Button type="button" variant="outline" onClick={() => setConfigurePortal(null)}>
              Cancel
            </Button>
            <Button type="submit">Save Configuration</Button>
          </div>
        </form>
      </Modal>

      {/* Manual CSV/Excel Import Modal */}
      <Modal
        open={importPortal !== null}
        onClose={() => {
          setImportPortal(null);
          setSelectedFile(null);
          setImportResult(null);
        }}
        title={`Manual Import from ${importPortal?.portal_name || "Portal"}`}
        subtitle="Upload exported portal data sheets. Duplicate phone/email records are automatically prevented."
        maxWidth="max-w-xl"
      >
        <form onSubmit={handleExecuteImport} className="space-y-4 text-sm">
          <div>
            <label className="block text-xs font-semibold text-[#192B25] mb-1.5">
              Select Record Type to Import
            </label>
            <div className="grid grid-cols-2 gap-3">
              <label
                className={`flex items-center gap-2 rounded-xl border p-3 cursor-pointer text-xs font-medium transition-all ${
                  importType === "leads"
                    ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F] font-semibold"
                    : "border-[#E5EAE6] bg-white text-[#495750]"
                }`}
              >
                <input
                  type="radio"
                  name="import-type"
                  value="leads"
                  checked={importType === "leads"}
                  onChange={() => setImportType("leads")}
                  className="accent-[#13856A]"
                />
                Customer Inquiries / Leads
              </label>
              <label
                className={`flex items-center gap-2 rounded-xl border p-3 cursor-pointer text-xs font-medium transition-all ${
                  importType === "properties"
                    ? "border-[#13856A] bg-[#E7F4F0] text-[#08634F] font-semibold"
                    : "border-[#E5EAE6] bg-white text-[#495750]"
                }`}
              >
                <input
                  type="radio"
                  name="import-type"
                  value="properties"
                  checked={importType === "properties"}
                  onChange={() => setImportType("properties")}
                  className="accent-[#13856A]"
                />
                Property Listings Inventory
              </label>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-[#192B25] mb-1.5">
              Select CSV / Excel File
            </label>
            <div className="rounded-xl border border-dashed border-[#B8C8BF] bg-[#F7F8F5] p-5 text-center">
              <FileSpreadsheet className="h-8 w-8 text-[#13856A] mx-auto mb-2" />
              <input
                type="file"
                accept=".csv,text/csv,application/vnd.ms-excel"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                className="text-xs file:mr-2 file:py-1 file:px-3 file:rounded-lg file:border-0 file:bg-[#13856A] file:text-white file:font-semibold cursor-pointer"
              />
              <p className="text-[11px] text-[#68766F] mt-2">
                Supported formats: CSV exported directly from {importPortal?.portal_name} CRM / Leads dashboard.
              </p>
            </div>
          </div>

          {importResult && (
            <div className="rounded-xl border border-[#C6E6DC] bg-[#F4FAF8] p-3 text-xs space-y-1 text-[#08634F]">
              <p className="font-bold flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[#13856A]" /> {importResult.message}
              </p>
              <div className="grid grid-cols-3 gap-2 pt-1 font-medium">
                <div>Processed: {importResult.records_processed}</div>
                <div>Added: {importType === "leads" ? importResult.leads_added : importResult.properties_added}</div>
                <div>Duplicates Skipped: {importResult.duplicates_skipped}</div>
              </div>
              <p className="text-[11px] text-[#68766F] pt-1">
                Data Source: <strong>{importResult.data_source}</strong> • Verification Status: <strong>{importResult.verification_status}</strong>
              </p>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-3 border-t border-[#E5EAE6]">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setImportPortal(null);
                setSelectedFile(null);
                setImportResult(null);
              }}
            >
              Close
            </Button>
            <Button type="submit" disabled={!selectedFile || importing}>
              {importing ? "Importing..." : `Import into ${importPortal?.portal_name || "Portal"}`}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Sync Logs Modal */}
      <Modal
        open={logsPortal !== null}
        onClose={() => setLogsPortal(null)}
        title={`Audit & Synchronisation Logs — ${logsPortal?.portal_name || ""}`}
        subtitle="Complete chronological audit trail of feed sync checks and manual data imports"
        maxWidth="max-w-2xl"
      >
        <div className="space-y-3">
          {logsLoading ? (
            <p className="text-xs text-[#68766F] py-4 text-center">Loading audit logs...</p>
          ) : portalLogs.length === 0 ? (
            <p className="text-xs text-[#68766F] py-6 text-center">
              No synchronization operations recorded yet for {logsPortal?.portal_name}.
            </p>
          ) : (
            <div className="max-h-80 overflow-y-auto divide-y divide-[#E5EAE6] text-xs">
              {portalLogs.map((log: PortalSyncLog) => (
                <div key={log.id} className="py-2.5 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#192B25]">{log.operation}</span>
                    <Badge tone={log.status === "Success" ? "success" : log.status === "Partial" ? "warning" : "danger"}>
                      {log.status}
                    </Badge>
                  </div>
                  <p className="text-[#495750]">{log.details}</p>
                  <p className="text-[10px] text-[#68766F]">
                    {formatDateReadable(log.created_at)} at {formatTime12h(log.created_at.slice(11, 16))}
                  </p>
                </div>
              ))}
            </div>
          )}
          <div className="flex justify-end pt-2 border-t border-[#E5EAE6]">
            <Button variant="outline" onClick={() => setLogsPortal(null)}>
              Close
            </Button>
          </div>
        </div>
      </Modal>
    </Card>
  );
}
