import type { OpportunityStatus, RiskLevel } from "@/lib/types";

const STATUS_STYLE: Record<OpportunityStatus, { label: string; cls: string }> = {
  PENDING: { label: "Pending", cls: "pill-accent" },
  VIEWED: { label: "Viewed", cls: "pill-neutral" },
  DISMISSED: { label: "Dismissed", cls: "pill-neutral" },
  ACTED_ON: { label: "Acted on", cls: "pill-green" },
};

export function StatusPill({ status }: { status: OpportunityStatus }) {
  const { label, cls } = STATUS_STYLE[status] ?? { label: status, cls: "pill-neutral" };
  return <span className={`pill ${cls}`}>{label}</span>;
}

const RISK_STYLE: Record<RiskLevel, { label: string; cls: string }> = {
  LOW: { label: "Low risk", cls: "pill-green" },
  MEDIUM: { label: "Medium risk", cls: "pill-amber" },
  HIGH: { label: "High risk", cls: "pill-red" },
};

export function RiskPill({ level }: { level: RiskLevel }) {
  const { label, cls } = RISK_STYLE[level] ?? { label: level, cls: "pill-neutral" };
  return <span className={`pill ${cls}`}>{label}</span>;
}
