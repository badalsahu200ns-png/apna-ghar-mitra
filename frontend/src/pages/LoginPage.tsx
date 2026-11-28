import React, { useEffect, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle, Building2, Lock, LogIn, ShieldAlert, ShieldCheck, Sparkles, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Button, Card } from "../components/ui/primitives";
import { VirtualOfficeTransition, type TransitionPhase } from "../components/auth/VirtualOfficeTransition";

export function LoginPage() {
  const navigate = useNavigate();
  const {
    isAuthenticated,
    authConfig,
    sessionMessage,
    login,
    register,
    setupAdmin,
    loginDemo,
    clearSessionMessage,
  } = useAuth();
  const location = useLocation();
  const redirectTo = (location.state as { from?: string } | null)?.from || "/";

  const [mode, setMode] = useState<"login" | "register" | "setup">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Virtual Office Transition state
  const [transitionPhase, setTransitionPhase] = useState<TransitionPhase>("idle");
  const [welcomeUserName, setWelcomeUserName] = useState<string>("Badal Sahu");
  const [isDemoUser, setIsDemoUser] = useState<boolean>(false);

  useEffect(() => {
    if (authConfig.needs_setup) {
      setMode("setup");
    }
  }, [authConfig.needs_setup]);

  if (isAuthenticated && transitionPhase === "idle") {
    return <Navigate to={redirectTo} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    clearSessionMessage();

    if ((mode === "register" || mode === "setup") && confirmPassword && password !== confirmPassword) {
      setError("Passwords do not match. Please re-enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      let authRes: any;
      if (mode === "login") {
        authRes = await login(username.trim(), password);
      } else if (mode === "setup") {
        authRes = await setupAdmin({
          username: username.trim(),
          password,
          full_name: fullName.trim(),
          email: email.trim() || undefined,
          business_name: businessName.trim() || undefined,
        });
      } else {
        authRes = await register({
          username: username.trim(),
          password,
          full_name: fullName.trim(),
          email: email.trim() || undefined,
          business_name: businessName.trim() || undefined,
        });
      }

      // Successful authentication -> Trigger Virtual Office Entrance Sequence
      setWelcomeUserName(authRes?.full_name || username.trim() || "Consultant");
      setIsDemoUser(Boolean(authRes?.is_demo));
      setTransitionPhase("approaching");
    } catch (err: any) {
      setError(err?.message || "Authentication failed. Please check your credentials.");
      // Failed login remains on login page and does NOT trigger transition
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async () => {
    setError(null);
    clearSessionMessage();
    setSubmitting(true);
    try {
      const authRes = await loginDemo();
      // Successful demo session -> Trigger Virtual Office Entrance Sequence
      setWelcomeUserName(authRes?.full_name || "Badal Sahu");
      setIsDemoUser(true);
      setTransitionPhase("approaching");
    } catch (err: any) {
      setError(err?.message || "Demo session unavailable.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleTransitionComplete = () => {
    setTransitionPhase("complete");
    navigate(redirectTo, { replace: true });
  };

  return (
    <VirtualOfficeTransition
      phase={transitionPhase}
      userName={welcomeUserName}
      isDemo={isDemoUser}
      onComplete={handleTransitionComplete}
    >
      <div className="w-full max-w-md space-y-5 animate-fadeIn">
        {/* Brand Header */}
        <div className="text-center space-y-3">
          <div className="mx-auto flex justify-center">
            <img
              src="/logo.jpg"
              alt="Apna Ghar Mitra by Badal Sahu"
              className="h-28 w-auto rounded-2xl shadow-elevated object-contain bg-[#112340] p-1.5 border border-[#1b3459] hover:scale-105 transition-transform duration-300"
            />
          </div>
          <div>
            <h1 className="text-2xl font-black tracking-tight text-white drop-shadow-lg">APNA GHAR MITRA</h1>
            <p className="text-xs text-amber-200/90 font-medium mt-0.5 drop-shadow">
              Voice-First Real Estate Business Partner • By Badal Sahu • Secure Consultant Portal
            </p>
          </div>
        </div>

        <Card className="p-6 space-y-5 shadow-2xl bg-white/95 backdrop-blur-xl border border-white/40">
          {mode === "setup" ? (
            <div className="rounded-xl border border-[#C6E6DC] bg-[#F4FAF8] p-3 text-xs text-[#08634F] flex items-start gap-2.5">
              <ShieldAlert className="h-5 w-5 text-[#13856A] shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-sm text-[#192B25]">Initial Administrator Setup</p>
                <p className="text-[11px] text-[#495750] mt-0.5">
                  No administrator account exists on this instance. Create the initial root administrator account to initialize and secure your workspace.
                </p>
              </div>
            </div>
          ) : (
            authConfig.allow_registration && (
              <div className="grid grid-cols-2 rounded-xl bg-[#F7F8F5] p-1">
                <button
                  type="button"
                  onClick={() => {
                    setMode("login");
                    setError(null);
                  }}
                  className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
                    mode === "login" ? "bg-white text-[#08634F] shadow-sm" : "text-[#68766F]"
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode("register");
                    setError(null);
                  }}
                  className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
                    mode === "register" ? "bg-white text-[#08634F] shadow-sm" : "text-[#68766F]"
                  }`}
                >
                  Create Account
                </button>
              </div>
            )
          )}

          {(error || sessionMessage) && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-xl border border-[#F5C5C3] bg-[#FCECEC] px-3.5 py-2.5 text-xs text-[#A83834] animate-shake"
            >
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error || sessionMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            {(mode === "register" || mode === "setup") && (
              <>
                <div>
                  <label htmlFor="auth-fullname" className="block text-xs font-semibold text-[#192B25] mb-1">
                    {mode === "setup" ? "Administrator Full Name *" : "Full Name *"}
                  </label>
                  <input
                    id="auth-fullname"
                    required
                    minLength={2}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Workspace Administrator"
                    className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="auth-email" className="block text-xs font-semibold text-[#192B25] mb-1">
                    {mode === "setup" ? "Administrator Email" : "Email Address"}
                  </label>
                  <input
                    id="auth-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@apnagharmitra.com"
                    className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="auth-business" className="block text-xs font-semibold text-[#192B25] mb-1">
                    Agency / Business Name
                  </label>
                  <input
                    id="auth-business"
                    value={businessName}
                    onChange={(e) => setBusinessName(e.target.value)}
                    placeholder="Apna Ghar Mitra Agency"
                    className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
                  />
                </div>
              </>
            )}

            <div>
              <label htmlFor="auth-username" className="block text-xs font-semibold text-[#192B25] mb-1">
                {mode === "login" ? "Username or Email *" : "Username *"}
              </label>
              <input
                id="auth-username"
                required
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder={mode === "login" ? "Enter your username or email" : "Choose a unique username"}
                className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="auth-password" className="block text-xs font-semibold text-[#192B25] mb-1">
                Password *
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={mode === "login" ? 1 : 8}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === "login" ? "Enter your password" : "Minimum 8 characters"}
                className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
              />
            </div>

            {mode === "setup" && (
              <div>
                <label htmlFor="auth-confirm-password" className="block text-xs font-semibold text-[#192B25] mb-1">
                  Confirm Password *
                </label>
                <input
                  id="auth-confirm-password"
                  type="password"
                  required
                  minLength={8}
                  autoComplete="new-password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter password to confirm"
                  className="w-full rounded-xl border border-[#E5EAE6] bg-[#FAFBF9] px-3.5 py-2.5 text-sm focus:border-[#13856A] focus:bg-white focus:outline-none"
                />
              </div>
            )}

            <Button type="submit" className="w-full" size="lg" disabled={submitting}>
              {mode === "login" ? (
                <LogIn className="h-4 w-4" />
              ) : mode === "setup" ? (
                <ShieldCheck className="h-4 w-4" />
              ) : (
                <UserPlus className="h-4 w-4" />
              )}
              {submitting
                ? "Authenticating..."
                : mode === "login"
                ? "Sign In to Workspace"
                : mode === "setup"
                ? "Initialize Administrator Account"
                : "Create Account"}
            </Button>
          </form>

          {authConfig.demo_mode && mode === "login" && (
            <div className="pt-3 border-t border-[#E5EAE6] space-y-2">
              <Button
                type="button"
                variant="secondary"
                className="w-full"
                onClick={handleDemoLogin}
                disabled={submitting}
              >
                <Sparkles className="h-4 w-4" />
                Continue in Demo Mode (Badal Sahu)
              </Button>
              <p className="text-[11px] text-center text-[#68766F]">
                Development demo session uses synthetic Bhubaneswar data and is disabled in production.
              </p>
            </div>
          )}

          <div className="flex items-center justify-center gap-2 text-[11px] text-[#68766F] pt-1">
            <Lock className="h-3.5 w-3.5 text-[#13856A]" />
            <span>Bearer Token Protected • Role-Based Access Control</span>
          </div>
        </Card>

        <div className="flex items-center justify-center gap-1.5 text-[11px] text-slate-300 drop-shadow">
          <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
          <span>Customer contact records are masked on unauthenticated endpoints.</span>
        </div>
      </div>
    </VirtualOfficeTransition>
  );
}
