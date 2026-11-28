import React from "react";
import { AlertTriangle, X } from "lucide-react";
import { cn } from "../../utils/format";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}

export function Button({
  className,
  variant = "primary",
  size = "md",
  children,
  ...props
}: ButtonProps) {
  const variants = {
    primary: "bg-[#13856A] text-white hover:bg-[#08634F] shadow-sm disabled:opacity-50",
    secondary: "bg-[#E7F4F0] text-[#08634F] hover:bg-[#D5ECE5] disabled:opacity-50",
    outline: "border border-[#E5EAE6] bg-white text-[#192B25] hover:bg-[#F7F8F5] disabled:opacity-50",
    ghost: "text-[#68766F] hover:bg-[#F7F8F5] hover:text-[#192B25] disabled:opacity-50",
    danger: "bg-[#D9534F] text-white hover:bg-[#b8403c] shadow-sm disabled:opacity-50",
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs rounded-lg",
    md: "px-4 py-2 text-sm rounded-xl",
    lg: "px-5 py-2.5 text-sm rounded-xl",
  };

  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 font-medium transition-colors cursor-pointer disabled:cursor-not-allowed",
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function Card({ className, children, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-[#E5EAE6] bg-white shadow-card transition-shadow",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
}

export function Badge({
  children,
  tone = "neutral",
  className,
  ...props
}: React.HTMLAttributes<HTMLSpanElement> & {
  children: React.ReactNode;
  tone?: "neutral" | "emerald" | "warning" | "danger" | "success" | "info";
  className?: string;
}) {
  const tones = {
    neutral: "bg-[#F2F4F2] text-[#495750] border-[#E5EAE6]",
    emerald: "bg-[#E7F4F0] text-[#08634F] border-[#C6E6DC]",
    success: "bg-[#E6F6EF] text-[#1A7454] border-[#BDE6D4]",
    warning: "bg-[#FDF5E6] text-[#9A6315] border-[#F6DFB1]",
    danger: "bg-[#FCECEC] text-[#A83834] border-[#F5C5C3]",
    info: "bg-[#EBF3FA] text-[#1E5C8A] border-[#C8DFF2]",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        tones[tone],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
}

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  maxWidth = "max-w-xl",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: React.ReactNode;
  maxWidth?: string;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
    >
      <div
        className={cn(
          "w-full rounded-2xl border border-[#E5EAE6] bg-white shadow-elevated max-h-[90vh] flex flex-col overflow-hidden",
          maxWidth
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-[#E5EAE6] px-5 py-4">
          <div>
            <h2 id="modal-title" className="text-base font-semibold text-[#192B25]">
              {title}
            </h2>
            {subtitle && <p className="text-xs text-[#68766F] mt-0.5">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1 text-[#68766F] hover:bg-[#F7F8F5] hover:text-[#192B25]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="overflow-y-auto p-5">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel = "Confirm",
  danger = false,
  loading = false,
}: {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
  loading?: boolean;
}) {
  return (
    <Modal open={open} onClose={onClose} title={title} maxWidth="max-w-md">
      <div className="flex items-start gap-3">
        <div className={cn("rounded-full p-2 shrink-0", danger ? "bg-[#FCECEC]" : "bg-[#FDF5E6]")}>
          <AlertTriangle className={cn("h-5 w-5", danger ? "text-[#D9534F]" : "text-[#E8A23B]")} />
        </div>
        <p className="text-sm text-[#192B25] leading-relaxed">{message}</p>
      </div>
      <div className="mt-6 flex justify-end gap-2">
        <Button variant="outline" onClick={onClose} disabled={loading}>
          Cancel
        </Button>
        <Button variant={danger ? "danger" : "primary"} onClick={onConfirm} disabled={loading}>
          {loading ? "Processing..." : confirmLabel}
        </Button>
      </div>
    </Modal>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#E5EAE6] bg-white px-6 py-12 text-center">
      <div className="mb-3 rounded-2xl bg-[#E7F4F0] p-3 text-[#13856A]">{icon}</div>
      <h3 className="text-base font-semibold text-[#192B25]">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-[#68766F]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-xl bg-[#E9EEEB]", className)} />;
}
