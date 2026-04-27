import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { listScans, type Scan } from "../api/client";

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function RepoIcon() {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      className="text-content-muted shrink-0 mt-0.5"
    >
      <path
        d="M9 3H5a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-4M9 3h10a2 2 0 012 2v4M9 3v18"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ChevronIcon() {
  return (
    <svg
      width="16"
      height="16"
      viewBox="0 0 24 24"
      fill="none"
      className="text-content-muted"
    >
      <path
        d="M9 5l7 7-7 7"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function ScanCard({ scan, index }: { scan: Scan; index: number }) {
  const delay = Math.min(index, 8) * 60;
  return (
    <Link
      to={`/scan/${scan.id}`}
      className="block bg-surface border border-edge rounded-xl p-5 hover:bg-raised hover:shadow-card-hover hover:border-edge transition-all group animate-fade-up"
      style={{ animationDelay: `${delay}ms` }}
    >
      <div className="flex items-center gap-4">
        <div className="flex-1 min-w-0 space-y-1">
          <div className="flex items-center gap-2">
            <RepoIcon />
            <span className="text-sm font-medium text-content-primary truncate group-hover:text-accent transition-colors">
              {scan.repository ?? "unknown repository"}
            </span>
          </div>
          <p className="text-xs text-content-muted font-mono pl-5">
            {scan.commit_hash
              ? scan.commit_hash.slice(0, 12)
              : "no commit hash"}{" "}
            · {fmtDate(scan.created_at)}
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <span
            className={`text-xs px-2 py-0.5 rounded border font-medium ${
              scan.status === "completed"
                ? "text-success bg-success/10 border-success/30"
                : "text-content-secondary bg-raised border-edge"
            }`}
          >
            {scan.status}
          </span>
          <ChevronIcon />
        </div>
      </div>
    </Link>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center animate-fade-in">
      <div className="w-14 h-14 rounded-full bg-raised border border-edge flex items-center justify-center mb-4">
        <svg
          width="24"
          height="24"
          viewBox="0 0 24 24"
          fill="none"
          className="text-content-muted"
        >
          <circle
            cx="11"
            cy="11"
            r="7"
            stroke="currentColor"
            strokeWidth="1.5"
          />
          <path
            d="M16.5 16.5l4 4"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      </div>
      <p className="text-sm text-content-secondary font-medium">No scans yet</p>
      <p className="text-xs text-content-muted mt-1 max-w-xs">
        POST to{" "}
        <code className="font-mono text-accent bg-accent/10 px-1 rounded">
          /api/v1/scan
        </code>{" "}
        to run the first scan
      </p>
    </div>
  );
}

export function Dashboard() {
  const {
    data: scans,
    isLoading,
    isError,
  } = useQuery<Scan[]>({
    queryKey: ["scans"],
    queryFn: listScans,
    refetchInterval: 15_000,
  });

  return (
    <div className="max-w-4xl mx-auto px-6 py-8">
      <div className="flex items-center justify-between mb-6 animate-fade-up">
        <div>
          <h1 className="text-xl font-semibold text-content-primary">
            Recent Scans
          </h1>
          <p className="text-sm text-content-muted mt-0.5">
            Credential detection results across repositories
          </p>
        </div>
        {scans && scans.length > 0 && (
          <span className="text-xs text-content-muted bg-raised border border-edge px-2.5 py-1 rounded-full">
            {scans.length} scan{scans.length !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              className="bg-surface border border-edge rounded-xl p-5 animate-pulse"
            >
              <div className="h-4 bg-raised rounded w-1/3 mb-2" />
              <div className="h-3 bg-raised rounded w-1/2" />
            </div>
          ))}
        </div>
      )}

      {isError && (
        <div className="bg-sev-high/10 border border-sev-high/30 rounded-xl p-4 text-sm text-sev-high">
          Failed to load scans.
        </div>
      )}

      {!isLoading && !isError && scans?.length === 0 && <EmptyState />}

      {!isLoading && !isError && scans && scans.length > 0 && (
        <div className="space-y-2">
          {scans.map((scan, i) => (
            <ScanCard key={scan.id} scan={scan} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}
