import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  Building2,
  CalendarDays,
  CheckCircle2,
  Clock,
  IndianRupee,
  Mic,
  Target,
  TrendingUp,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { useToast } from "../context/ToastContext";
import { formatDateReadable, formatINR, formatTime12h } from "../utils/format";
import { Badge, Button, Card, EmptyState, Skeleton } from "../components/ui/primitives";

export function DashboardPage() {
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [consultant, setConsultant] = useState("All");
  const [locality, setLocality] = useState("All");
  const [stage, setStage] = useState("All");

  const hasActiveFilter = Boolean(startDate || endDate || consultant !== "All" || locality !== "All" || stage !== "All");

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["dashboard-summary", startDate, endDate, consultant, locality, stage],
    queryFn: () =>
      hasActiveFilter
        ? api.getDashboardSummary({ start_date: startDate || undefined, end_date: endDate || undefined, consultant, locality, stage })
        : api.getDashboardSummary(),
  });

  const handleCompleteReminder = async (id: number) => {
    try {
      await api.updateReminder(id, { status: "Completed" });
      notify("Reminder Completed", "success", "Follow-up marked as complete.");
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
      queryClient.invalidateQueries({ queryKey: ["reminders"] });
    } catch (err: any) {
      notify("Update Failed", "error", err?.message);
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-64" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <EmptyState
        icon={<AlertTriangle className="h-6 w-6" />}
        title="Could not load dashboard metrics"
        description={(error as Error)?.message || "Please ensure the backend API is running."}
      />
    );
  }

  const { kpis, target_summary, upcoming_appointments, priority_reminders, recent_leads } = data;

  const kpiCards = [
    { label: "Total Leads", value: kpis.total_leads, sub: `${kpis.new_leads} new • ${kpis.qualified_leads} qualified`, icon: Users },
    { label: "Active Properties", value: kpis.active_properties, sub: `${kpis.total_properties} total listings`, icon: Building2 },
    { label: "Site Visits", value: kpis.site_visits, sub: `${kpis.completed_appointments} completed`, icon: CalendarDays },
    { label: "Closed Revenue", value: formatINR(kpis.revenue), sub: `${kpis.conversions} deals converted`, icon: IndianRupee },
  ];

  return (
    <div className="space-y-6">
      {/* Voice Quick Banner */}
      <Card className="p-5 bg-gradient-to-r from-[#08634F] to-[#13856A] text-white border-none shadow-md">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <img
              src="/logo.jpg"
              alt="Apna Ghar Mitra"
              className="h-16 w-16 rounded-xl object-contain bg-[#112340] p-1 border border-white/20 shrink-0 shadow-sm"
            />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-100">
                Voice-First Business Partner • By Badal Sahu
              </p>
              <h2 className="text-lg sm:text-xl font-bold mt-0.5">
                Namaste! Manage leads, visits &amp; follow-ups hands-free.
              </h2>
              <p className="text-xs text-white/85 mt-1">
                {kpis.overdue_followups > 0
                  ? `You have ${kpis.overdue_followups} overdue and ${kpis.today_followups} due today follow-ups.`
                  : `You have ${kpis.today_followups} follow-up(s) due today and ${upcoming_appointments.length} upcoming visits.`}
              </p>
            </div>
          </div>
          <Link to="/">
            <Button className="bg-white text-[#08634F] hover:bg-[#E7F4F0] shrink-0 font-semibold shadow-sm">
              <Mic className="h-4 w-4" /> Open Voice Assistant
            </Button>
          </Link>
        </div>
      </Card>

      {/* Dynamic Dashboard Filters */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <input
            type="date"
            aria-label="Dashboard start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
          />
          <span className="text-xs text-[#68766F]">to</span>
          <input
            type="date"
            aria-label="Dashboard end date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
          />
          <select
            aria-label="Filter dashboard by consultant"
            value={consultant}
            onChange={(e) => setConsultant(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
          >
            <option value="All">All Consultants</option>
            {(data.filter_options?.consultants || []).map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter dashboard by locality"
            value={locality}
            onChange={(e) => setLocality(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
          >
            <option value="All">All Localities</option>
            {(data.filter_options?.localities || []).map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter dashboard by stage"
            value={stage}
            onChange={(e) => setStage(e.target.value)}
            className="rounded-xl border border-[#E5EAE6] px-3 py-1.5 text-xs bg-white"
          >
            <option value="All">All Lead Stages</option>
            {(data.filter_options?.stages || []).map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          {hasActiveFilter && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setStartDate("");
                setEndDate("");
                setConsultant("All");
                setLocality("All");
                setStage("All");
              }}
            >
              Reset Filters
            </Button>
          )}
        </div>
      </Card>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpiCards.map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.label} className="p-5">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-[#68766F]">{item.label}</p>
                  <p className="text-2xl font-bold text-[#192B25] mt-1">{item.value}</p>
                  <p className="text-xs text-[#68766F] mt-1">{item.sub}</p>
                </div>
                <div className="rounded-xl bg-[#E7F4F0] p-2.5 text-[#13856A]">
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Secondary Metrics + Monthly Target Progress */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Target className="h-5 w-5 text-[#13856A]" />
              <h3 className="text-sm font-semibold text-[#192B25]">
                Monthly Target Progress ({target_summary?.period_label || "Current"})
              </h3>
            </div>
            <Link to="/reports" className="text-xs font-medium text-[#13856A] hover:underline inline-flex items-center gap-1">
              Full Analytics <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {target_summary ? (
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-xs font-medium mb-1.5">
                  <span>Closed Deals: {target_summary.sales.achieved} / {target_summary.sales.target}</span>
                  <span className="text-[#08634F]">{target_summary.sales.completion_pct}%</span>
                </div>
                <div className="h-2.5 rounded-full bg-[#E9EEEB] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-[#13856A]"
                    style={{ width: `${target_summary.sales.completion_pct}%` }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs font-medium mb-1.5">
                  <span>
                    Revenue: {formatINR(target_summary.revenue.achieved)} / {formatINR(target_summary.revenue.target)}
                  </span>
                  <span className="text-[#08634F]">{target_summary.revenue.completion_pct}%</span>
                </div>
                <div className="h-2.5 rounded-full bg-[#E9EEEB] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-[#24966E]"
                    style={{ width: `${target_summary.revenue.completion_pct}%` }}
                  />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-xs font-medium mb-1.5">
                  <span>
                    Site Visits: {target_summary.site_visits.achieved} / {target_summary.site_visits.target}
                  </span>
                  <span className="text-[#08634F]">{target_summary.site_visits.completion_pct}%</span>
                </div>
                <div className="h-2.5 rounded-full bg-[#E9EEEB] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-[#E8A23B]"
                    style={{ width: `${target_summary.site_visits.completion_pct}%` }}
                  />
                </div>
              </div>
            </div>
          ) : (
            <p className="text-xs text-[#68766F]">Configure your monthly target in Settings or Sales Reports.</p>
          )}
        </Card>

        <Card className="p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <TrendingUp className="h-5 w-5 text-[#13856A]" />
              <h3 className="text-sm font-semibold text-[#192B25]">Pipeline Snapshot</h3>
            </div>
            <dl className="space-y-2.5 text-sm">
              <div className="flex justify-between">
                <dt className="text-[#68766F]">Conversion Rate</dt>
                <dd className="font-semibold text-[#08634F]">{kpis.conversion_rate_pct ?? 0}%</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#68766F]">Property Matches</dt>
                <dd className="font-semibold">{kpis.property_matches}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#68766F]">Pending Follow-ups</dt>
                <dd className="font-semibold">{kpis.pending_followups}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#68766F]">Overdue Alerts</dt>
                <dd className="font-semibold text-[#D9534F]">{kpis.overdue_followups}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-[#68766F]">Closed Deals</dt>
                <dd className="font-semibold text-[#24966E]">{kpis.closed_deals}</dd>
              </div>
            </dl>
          </div>
          <Link to="/properties" className="mt-4">
            <Button variant="secondary" className="w-full" size="sm">
              Run Property Matcher
            </Button>
          </Link>
        </Card>
      </div>

      {/* Follow-up Reminders + Upcoming Appointments + Recent Leads */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Priority Reminders */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-[#192B25] flex items-center gap-2">
              <Clock className="h-4 w-4 text-[#13856A]" /> Follow-up Alerts
            </h3>
            <Link to="/followups" className="text-xs font-medium text-[#13856A] hover:underline">
              View all
            </Link>
          </div>
          {priority_reminders.length === 0 ? (
            <p className="text-xs text-[#68766F] py-6 text-center">No pending follow-ups.</p>
          ) : (
            <ul className="space-y-2.5">
              {priority_reminders.map((r) => (
                <li
                  key={r.id}
                  className="flex items-start justify-between gap-2 rounded-xl border border-[#E5EAE6] p-3 bg-[#FAFBF9]"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-[#192B25] truncate">{r.title}</p>
                    <p className="text-[11px] text-[#68766F] mt-0.5">
                      {r.customer_name || "General"} • {formatDateReadable(r.due_date)} {formatTime12h(r.due_time)}
                    </p>
                    {r.is_overdue && (
                      <Badge tone="danger" className="mt-1">
                        Overdue
                      </Badge>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleCompleteReminder(r.id)}
                    title="Mark complete"
                    aria-label={`Complete reminder ${r.title}`}
                    className="rounded-lg p-1.5 text-[#13856A] hover:bg-[#E7F4F0]"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Upcoming Appointments */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-[#192B25] flex items-center gap-2">
              <CalendarDays className="h-4 w-4 text-[#13856A]" /> Upcoming Visits
            </h3>
            <Link to="/appointments" className="text-xs font-medium text-[#13856A] hover:underline">
              Calendar
            </Link>
          </div>
          {upcoming_appointments.length === 0 ? (
            <p className="text-xs text-[#68766F] py-6 text-center">No upcoming appointments.</p>
          ) : (
            <ul className="space-y-2.5">
              {upcoming_appointments.map((a) => (
                <li key={a.id} className="rounded-xl border border-[#E5EAE6] p-3 bg-[#FAFBF9]">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-[#192B25]">{a.customer_name}</span>
                    <Badge tone="emerald">{formatTime12h(a.start_time)}</Badge>
                  </div>
                  <p className="text-[11px] text-[#68766F] mt-1">
                    {formatDateReadable(a.appointment_date)} • {a.appointment_type}
                  </p>
                  <p className="text-[11px] text-[#495750] truncate mt-0.5">
                    {a.property_title || a.meeting_location}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Recent Leads */}
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-[#192B25] flex items-center gap-2">
              <Users className="h-4 w-4 text-[#13856A]" /> Recent Leads
            </h3>
            <Link to="/leads" className="text-xs font-medium text-[#13856A] hover:underline">
              CRM
            </Link>
          </div>
          <ul className="space-y-2.5">
            {recent_leads.map((l) => (
              <li key={l.id} className="rounded-xl border border-[#E5EAE6] p-3 bg-[#FAFBF9]">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#192B25]">{l.customer_name}</span>
                  <Badge tone="neutral">{l.status}</Badge>
                </div>
                <p className="text-[11px] text-[#68766F] mt-1">
                  {l.preferred_locality || "Bhubaneswar"} • {l.configuration || "Any"} • {formatINR(l.max_budget)}
                </p>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
