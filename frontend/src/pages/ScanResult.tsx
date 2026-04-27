import { useParams, Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getScan, type Scan, type Finding } from "../api/client";
import { FindingCard } from "../components/FindingCard";

const ORDER: Record<string, number> = { high: 0, medium: 1, low: 2 };

function countBySeverity(findings: Finding[]) {
  return findings.reduce<Record<string, number>>((acc, f) => {
    acc[f.severity] = (acc[f.severity] ?? 0) + 1;
    return acc;
  }, {});
}

const sevStyle: Record<string, { label: string; cls: string }> = {
  high: {
    label: "HIGH",
    cls: "text-sev-high border-sev-high/30 bg-sev-high/10",
  },
  medium: {
    label: "MED",
    cls: "text-sev-medium border-sev-medium/30 bg-sev-medium/10",
  },
  low: { label: "LOW", cls: "text-sev-low border-sev-low/30 bg-sev-low/10" },
};

export function ScanResult() {
  const { id } = useParams<{ id: string }>();
  const {
    data: scan,
    isLoading,
    isError,
  } = useQuery<Scan>({
    queryKey: ["scan", id],
    queryFn: () => getScan(id!),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div className="max-w-4xl mx-auto px-6 py-8 space-y-4">
        <div className="h-4 bg-surface rounded w-24 animate-pulse" />
        <div className="bg-surface border border-edge rounded-xl p-6 animate-pulse space-y-3">
          <div className="h-5 bg-raised rounded w-1/2" />
          <div className="h-3 bg-raised rounded w-1/3" />
        </div>
      </div>
    );
  }

  if (isError || !scan) {
    return (
      <div className="max-w-4xl mx-auto px-6 py-8">
        <div className="bg-sev-high/10 border border-sev-high/30 rounded-xl p-4 text-sm text-sev-high">
          Scan not found.
        </div>
      </div>
    );
  }

  const findings = (scan.findings ?? []).sort(
    (a, b) => (ORDER[a.severity] ?? 9) - (ORDER[b.severity] ?? 9),
  );
  const counts = countBySeverity(findings);
  const active = findings.filter((f) => f.status === "active");
  const resolved = findings.length - active.length;

  return (
    <div className="max-w-4xl mx-auto px-6 py-8 space-y-5">
      {/* Back */}
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 text-sm text-content-muted hover:text-content-primary transition-colors animate-fade-up"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
          <path
            d="M15 19l-7-7 7-7"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        Dashboard
      </Link>

      {/* Scan header */}
      <div
        className="bg-surface border border-edge rounded-xl p-5 space-y-4 animate-fade-up"
        style={{ animationDelay: "40ms" }}
      >
        <div>
          <h1 className="text-lg font-semibold text-content-primary">
            {scan.repository ?? "Unknown repository"}
          </h1>
          <p className="text-xs text-content-muted font-mono mt-0.5">
            {scan.commit_hash ?? "no commit"} ·{" "}
            {new Date(scan.created_at).toLocaleString()}
          </p>
        </div>

        {/* Severity breakdown */}
        {findings.length > 0 ? (
          <div className="flex items-center gap-3 flex-wrap">
            {(["high", "medium", "low"] as const).map((s) =>
              counts[s] ? (
                <div
                  key={s}
                  className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs font-semibold ${sevStyle[s].cls}`}
                >
                  <span className="text-lg font-bold leading-none">
                    {counts[s]}
                  </span>
                  <span className="opacity-75">{sevStyle[s].label}</span>
                </div>
              ) : null,
            )}
            <div className="h-6 w-px bg-edge mx-1" />
            <div className="text-xs text-content-muted space-x-3">
              <span>
                <strong className="text-content-primary">
                  {active.length}
                </strong>{" "}
                active
              </span>
              {resolved > 0 && (
                <span>
                  <strong className="text-success">{resolved}</strong> resolved
                </span>
              )}
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-2 text-sm text-success">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path
                d="M20 6L9 17l-5-5"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            No credentials detected
          </div>
        )}
      </div>

      {/* Finding cards */}
      <div className="space-y-3">
        {findings.map((f, i) => (
          <div
            key={f.id}
            className="animate-fade-up"
            style={{ animationDelay: `${80 + i * 50}ms` }}
          >
            <FindingCard finding={f} scanId={scan.id} />
          </div>
        ))}
      </div>
    </div>
  );
}
