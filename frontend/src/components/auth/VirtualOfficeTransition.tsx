import React, { useEffect, useState } from "react";
import { CheckCircle2, ChevronRight, Lock, Sparkles, Building2, ShieldCheck, ArrowRight } from "lucide-react";

export type TransitionPhase =
  | "idle"
  | "approaching"
  | "doors_opening"
  | "entering_reception"
  | "welcome"
  | "complete";

interface VirtualOfficeTransitionProps {
  phase: TransitionPhase;
  userName: string;
  isDemo?: boolean;
  onComplete: () => void;
  children?: React.ReactNode;
}

export function VirtualOfficeTransition({
  phase,
  userName,
  isDemo = false,
  onComplete,
  children,
}: VirtualOfficeTransitionProps) {
  const [internalPhase, setInternalPhase] = useState<TransitionPhase>(phase);
  const [progress, setProgress] = useState(0);

  // Check reduced motion preference or test environment
  const isReducedMotion =
    typeof window !== "undefined" &&
    ((typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches) ||
      Boolean((window as any).__VITEST__) ||
      import.meta.env.MODE === "test");

  useEffect(() => {
    setInternalPhase(phase);
  }, [phase]);

  // Orchestrate the sequential stages when phase triggers
  useEffect(() => {
    if (phase === "idle" || phase === "complete") return;

    if (isReducedMotion) {
      // Fast path for reduced motion or test runs
      setInternalPhase("welcome");
      const t = setTimeout(() => {
        onComplete();
      }, 350);
      return () => clearTimeout(t);
    }

    // Standard cinematic sequence timing
    let t1: ReturnType<typeof setTimeout>;
    let t2: ReturnType<typeof setTimeout>;
    let t3: ReturnType<typeof setTimeout>;
    let t4: ReturnType<typeof setTimeout>;

    if (phase === "approaching") {
      setInternalPhase("approaching");

      // 1. Approaches office building (1.2s)
      t1 = setTimeout(() => {
        setInternalPhase("doors_opening");
      }, 1200);

      // 2. Glass entrance doors open (1.2s)
      t2 = setTimeout(() => {
        setInternalPhase("entering_reception");
      }, 2400);

      // 3. Camera enters reception & shows welcome (1.2s)
      t3 = setTimeout(() => {
        setInternalPhase("welcome");
      }, 3600);

      // 4. Welcome display with progress, then transition to dashboard (2.0s)
      t4 = setTimeout(() => {
        setInternalPhase("complete");
        onComplete();
      }, 5600);
    }

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearTimeout(t4);
    };
  }, [phase, isReducedMotion, onComplete]);

  // Smooth progress bar during welcome phase
  useEffect(() => {
    if (internalPhase === "welcome") {
      const interval = setInterval(() => {
        setProgress((prev) => {
          if (prev >= 100) {
            clearInterval(interval);
            return 100;
          }
          return prev + 5;
        });
      }, 80);
      return () => clearInterval(interval);
    } else {
      setProgress(0);
    }
  }, [internalPhase]);

  const displayName = isDemo ? "Badal Sahu" : userName || "Consultant";
  const welcomeGreeting = isDemo
    ? "Welcome, Badal Sahu"
    : `Welcome back, ${displayName}`;

  return (
    <div
      className="relative min-h-screen w-full overflow-hidden select-none bg-[#070D1E]"
      data-testid="virtual-office-scene"
    >
      {/* ============================================================ */}
      {/* 1. CINEMATIC DUSK SKY & BACKGROUND AMBIENCE                   */}
      {/* ============================================================ */}
      <div
        className="absolute inset-0 z-0 bg-gradient-to-b from-[#050B1A] via-[#0D1836] to-[#2B1B17] transition-all duration-1000"
        aria-hidden="true"
      >
        {/* Distant twinkling stars */}
        <div className="absolute inset-0 opacity-70">
          <div className="absolute top-[8%] left-[12%] h-1 w-1 rounded-full bg-white animate-pulse" />
          <div className="absolute top-[14%] left-[28%] h-1.5 w-1.5 rounded-full bg-amber-200 animate-ping" />
          <div className="absolute top-[6%] left-[45%] h-1 w-1 rounded-full bg-white" />
          <div className="absolute top-[18%] left-[62%] h-1 w-1 rounded-full bg-blue-200 animate-pulse" />
          <div className="absolute top-[10%] left-[80%] h-1.5 w-1.5 rounded-full bg-amber-100" />
          <div className="absolute top-[22%] left-[90%] h-1 w-1 rounded-full bg-white animate-pulse" />
        </div>

        {/* Sunset copper/amber glow at the dusk horizon */}
        <div className="absolute bottom-0 left-0 right-0 h-64 bg-gradient-to-t from-[#C2410C]/25 via-[#F59E0B]/10 to-transparent blur-2xl" />

        {/* Distant Bhubaneswar skyline silhouette */}
        <div className="absolute bottom-28 left-0 right-0 h-32 opacity-35 flex items-end justify-around pointer-events-none px-4">
          <div className="w-16 h-28 bg-[#0B132B] rounded-t-sm" />
          <div className="w-10 h-36 bg-[#070D1E] rounded-t-sm" />
          <div className="w-20 h-24 bg-[#091124] rounded-t-sm" />
          <div className="w-12 h-44 bg-[#050A17] rounded-t-sm" />
          <div className="w-28 h-20 bg-[#0A1429] rounded-t-sm" />
          <div className="w-14 h-40 bg-[#070D1E] rounded-t-sm" />
          <div className="w-24 h-32 bg-[#091124] rounded-t-sm" />
        </div>
      </div>

      {/* ============================================================ */}
      {/* 2. DUSK EXTERIOR REAL-ESTATE OFFICE BUILDING                 */}
      {/* ============================================================ */}
      <div
        data-testid="dusk-office-exterior"
        className={`absolute inset-0 z-10 flex flex-col items-center justify-end transition-all duration-1200 ease-out origin-bottom ${
          internalPhase === "approaching"
            ? "scale-125 translate-y-12 opacity-90"
            : internalPhase === "doors_opening"
            ? "scale-150 translate-y-24 opacity-75"
            : internalPhase === "entering_reception" || internalPhase === "welcome"
            ? "scale-200 translate-y-48 opacity-0 pointer-events-none"
            : "scale-100 translate-y-0 opacity-100"
        }`}
      >
        {/* Modern Glass Corporate Office Architecture */}
        <div className="relative w-full max-w-5xl h-[70vh] flex flex-col items-center justify-end">
          {/* Building Crown Signage */}
          <div className="mb-2 rounded-xl border border-[#F59E0B]/30 bg-[#0F1B38]/80 backdrop-blur-md px-6 py-2 shadow-2xl text-center">
            <div className="flex items-center justify-center gap-2">
              <Building2 className="h-4 w-4 text-[#F59E0B]" />
              <span className="text-xs font-black tracking-[0.25em] text-[#FDE68A] uppercase drop-shadow-md">
                APNA GHAR MITRA • HEADQUARTERS
              </span>
            </div>
            <p className="text-[10px] text-[#93C5FD] tracking-widest font-mono mt-0.5">
              PREMIUM REAL ESTATE CONSULTANCY • BHUBANESWAR
            </p>
          </div>

          {/* Office Building Facade & Multi-tier Glass Curtain Walls */}
          <div className="relative w-full h-[52vh] rounded-t-3xl border-t-2 border-x-2 border-[#1E293B] bg-gradient-to-b from-[#0F1B38]/95 via-[#132247]/90 to-[#0A1124] shadow-2xl overflow-hidden flex flex-col justify-between">
            {/* Upper Floor Windows with Warm Interior Evening Lighting */}
            <div className="p-6 grid grid-cols-6 gap-3">
              {Array.from({ length: 18 }).map((_, i) => (
                <div
                  key={i}
                  className={`h-10 rounded-md border border-white/10 transition-all duration-700 ${
                    i % 3 === 0
                      ? "bg-amber-100/30 shadow-[0_0_15px_rgba(251,191,36,0.25)]"
                      : i % 2 === 0
                      ? "bg-emerald-100/20 shadow-[0_0_10px_rgba(16,185,129,0.15)]"
                      : "bg-blue-950/40"
                  }`}
                />
              ))}
            </div>

            {/* Architectural Entrance Portal Canopy */}
            <div className="relative w-full flex flex-col items-center">
              {/* Grand Portal Lintel with Uplighting */}
              <div className="w-3/4 max-w-xl h-6 bg-gradient-to-r from-[#1E293B] via-[#334155] to-[#1E293B] rounded-t-lg shadow-lg flex items-center justify-center border-t border-amber-300/40">
                <div className="flex items-center gap-1.5 text-[10px] font-bold text-amber-300 tracking-wider">
                  <Sparkles className="h-3 w-3 text-amber-400" />
                  <span>MAIN EXECUTIVE ENTRANCE</span>
                </div>
              </div>

              {/* Entrance Door Frame & Double Sliding Glass Doors */}
              <div className="relative w-3/4 max-w-xl h-56 border-x-4 border-t-4 border-[#334155] bg-gradient-to-b from-[#080E1E] to-[#040814] overflow-hidden flex justify-between shadow-2xl">
                {/* Biometric / Access Status LED Indicator */}
                <div className="absolute top-2 right-4 z-30 flex items-center gap-1.5 rounded-full bg-black/60 px-2 py-0.5 border border-white/10 backdrop-blur-sm">
                  <div
                    className={`h-2 w-2 rounded-full transition-all duration-500 ${
                      internalPhase !== "idle"
                        ? "bg-emerald-400 shadow-[0_0_8px_#10B981] animate-ping"
                        : "bg-blue-400 shadow-[0_0_6px_#60A5FA]"
                    }`}
                  />
                  <span className="text-[9px] font-mono text-white/80">
                    {internalPhase !== "idle" ? "AUTHORIZED" : "SECURE ENTRY"}
                  </span>
                </div>

                {/* Left Sliding Glass Door */}
                <div
                  data-testid="sliding-doors-left"
                  className={`relative w-1/2 h-full border-r border-[#475569] bg-gradient-to-tr from-cyan-950/70 via-blue-900/40 to-white/10 backdrop-blur-sm transition-transform duration-1000 ease-in-out ${
                    internalPhase === "doors_opening" ||
                    internalPhase === "entering_reception" ||
                    internalPhase === "welcome"
                      ? "-translate-x-[90%]"
                      : "translate-x-0"
                  }`}
                >
                  {/* Frosted horizontal stripes & metallic door handle */}
                  <div className="absolute inset-y-0 right-3 w-1.5 bg-gradient-to-b from-slate-400 via-white to-slate-400 rounded shadow-md" />
                  <div className="absolute top-1/3 left-4 right-8 h-0.5 bg-white/20" />
                  <div className="absolute top-1/2 left-4 right-8 h-0.5 bg-white/30" />
                  <div className="absolute top-2/3 left-4 right-8 h-0.5 bg-white/20" />
                </div>

                {/* Right Sliding Glass Door */}
                <div
                  data-testid="sliding-doors-right"
                  className={`relative w-1/2 h-full border-l border-[#475569] bg-gradient-to-tl from-cyan-950/70 via-blue-900/40 to-white/10 backdrop-blur-sm transition-transform duration-1000 ease-in-out ${
                    internalPhase === "doors_opening" ||
                    internalPhase === "entering_reception" ||
                    internalPhase === "welcome"
                      ? "translate-x-[90%]"
                      : "translate-x-0"
                  }`}
                >
                  {/* Frosted horizontal stripes & metallic door handle */}
                  <div className="absolute inset-y-0 left-3 w-1.5 bg-gradient-to-b from-slate-400 via-white to-slate-400 rounded shadow-md" />
                  <div className="absolute top-1/3 left-8 right-4 h-0.5 bg-white/20" />
                  <div className="absolute top-1/2 left-8 right-4 h-0.5 bg-white/30" />
                  <div className="absolute top-2/3 left-8 right-4 h-0.5 bg-white/20" />
                </div>

                {/* Interior Golden Light Spill when doors open */}
                <div
                  className={`absolute inset-0 z-10 bg-gradient-to-b from-amber-200/40 via-amber-300/30 to-amber-100/50 pointer-events-none transition-opacity duration-700 ${
                    internalPhase === "doors_opening" ||
                    internalPhase === "entering_reception"
                      ? "opacity-100"
                      : "opacity-0"
                  }`}
                />
              </div>
            </div>
          </div>

          {/* Wet Reflective Plaza Forecourt */}
          <div className="w-full h-16 bg-gradient-to-t from-[#050B18] via-[#091124] to-[#0D1836] border-t border-white/10 flex items-center justify-center">
            <div className="w-3/4 h-full bg-gradient-to-r from-transparent via-amber-400/10 to-transparent blur-sm" />
          </div>
        </div>
      </div>

      {/* ============================================================ */}
      {/* 3. RECEPTION INTERIOR SCENE (VIRTUAL OFFICE LOBBY)           */}
      {/* ============================================================ */}
      <div
        data-testid="reception-lobby"
        className={`absolute inset-0 z-20 flex flex-col items-center justify-center transition-all duration-1000 ease-out ${
          internalPhase === "entering_reception" || internalPhase === "welcome"
            ? "opacity-100 scale-100 pointer-events-auto"
            : "opacity-0 scale-90 pointer-events-none"
        }`}
      >
        {/* Luxury Reception Architectural Environment */}
        <div className="absolute inset-0 bg-gradient-to-b from-[#0F1E38] via-[#142646] to-[#0A1224] overflow-hidden">
          {/* Architectural Ceiling with Warm Pendant Chandeliers */}
          <div className="absolute top-0 left-0 right-0 h-44 bg-gradient-to-b from-[#0B1528] to-transparent flex justify-around items-start pt-6 opacity-85">
            <div className="h-16 w-32 rounded-full border border-amber-300/40 bg-amber-400/10 shadow-[0_0_35px_rgba(251,191,36,0.3)]" />
            <div className="h-20 w-48 rounded-full border border-amber-300/50 bg-amber-400/15 shadow-[0_0_50px_rgba(251,191,36,0.4)]" />
            <div className="h-16 w-32 rounded-full border border-amber-300/40 bg-amber-400/10 shadow-[0_0_35px_rgba(251,191,36,0.3)]" />
          </div>

          {/* Fluted Timber Wall Behind Reception Desk with Corporate Emblem */}
          <div className="absolute top-20 left-1/2 -translate-x-1/2 w-full max-w-4xl h-72 rounded-3xl border border-white/10 bg-gradient-to-b from-[#1C2C4E]/90 to-[#0F1B34] shadow-2xl p-6 flex flex-col items-center">
            {/* Vertical Wood Slat Texture Simulation */}
            <div className="absolute inset-0 opacity-15 flex justify-between px-4 pointer-events-none">
              {Array.from({ length: 40 }).map((_, i) => (
                <div key={i} className="w-1 h-full bg-amber-200" />
              ))}
            </div>

            {/* Glowing Brand Crest on Feature Wall */}
            <div className="relative z-10 flex flex-col items-center mt-2">
              <div className="h-14 w-14 rounded-2xl bg-[#112340] border border-amber-400/40 p-2 shadow-elevated flex items-center justify-center">
                <img
                  src="/logo.jpg"
                  alt="Apna Ghar Mitra Crest"
                  className="h-full w-full object-contain"
                />
              </div>
              <h2 className="mt-2 text-base sm:text-lg font-black tracking-[0.2em] text-[#FEF3C7] drop-shadow-md">
                APNA GHAR MITRA
              </h2>
              <p className="text-[11px] font-medium text-emerald-400 tracking-wider">
                VOICE-FIRST REAL ESTATE BUSINESS PARTNER
              </p>
            </div>

            {/* Curved Luxury Walnut & Brass Reception Counter */}
            <div className="absolute -bottom-8 w-4/5 max-w-xl h-24 rounded-t-3xl border-t-2 border-x-2 border-amber-400/40 bg-gradient-to-r from-[#2A1D13] via-[#452E1D] to-[#2A1D13] shadow-[0_-10px_30px_rgba(0,0,0,0.5)] flex items-center justify-center">
              <span className="text-[10px] font-mono tracking-widest text-amber-200/70 uppercase">
                EXECUTIVE CLIENT RECEPTION DESK
              </span>
            </div>
          </div>

          {/* Polished Calacatta Marble Floor with Light Reflections */}
          <div className="absolute bottom-0 left-0 right-0 h-48 bg-gradient-to-t from-[#0A101D] via-[#101B2E] to-[#18263E] border-t border-amber-400/20">
            <div className="w-full h-full opacity-20 bg-[radial-gradient(#F59E0B_1px,transparent_1px)] [background-size:24px_24px]" />
          </div>
        </div>

        {/* ============================================================ */}
        {/* 4. FLOATING WELCOME EXECUTIVE CARD (STAGE 3, STEPS 4 & 5)    */}
        {/* ============================================================ */}
        <div
          data-testid="welcome-message-card"
          className={`relative z-30 w-full max-w-lg mx-4 rounded-3xl border border-white/25 bg-[#0D1832]/85 backdrop-blur-xl p-6 sm:p-8 shadow-[0_20px_60px_rgba(0,0,0,0.6)] text-center transition-all duration-700 ${
            internalPhase === "welcome"
              ? "opacity-100 scale-100 translate-y-0"
              : "opacity-0 scale-90 translate-y-6"
          }`}
        >
          {/* Logo Badge */}
          <div className="mx-auto flex justify-center mb-4">
            <div className="relative">
              <div className="absolute -inset-1 rounded-2xl bg-gradient-to-r from-amber-400 to-emerald-400 opacity-60 blur-sm animate-pulse" />
              <img
                src="/logo.jpg"
                alt="Apna Ghar Mitra"
                className="relative h-20 w-auto rounded-2xl border border-white/20 bg-[#112340] p-1.5 object-contain shadow-elevated"
              />
            </div>
          </div>

          {/* Welcome Heading */}
          <h1
            data-testid="welcome-heading"
            className="text-xl sm:text-2xl font-black text-white tracking-tight"
          >
            {welcomeGreeting}
          </h1>

          {/* Status Subtitle */}
          <p
            data-testid="welcome-subheading"
            className="mt-1 text-sm font-semibold text-emerald-400"
          >
            Your real-estate workspace is ready.
          </p>

          <p className="mt-2 text-xs text-slate-300">
            Welcome to your intelligent, voice-first real estate operations partner.
          </p>

          {/* Workspace Synchronization Badges */}
          <div className="mt-5 space-y-2 text-left">
            <div className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              <span>Verified Inventory Connected (61 Listings in Bhubaneswar)</span>
            </div>
            <div className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              <span>Voice Intelligence Activated (Kokoro Neural Audio &amp; STT)</span>
            </div>
            <div className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
              <span>Operations Pipeline Ready (Leads, Appointments, Follow-ups)</span>
            </div>
          </div>

          {/* Animated Progress Bar */}
          <div className="mt-6 space-y-1.5">
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-300">
              <span>INITIALIZING WORKSPACE...</span>
              <span>{progress}%</span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-emerald-500 via-teal-400 to-amber-400 transition-all duration-150 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          {/* Manual Enter Action Button */}
          <button
            type="button"
            onClick={onComplete}
            className="mt-6 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#13856A] to-[#08634F] px-4 py-3 text-sm font-bold text-white shadow-lg hover:from-[#08634F] hover:to-[#054436] transition-all cursor-pointer"
          >
            <span>Enter Real Estate Workspace</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* ============================================================ */}
      {/* 5. STAGE 1 — LOGIN FORM OVERLAY IN IDLE PHASE                */}
      {/* ============================================================ */}
      {internalPhase === "idle" && (
        <div className="relative z-30 min-h-screen flex flex-col justify-center items-center px-4 py-8">
          {children}
        </div>
      )}

      {/* Skip Button for Power Users */}
      {internalPhase !== "idle" && internalPhase !== "complete" && (
        <button
          type="button"
          data-testid="skip-transition-button"
          onClick={onComplete}
          className="absolute top-4 right-4 z-50 flex items-center gap-1.5 rounded-full border border-white/20 bg-black/60 px-4 py-1.5 text-xs font-semibold text-white/90 backdrop-blur-md hover:bg-black/80 hover:text-white transition-colors cursor-pointer"
        >
          <span>Skip to Workspace</span>
          <ChevronRight className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}
