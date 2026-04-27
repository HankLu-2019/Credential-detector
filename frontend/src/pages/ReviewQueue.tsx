import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  listPendingReviews,
  approveReview,
  rejectReview,
  type ReviewItem,
} from "../api/client";
import { SeverityBadge } from "../components/SeverityBadge";

function ReviewRow({ item, index }: { item: ReviewItem; index: number }) {
  const qc = useQueryClient();

  const approveMut = useMutation({
    mutationFn: () => approveReview(item.request_id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review"] }),
  });

  const rejectMut = useMutation({
    mutationFn: () => rejectReview(item.request_id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["review"] }),
  });

  const busy = approveMut.isPending || rejectMut.isPending;

  return (
    <div
      className="bg-surface border border-edge rounded-xl overflow-hidden animate-fade-up"
      style={{ animationDelay: `${index * 60}ms` }}
    >
      {/* Top bar colored by severity */}
      <div
        className={`h-0.5 w-full ${
          item.severity === "high"
            ? "bg-sev-high"
            : item.severity === "medium"
              ? "bg-sev-medium"
              : "bg-sev-low"
        }`}
      />

      <div className="p-5 space-y-4">
        <div className="flex items-start justify-between gap-4">
          <div className="space-y-1.5 min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <SeverityBadge severity={item.severity} />
              <span className="font-medium text-sm text-content-primary">
                {item.credential_type}
              </span>
            </div>
            <p className="text-xs text-content-muted font-mono">
              {item.file}:{item.line_number}
            </p>
            <p className="text-xs text-content-muted">
              Requested by{" "}
              <span className="text-content-secondary font-medium">
                {item.requested_by}
              </span>{" "}
              · {new Date(item.created_at).toLocaleString()}
            </p>
            {item.reason && (
              <p className="text-xs text-content-secondary italic border-l-2 border-edge pl-2.5">
                "{item.reason}"
              </p>
            )}
          </div>

          <div className="flex gap-2 shrink-0">
            <button
              onClick={() => approveMut.mutate()}
              disabled={busy}
              className="text-sm bg-success/10 text-success border border-success/30 px-3 py-1.5 rounded-lg hover:bg-success/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors font-medium"
            >
              {approveMut.isPending ? "…" : "Approve"}
            </button>
            <button
              onClick={() => rejectMut.mutate()}
              disabled={busy}
              className="text-sm bg-sev-high/10 text-sev-high border border-sev-high/30 px-3 py-1.5 rounded-lg hover:bg-sev-high/20 disabled:opacity-40 disabled:cursor-not-allowed transition-colors font-medium"
            >
              {rejectMut.isPending ? "…" : "Reject"}
            </button>
          </div>
        </div>

        <pre className="text-xs bg-base border border-edge rounded-lg p-3 overflow-x-auto whitespace-pre-wrap break-all font-mono text-content-primary leading-relaxed">
          {item.snippet}
        </pre>
      </div>
    </div>
  );
}

function EmptyQueue() {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center animate-fade-in">
      <div className="w-14 h-14 rounded-full bg-success/10 border border-success/30 flex items-center justify-center mb-4">
        <svg
          width="22"
          height="22"
          viewBox="0 0 24 24"
          fill="none"
          className="text-success"
        >
          <path
            d="M20 6L9 17l-5-5"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      <p className="text-sm text-content-secondary font-medium">
        Queue is clear
      </p>
      <p className="text-xs text-content-muted mt-1">
        No pending false-positive requests
      </p>
    </div>
  );
}

export function ReviewQueue() {
  const {
    data: items,
    isLoading,
    isError,
  } = useQuery<ReviewItem[]>({
    queryKey: ["review"],
    queryFn: listPendingReviews,
    refetchInterval: 30_000,
  });

  return (
    <div className="max-w-4xl mx-auto px-6 py-8">
      <div className="flex items-center justify-between mb-6 animate-fade-up">
        <div>
          <h1 className="text-xl font-semibold text-content-primary">
            Security Review Queue
          </h1>
          <p className="text-sm text-content-muted mt-0.5">
            High-severity false-positive requests awaiting approval
          </p>
        </div>
        {items && items.length > 0 && (
          <span className="text-xs font-medium text-sev-medium bg-sev-medium/10 border border-sev-medium/30 px-2.5 py-1 rounded-full">
            {items.length} pending
          </span>
        )}
      </div>

      {isLoading && (
        <div className="space-y-3">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="bg-surface border border-edge rounded-xl p-5 animate-pulse space-y-3"
            >
              <div className="h-4 bg-raised rounded w-1/4" />
              <div className="h-3 bg-raised rounded w-1/2" />
              <div className="h-12 bg-raised rounded" />
            </div>
          ))}
        </div>
      )}

      {isError && (
        <div className="bg-sev-high/10 border border-sev-high/30 rounded-xl p-4 text-sm text-sev-high">
          Failed to load review queue.
        </div>
      )}

      {!isLoading && !isError && items?.length === 0 && <EmptyQueue />}

      {!isLoading && !isError && items && items.length > 0 && (
        <div className="space-y-3">
          {items.map((item, i) => (
            <ReviewRow key={item.request_id} item={item} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}
