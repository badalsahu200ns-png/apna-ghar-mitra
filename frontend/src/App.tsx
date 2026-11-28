import React from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { VoiceProvider } from "./context/VoiceContext";
import { AppShell } from "./components/layout/AppShell";
import { LoginPage } from "./pages/LoginPage";
import { VoiceAssistantPage } from "./pages/VoiceAssistantPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LeadsPage } from "./pages/LeadsPage";
import { PropertiesPage } from "./pages/PropertiesPage";
import { AppointmentsPage } from "./pages/AppointmentsPage";
import { FollowupsPage } from "./pages/FollowupsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { AcademyPage } from "./pages/AcademyPage";
import { DataManagementPage } from "./pages/DataManagementPage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 15000,
      retry: 1,
    },
  },
});

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F8F5] text-sm text-[#68766F]">
        Verifying session...
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }
  return <>{children}</>;
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <AppShell>
              <Routes>
                <Route path="/" element={<VoiceAssistantPage />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/leads" element={<LeadsPage />} />
                <Route path="/properties" element={<PropertiesPage />} />
                <Route path="/appointments" element={<AppointmentsPage />} />
                <Route path="/followups" element={<FollowupsPage />} />
                <Route path="/reports" element={<ReportsPage />} />
                <Route path="/academy" element={<AcademyPage />} />
                <Route path="/data-management" element={<DataManagementPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AppShell>
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <ToastProvider>
          <VoiceProvider>
            <BrowserRouter>
              <AppRoutes />
            </BrowserRouter>
          </VoiceProvider>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  );
}
