import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Target } from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatINR } from "../utils/format";
import { Button, Card, EmptyState, Modal, Skeleton } from "../components/ui/primitives";

const CHART_COLORS = ["#13856A", "#24966E", "#E8A23B", "#08634F", "#68766F", "#D9534F"];

export function ReportsPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();
  const [period, setPeriod] = useState<"all" | "monthly" | "quarterly">("all");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [targetModalOpen, setTargetModalOpen] = useState(false);
  const [targetForm, setTargetForm] = useState({
    period_type: "Monthly" as "Monthly" | "Quarterly",
    sales_target_count: 6,
    revenue_target: 40000000,
    site_visit_target: 16,
    conversion_target_pct: 25,
  });

  const { data: analytics, isLoading } = useQuery({
    queryKey: ["analytics", period, startDate, endDate],
    queryFn: () =>
      api.getAnalytics({
        period,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      }),
  });

  const { data: targetsData } = useQuery({
    queryKey: ["targets"],
    queryFn: api.getTargets,
  });

  const handleSaveTarget = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.updateTarget(targetForm);
      notify("Sales Target Updated", "success", `${targetForm.period_type} target saved.`);
      setTargetModalOpen(false);
      queryClient.invalidateQueries({ queryKey: ["targets"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-20" />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <EmptyState
        icon={<BarChart3 className="h-6 w-6" />}
        title="No analytics data available"
        description="Analytics are calculated dynamically from your CRM database records."
      />
    );
  }

  const k = analytics.kpis;

  return (
    <div className="space-y-6">
      {/* Filters */}
      <Card className="p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {[
            { id: "all", label: "All Time" },
            { id: "monthly", label: "This Month" },
            { id: "quarterly", label: "This Quarter" },
          ].map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                setPeriod(p.id as any);
                setStartDate("");
                setEndDate("");
              }}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
                period === p.id && !startDate
                  ? "bg-[#13856A] text-white"
                  : "bg-[#F7F8F5] text-[#495750] hover:bg-[#E7F4F0]"
              }`}
            >
              {p.label}
            </button>
          ))}
          <div className="flex items-center gap-1.5 text-xs">
            <input
              type="date"
              aria-label="Start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] px-2.5 py-1.5"
            />
            <span>to</span>
            <input
              type="date"
              aria-label="End date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-xl border border-[#E5EAE6] px-2.5 py-1.5"
            />
          </div>
        </div>

        <Button onClick={() => setTargetModalOpen(true)}>
          <Target className="h-4 w-4" /> Configure Targets
        </Button>
      </Card>

      {/* Calculated KPI Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: "Leads", val: k.total_leads },
          { label: "Qualified", val: k.qualified_leads },
          { label: "Site Visits", val: k.site_visits },
          { label: "Conversions", val: k.conversions },
          { label: "Conv. Rate", val: `${k.conversion_rate_pct}%` },
          { label: "Revenue", val: formatINR(k.revenue) },
        ].map((item) => (
          <Card key={item.label} className="p-4">
            <p className="text-xs text-[#68766F]">{item.label}</p>
            <p className="text-xl font-bold text-[#192B25] mt-1">{item.val}</p>
          </Card>
        ))}
      </div>

      {/* Sales Target Progress Cards */}
      {targetsData?.targets && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {targetsData.targets.map((t) => (
            <Card key={t.id} className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-[#192B25]">
                  {t.period_type} Target ({t.period_label})
                </h3>
                <span className="text-xs font-semibold text-[#08634F]">{t.sales.completion_pct}% Deals</span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="rounded-xl bg-[#F7F8F5] p-2.5">
                  <p className="text-[#68766F]">Deals</p>
                  <p className="font-bold mt-0.5">
                    {t.sales.achieved}/{t.sales.target}
                  </p>
                </div>
                <div className="rounded-xl bg-[#F7F8F5] p-2.5">
                  <p className="text-[#68766F]">Revenue</p>
                  <p className="font-bold mt-0.5">{formatINR(t.revenue.achieved)}</p>
                  <p className="text-[10px] text-[#68766F]">of {formatINR(t.revenue.target)}</p>
                </div>
                <div className="rounded-xl bg-[#F7F8F5] p-2.5">
                  <p className="text-[#68766F]">Visits</p>
                  <p className="font-bold mt-0.5">
                    {t.site_visits.achieved}/{t.site_visits.target}
                  </p>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* 6 Recharts Visuals */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Monthly Lead Generation</h3>
          {analytics.monthly_lead_generation.length === 0 ? (
            <p className="text-xs text-[#68766F] py-16 text-center">No lead records in selected period.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.monthly_lead_generation}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5EAE6" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="leads" name="Total Leads" fill="#13856A" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="conversions" name="Converted" fill="#E8A23B" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Lead Conversion Funnel</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.conversion_funnel} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAE6" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                <YAxis dataKey="stage" type="category" width={125} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Leads" fill="#08634F" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Site Visit Trends</h3>
          {analytics.site_visit_trends.length === 0 ? (
            <p className="text-xs text-[#68766F] py-16 text-center">No appointments in selected period.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.site_visit_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5EAE6" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="scheduled" stroke="#13856A" strokeWidth={2} />
                  <Line type="monotone" dataKey="completed" stroke="#24966E" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Monthly Revenue (INR)</h3>
          {analytics.monthly_revenue.length === 0 ? (
            <p className="text-xs text-[#68766F] py-16 text-center">No revenue data in selected period.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.monthly_revenue}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5EAE6" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tickFormatter={(v) => `₹${Math.round(v / 100000)}L`} tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(val: number) => formatINR(val)} />
                  <Bar dataKey="revenue" name="Closed Revenue" fill="#24966E" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Lead Source Breakdown</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={analytics.lead_sources} dataKey="count" nameKey="source" cx="50%" cy="50%" outerRadius={85} label>
                  {analytics.lead_sources.map((_: unknown, idx: number) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold mb-4">Follow-up Completion Status</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={analytics.followup_stats} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={45} outerRadius={85} label>
                  <Cell fill="#24966E" />
                  <Cell fill="#13856A" />
                  <Cell fill="#D9534F" />
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Consultant Performance Table (Calculated from Linked Records) */}
      {Array.isArray(analytics.consultant_performance) && analytics.consultant_performance.length > 0 && (
        <Card className="p-5 overflow-hidden">
          <h3 className="text-sm font-semibold mb-3">Consultant Performance (Linked CRM, Visit &amp; Conversion Records)</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#E5EAE6] bg-[#FAFBF9] text-[#68766F]">
                <tr>
                  <th className="px-3 py-2.5">Consultant</th>
                  <th className="px-3 py-2.5">Total Leads</th>
                  <th className="px-3 py-2.5">Active Pipeline</th>
                  <th className="px-3 py-2.5">Appointments</th>
                  <th className="px-3 py-2.5">Site Visits</th>
                  <th className="px-3 py-2.5">Pending Follow-ups</th>
                  <th className="px-3 py-2.5">Conversions</th>
                  <th className="px-3 py-2.5">Conv. Rate</th>
                  <th className="px-3 py-2.5 text-right">Closed Revenue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAE6]">
                {analytics.consultant_performance.map((c: any) => (
                  <tr key={c.consultant_code}>
                    <td className="px-3 py-2.5 font-semibold text-[#192B25]">
                      {c.full_name} <span className="text-[#68766F] font-normal">({c.consultant_code})</span>
                    </td>
                    <td className="px-3 py-2.5">{c.total_leads}</td>
                    <td className="px-3 py-2.5">{c.active_leads}</td>
                    <td className="px-3 py-2.5">{c.appointments ?? c.site_visits}</td>
                    <td className="px-3 py-2.5">{c.site_visits}</td>
                    <td className="px-3 py-2.5">{c.pending_followups}</td>
                    <td className="px-3 py-2.5">{c.conversions}</td>
                    <td className="px-3 py-2.5">{c.conversion_rate_pct}%</td>
                    <td className="px-3 py-2.5 text-right font-semibold text-[#08634F]">{formatINR(c.revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Configure Targets Modal */}
      <Modal
        open={targetModalOpen}
        onClose={() => setTargetModalOpen(false)}
        title="Configure Sales Targets"
        subtitle="Targets persist in SQLite and recalculate completion automatically"
      >
        <form onSubmit={handleSaveTarget} className="space-y-3">
          <div>
            <label className="block text-xs font-semibold mb-1">Period Type</label>
            <select
              value={targetForm.period_type}
              onChange={(e) => setTargetForm({ ...targetForm, period_type: e.target.value as any })}
              className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm bg-white"
            >
              <option value="Monthly">Monthly</option>
              <option value="Quarterly">Quarterly</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Deals Target</label>
              <input
                type="number"
                min={1}
                value={targetForm.sales_target_count}
                onChange={(e) => setTargetForm({ ...targetForm, sales_target_count: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Revenue Target (INR)</label>
              <input
                type="number"
                min={0}
                value={targetForm.revenue_target}
                onChange={(e) => setTargetForm({ ...targetForm, revenue_target: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Site Visit Target</label>
              <input
                type="number"
                min={1}
                value={targetForm.site_visit_target}
                onChange={(e) => setTargetForm({ ...targetForm, site_visit_target: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Conversion Target (%)</label>
              <input
                type="number"
                min={1}
                max={100}
                value={targetForm.conversion_target_pct}
                onChange={(e) => setTargetForm({ ...targetForm, conversion_target_pct: Number(e.target.value) })}
                className="w-full rounded-xl border border-[#E5EAE6] px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setTargetModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Target</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
