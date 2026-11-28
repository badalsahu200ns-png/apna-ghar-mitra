import React, { useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BarChart3,
  Bell,
  Building2,
  CalendarDays,
  CheckCheck,
  Clock,
  Database,
  GraduationCap,
  Home,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Settings,
  Users,
  X,
} from "lucide-react";
import { api } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useVoice } from "../../context/VoiceContext";
import { cn } from "../../utils/format";

const NAV_ITEMS = [
  { to: "/", label: "Voice Assistant", icon: Mic },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/leads", label: "Leads", icon: Users },
  { to: "/properties", label: "Properties", icon: Building2 },
  { to: "/appointments", label: "Appointments", icon: CalendarDays },
  { to: "/followups", label: "Follow-ups", icon: Clock },
  { to: "/reports", label: "Sales Reports", icon: BarChart3 },
  { to: "/academy", label: "Mitra Academy", icon: GraduationCap },
  { to: "/data-management", label: "Data Management", icon: Database },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user, logout } = useAuth();
  const { voiceState, startListening } = useVoice();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const { data: notifications = [] } = useQuery({
    queryKey: ["notifications"],
    queryFn: api.listNotifications,
    refetchInterval: 30000,
  });

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkAllRead = async () => {
    await api.markAllNotificationsRead();
    queryClient.invalidateQueries({ queryKey: ["notifications"] });
  };

  const handleFloatingMic = () => {
    if (location.pathname !== "/") {
      navigate("/");
    }
    startListening();
  };

  const currentSection = NAV_ITEMS.find((item) => item.to === location.pathname)?.label || "Apna Ghar Mitra";

  return (
    <div className="min-h-screen flex bg-[#F7F8F5] text-[#192B25]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-[#E5EAE6] bg-white z-30">
        <div className="flex items-center gap-3 px-4 py-4 border-b border-[#E5EAE6]">
          <img
            src="/logo.jpg"
            alt="Apna Ghar Mitra"
            className="h-10 w-10 rounded-xl object-contain bg-[#112340] p-0.5 border border-[#1b3459] shadow-sm shrink-0"
          />
          <div className="min-w-0">
            <p className="text-sm font-bold tracking-tight text-[#192B25] truncate">APNA GHAR MITRA</p>
            <p className="text-[11px] text-[#68766F] truncate">By Badal Sahu</p>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-[#E7F4F0] text-[#08634F] font-semibold"
                      : "text-[#495750] hover:bg-[#F7F8F5] hover:text-[#192B25]"
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-[#E5EAE6] bg-[#FAFBF9] space-y-2">
          <div className="rounded-xl border border-[#E5EAE6] bg-white p-3">
            <p className="text-xs font-semibold text-[#192B25] truncate">
              {user?.full_name || "Consultant"}
            </p>
            <p className="text-[11px] text-[#68766F] mt-0.5 leading-snug">
              Role: <span className="font-medium capitalize">{user?.role || "consultant"}</span>
              {user?.is_demo ? " • Demo Mode" : ""}
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 rounded-xl border border-[#E5EAE6] bg-white px-3 py-2 text-xs font-semibold text-[#A83834] hover:bg-[#FCECEC] transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/40" onClick={() => setMobileMenuOpen(false)} />
          <div className="relative w-72 max-w-[85vw] bg-white h-full flex flex-col shadow-xl z-10">
            <div className="flex items-center justify-between px-4 py-4 border-b border-[#E5EAE6]">
              <div className="flex items-center gap-2.5">
                <img
                  src="/logo.jpg"
                  alt="Apna Ghar Mitra"
                  className="h-9 w-9 rounded-xl object-contain bg-[#112340] p-0.5 border border-[#1b3459] shadow-sm shrink-0"
                />
                <span className="text-sm font-bold">APNA GHAR MITRA</span>
              </div>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close navigation menu"
                className="p-1.5 rounded-lg text-[#68766F]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav aria-label="Mobile drawer navigation" className="flex-1 overflow-y-auto p-3 space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === "/"}
                    onClick={() => setMobileMenuOpen(false)}
                    className={({ isActive }) =>
                      cn(
                        "flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium",
                        isActive ? "bg-[#E7F4F0] text-[#08634F] font-semibold" : "text-[#495750]"
                      )
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        {/* Top Header */}
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-[#E5EAE6] bg-white/95 backdrop-blur px-4 lg:px-7 py-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden rounded-lg p-2 text-[#192B25] hover:bg-[#F7F8F5]"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-base sm:text-lg font-semibold text-[#192B25]">{currentSection}</h1>
              <p className="hidden sm:block text-xs text-[#68766F]">
                One person. One voice. An entire real estate business operation.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 relative">
            <span className="hidden md:inline-flex items-center gap-1.5 rounded-full bg-[#E7F4F0] px-3 py-1 text-xs font-medium text-[#08634F]">
              <span className="h-2 w-2 rounded-full bg-[#13856A]" />
              Voice: {voiceState}
            </span>

            <button
              type="button"
              onClick={handleLogout}
              aria-label="Sign out"
              title="Sign out"
              className="lg:hidden inline-flex items-center gap-1 rounded-xl border border-[#E5EAE6] bg-white px-2.5 py-2 text-xs font-semibold text-[#A83834] hover:bg-[#FCECEC]"
            >
              <LogOut className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => setNotifOpen((v) => !v)}
              aria-label="Notifications"
              className="relative rounded-xl border border-[#E5EAE6] bg-white p-2 text-[#192B25] hover:bg-[#F7F8F5]"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-1 -right-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-[#D9534F] px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute right-0 top-12 w-80 rounded-2xl border border-[#E5EAE6] bg-white shadow-elevated z-40 overflow-hidden">
                <div className="flex items-center justify-between px-4 py-3 border-b border-[#E5EAE6]">
                  <span className="text-xs font-semibold text-[#192B25]">In-App Notifications</span>
                  <button
                    type="button"
                    onClick={handleMarkAllRead}
                    className="inline-flex items-center gap-1 text-xs font-medium text-[#13856A] hover:underline"
                  >
                    <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                  </button>
                </div>
                <div className="max-h-72 overflow-y-auto divide-y divide-[#E5EAE6]">
                  {notifications.length === 0 ? (
                    <p className="p-4 text-xs text-[#68766F] text-center">No notifications yet.</p>
                  ) : (
                    notifications.slice(0, 8).map((n) => (
                      <div key={n.id} className={cn("p-3 text-xs", !n.is_read && "bg-[#F4FAF8]")}>
                        <p className="font-semibold text-[#192B25]">{n.title}</p>
                        <p className="text-[#68766F] mt-0.5">{n.message}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-7 pb-36 lg:pb-24 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>

      {/* Prominent Floating Microphone Control (always accessible) */}
      {location.pathname !== "/" && (
        <button
          type="button"
          onClick={handleFloatingMic}
          aria-label="Open Voice Assistant and start listening"
          title="Speak to Apna Ghar Mitra"
          className="fixed bottom-16 lg:bottom-5 right-4 lg:right-5 z-40 flex items-center gap-2 rounded-full bg-[#13856A] p-3.5 sm:px-4 sm:py-3 text-white shadow-elevated hover:bg-[#08634F] transition-transform hover:scale-105"
        >
          <Mic className="h-5 w-5" />
          <span className="text-sm font-semibold hidden sm:inline">Ask Mitra</span>
        </button>
      )}

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile navigation"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 border-t border-[#E5EAE6] bg-white grid grid-cols-5 px-1 py-1.5"
      >
        {[
          { to: "/", label: "Mitra", icon: Mic },
          { to: "/dashboard", label: "Home", icon: LayoutDashboard },
          { to: "/leads", label: "Leads", icon: Users },
          { to: "/properties", label: "Homes", icon: Building2 },
          { to: "/appointments", label: "Visits", icon: CalendarDays },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex flex-col items-center justify-center gap-0.5 rounded-lg py-1 text-[11px] font-medium",
                  isActive ? "text-[#13856A] font-semibold" : "text-[#68766F]"
                )
              }
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
