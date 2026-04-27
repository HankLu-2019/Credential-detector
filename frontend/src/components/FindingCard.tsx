import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { markFalsePositive, type Finding } from "../api/client";
import { SeverityBadge } from "./SeverityBadge";

const statusConfig: Record<string, { label: string; className: string }> = {
  active: {
    label: "Active",
    className: "text-sev-high bg-sev-high/10 border-sev-high/30",
  },
  false_positive: {
    label: "False Positive",
    className: "text-success bg-success/10 border-success/30",
  },
  pending_review: {
    label: "Pending Review",
    className: "text-sev-medium bg-sev-medium/10 border-sev-medium/30",
  },
};

const severityBorder: Record<string, string> = {
  high: "border-l-sev-high",
  medium: "border-l-sev-medium",
  low: "border-l-sev-low",
};

export function FindingCard({
  finding,
  scanId,
}: {
  finding: Finding;
  scanId: string;
}) {
  const [showFPForm, setShowFPForm] = useState(false);
  const [reason, setReason] = useState("");
  const [flash, setFlash] = useState<string | null>(null);
  const qc = useQueryClient();

  const fpMutation = useMutation({
    mutationFn: () => markFalsePositive(finding.id, reason || undefined),
    onSuccess: (data) => {
      setFlash(data.message);
      setShowFPForm(false);
      qc.invalidateQueries({ queryKey: ["scan", scanId] });
    },
  });

  const canFP = finding.status === "active";
  const status = statusConfig[finding.status] ?? {
    label: finding.status,
    className: "text-content-secondary bg-raised border-edge",
  };
  const leftBorder = severityBorder[finding.severity] ?? "border-l-edge";
  const confidence = Math.round(finding.confidence * 100);

  return (
    <div
      className={`bg-surface border border-edge border-l-4 ${leftBorder} rounded-xl overflow-hidden`}
    >
      <div className="p-4 space-y-3">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0 space-y-1.5">
            <div className="flex items-center gap-2 flex-wrap">
              <SeverityBadge severity={finding.severity} />
              <span className="text-sm font-medium text-content-primary">
                {finding.credential_type}
              </span>
              <span
                className={`inline-flex items-center text-xs font-medium px-2 py-0.5 rounded border ${status.className}`}
              >
                {status.label}
              </span>
            </div>
            <div className="flex items-center gap-3 flex-wrap">
              <p className="text-xs text-content-muted font-mono">
                {finding.file}:{finding.line_number}
              </p>
              <div className="flex items-center gap-1.5">
                <div className="w-16 h-1 rounded-full bg-raised overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all ${
                      confidence >= 80
                        ? "bg-sev-high"
                        : confidence >= 60
                          ? "bg-sev-medium"
                          : "bg-sev-low"
                    }`}
                    style={{ width: `${confidence}%` }}
                  />
                </div>
                <span className="text-xs text-content-muted">
                  {confidence}% confidence
                </span>
              </div>
            </div>
          </div>

          {canFP && (
            <button
              onClick={() => {
                setShowFPForm((v) => !v);
                setFlash(null);
              }}
              className={`shrink-0 text-xs px-2.5 py-1.5 rounded-lg border transition-colors ${
                showFPForm
                  ? "text-content-secondary border-edge bg-raised"
                  : "text-content-muted border-edge hover:text-content-primary hover:border-content-muted hover:bg-raised"
              }`}
            >
              {showFPForm ? "Cancel" : "False positive?"}
            </button>
          )}
        </div>

        {/* Code snippet */}
        <pre className="text-xs bg-base border border-edge rounded-lg p-3 overflow-x-auto whitespace-pre-wrap break-all font-mono text-content-primary leading-relaxed">
          {finding.snippet}
        </pre>

        {/* LLM reason */}
        {finding.llm_reason && (
          <p className="text-xs text-content-muted italic border-l-2 border-edge pl-2.5">
            {finding.llm_reason}
          </p>
        )}

        {/* False positive form */}
        {showFPForm && (
          <div className="pt-1 space-y-2.5 border-t border-edge">
            <textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Reason (optional) — why is this a false positive?"
              className="w-full text-sm bg-base border border-edge rounded-lg p-2.5 h-16 resize-none focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/20 transition-colors text-content-primary placeholder:text-content-muted font-ui"
            />
            {finding.severity === "high" && (
              <div className="flex items-start gap-2 text-xs text-sev-medium bg-sev-medium/10 border border-sev-medium/30 rounded-lg px-3 py-2">
                <span className="shrink-0 mt-0.5">⚠</span>
                <span>
                  High severity — requires security team approval before marking
                  as false positive.
                </span>
              </div>
            )}
            <button
              onClick={() => fpMutation.mutate()}
              disabled={fpMutation.isPending}
              className="text-sm bg-accent text-base px-4 py-1.5 rounded-lg font-medium hover:bg-accent/90 disabled:opacity-50 disabled:cursor-not-allowed transition-all active:scale-[0.98]"
            >
              {fpMutation.isPending ? "Submitting…" : "Submit request"}
            </button>
            {fpMutation.isError && (
              <p className="text-xs text-sev-high">Error submitting request.</p>
            )}
          </div>
        )}

        {/* Flash message */}
        {flash && (
          <p className="text-xs text-success font-medium flex items-center gap-1.5">
            <span>✓</span> {flash}
          </p>
        )}
      </div>
    </div>
  );
}
