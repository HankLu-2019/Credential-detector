const config = {
  high: {
    dot: "bg-sev-high animate-pulse-slow",
    badge: "text-sev-high bg-sev-high/10 border-sev-high/30",
  },
  medium: {
    dot: "bg-sev-medium",
    badge: "text-sev-medium bg-sev-medium/10 border-sev-medium/30",
  },
  low: {
    dot: "bg-sev-low",
    badge: "text-sev-low bg-sev-low/10 border-sev-low/30",
  },
};

export function SeverityBadge({ severity }: { severity: string }) {
  const c = config[severity as keyof typeof config] ?? {
    dot: "bg-content-muted",
    badge: "text-content-secondary bg-raised border-edge",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 text-xs font-semibold px-2 py-0.5 rounded border uppercase tracking-wider ${c.badge}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${c.dot}`} />
      {severity}
    </span>
  );
}
