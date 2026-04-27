import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  listHistory,
  listRepositories,
  type ScanSummary,
  type HistoryParams,
} from "../api/client";

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function RepoCombobox({
  repositories,
  value,
  onChange,
  isLoading,
}: {
  repositories: string[];
  value: string | undefined;
  onChange: (repo: string | undefined) => void;
  isLoading: boolean;
}) {
  const [query, setQuery] = useState(value ?? "");
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setQuery(value ?? "");
  }, [value]);

  useEffect(() => {
    function handleOutside(e: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
        setQuery(value ?? "");
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, [value]);

  const filtered = !query
    ? repositories
    : repositories.filter((r) => r.toLowerCase().includes(query.toLowerCase()));

  return (
    <div ref={containerRef} className="relative flex-1 min-w-40">
      <label className="block text-xs text-content-muted mb-1.5">
        Repository
      </label>
      <div className="relative">
        <input
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setIsOpen(true);
          }}
          onFocus={() => setIsOpen(true)}
          placeholder={isLoading ? "Loading…" : "Search repositories…"}
          disabled={isLoading}
          className="w-full text-sm bg-base border border-edge rounded-lg px-3 py-2 pr-7 text-content-primary placeholder:text-content-muted focus:outline-none focus:border-accent transition-colors disabled:opacity-50"
        />
        {value && (
          <button
            onClick={() => onChange(undefined)}
            className="absolute right-2 top-1/2 -translate-y-1/2 text-content-muted hover:text-content-primary text-base leading-none"
            aria-label="Clear"
          >
            ×
          </button>
        )}
      </div>
      {isOpen && (
        <ul className="absolute z-20 mt-1 w-full max-h-48 overflow-y-auto bg-surface border border-edge rounded-lg shadow-lg">
          {filtered.length > 0 ? (
            filtered.map((repo) => (
              <li
                key={repo}
                onMouseDown={(e) => {
                  e.preventDefault();
                  onChange(repo);
                  setIsOpen(false);
                }}
                className={`px-3 py-2 text-sm cursor-pointer hover:bg-raised ${
                  repo === value
                    ? "text-accent bg-accent/5"
                    : "text-content-primary"
                }`}
              >
                {repo}
              </li>
            ))
          ) : (
            <li className="px-3 py-2 text-xs text-content-muted">
              {query ? "No repositories match" : "No repositories yet"}
            </li>
          )}
        </ul>
      )}
    </div>
  );
}

function FilterBar({
  filters,
  repositories,
  reposLoading,
  onChange,
  onClear,
}: {
  filters: HistoryParams;
  repositories: string[];
  reposLoading: boolean;
  onChange: (f: Partial<HistoryParams>) => void;
  onClear: () => void;
}) {
  const hasFilters =
    filters.repository ||
    filters.from_date ||
    filters.to_date ||
    filters.status;

  return (
    <div className="bg-surface border border-edge rounded-xl p-4 mb-6 animate-fade-up">
      <div className="flex flex-wrap gap-3 items-end">
        <RepoCombobox
          repositories={repositories}
          value={filters.repository}
          onChange={(repo) => onChange({ repository: repo })}
          isLoading={reposLoading}
        />

        <div className="min-w-36">
          <label className="block text-xs text-content-muted mb-1.5">
            From
          </label>
          <input
            type="datetime-local"
            value={filters.from_date?.slice(0, 16) ?? ""}
            onChange={(e) =>
              onChange({ from_date: e.target.value || undefined })
            }
            className="w-full text-sm bg-base border border-edge rounded-lg px-3 py-2 text-content-primary focus:outline-none focus:border-accent transition-colors [color-scheme:dark]"
          />
        </div>

        <div className="min-w-36">
          <label className="block text-xs text-content-muted mb-1.5">To</label>
          <input
            type="datetime-local"
            value={filters.to_date?.slice(0, 16) ?? ""}
            onChange={(e) => onChange({ to_date: e.target.value || undefined })}
            className="w-full text-sm bg-base border border-edge rounded-lg px-3 py-2 text-content-primary focus:outline-none focus:border-accent transition-colors [color-scheme:dark]"
          />
        </div>

        <div className="min-w-36">
          <label className="block text-xs text-content-muted mb-1.5">
            Status
          </label>
          <select
            value={filters.status ?? ""}
            onChange={(e) => onChange({ status: e.target.value || undefined })}
            className="w-full text-sm bg-base border border-edge rounded-lg px-3 py-2 text-content-primary focus:outline-none focus:border-accent transition-colors"
          >
            <option value="">All statuses</option>
            <option value="completed">Completed</option>
            <option value="pending">Pending</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {hasFilters && (
          <button
            onClick={onClear}
            className="text-xs text-content-muted hover:text-content-primary px-3 py-2 rounded-lg border border-edge hover:bg-raised transition-colors self-end"
          >
            Clear
          </button>
        )}
      </div>
    </div>
  );
}

function FindingPill({
  count,
  level,
}: {
  count: number;
  level: "high" | "medium" | "low";
}) {
  if (count === 0) return null;
  const styles = {
    high: "text-sev-high bg-sev-high/10 border-sev-high/30",
    medium: "text-sev-medium bg-sev-medium/10 border-sev-medium/30",
    low: "text-sev-low bg-sev-low/10 border-sev-low/30",
  };
  return (
    <span
      className={`text-xs px-1.5 py-0.5 rounded border font-medium ${styles[level]}`}
    >
      {count}
      <span className="ml-0.5 opacity-70">{level[0].toUpperCase()}</span>
    </span>
  );
}

function ScanRow({ scan, index }: { scan: ScanSummary; index: number }) {
  return (
    <Link
      to={`/scan/${scan.id}`}
      className="block bg-surface border border-edge rounded-xl p-4 hover:bg-raised hover:shadow-card-hover hover:border-edge transition-all group animate-fade-up"
      style={{ animationDelay: `${Math.min(index, 8) * 40}ms` }}
    >
      <div className="flex items-center gap-4 flex-wrap">
        <div className="flex-1 min-w-0 space-y-1">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-medium text-content-primary truncate group-hover:text-accent transition-colors">
              {scan.repository ?? "unknown repository"}
            </span>
            {scan.gerrit_change_number && (
              <span className="text-xs text-content-muted font-mono bg-raised border border-edge px-1.5 py-0.5 rounded">
                #{scan.gerrit_change_number}
              </span>
            )}
          </div>
          <p className="text-xs text-content-muted font-mono">
            {scan.commit_hash ? scan.commit_hash.slice(0, 12) : "—"} ·{" "}
            {fmtDate(scan.created_at)}
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0 flex-wrap">
          {scan.findings_total > 0 ? (
            <div className="flex items-center gap-1">
              <FindingPill count={scan.findings_high} level="high" />
              <FindingPill count={scan.findings_medium} level="medium" />
              <FindingPill count={scan.findings_low} level="low" />
            </div>
          ) : (
            <span className="text-xs text-success bg-success/10 border border-success/30 px-1.5 py-0.5 rounded font-medium">
              clean
            </span>
          )}

          {scan.findings_pending_review > 0 && (
            <span className="text-xs text-sev-medium bg-sev-medium/10 border border-sev-medium/30 px-1.5 py-0.5 rounded font-medium">
              {scan.findings_pending_review} review
            </span>
          )}

          <span
            className={`text-xs px-2 py-0.5 rounded border font-medium ${
              scan.status === "completed"
                ? "text-success bg-success/10 border-success/30"
                : "text-content-secondary bg-raised border-edge"
            }`}
          >
            {scan.status}
          </span>

          {scan.gerrit_vote_status &&
            scan.gerrit_vote_status !== "not_configured" && (
              <span
                className={`text-xs px-1.5 py-0.5 rounded border font-medium ${
                  scan.gerrit_vote_status === "voted"
                    ? "text-success bg-success/10 border-success/30"
                    : scan.gerrit_vote_status === "failed"
                      ? "text-sev-high bg-sev-high/10 border-sev-high/30"
                      : "text-content-muted bg-raised border-edge"
                }`}
              >
                gerrit {scan.gerrit_vote_status}
              </span>
            )}
        </div>
      </div>
    </Link>
  );
}

function Pagination({
  page,
  totalPages,
  total,
  pageSize,
  onPage,
}: {
  page: number;
  totalPages: number;
  total: number;
  pageSize: number;
  onPage: (p: number) => void;
}) {
  if (totalPages <= 1) return null;
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);

  return (
    <div className="flex items-center justify-between mt-6 animate-fade-up">
      <span className="text-xs text-content-muted">
        {from}–{to} of {total}
      </span>
      <div className="flex items-center gap-1">
        <button
          onClick={() => onPage(page - 1)}
          disabled={page <= 1}
          className="text-xs px-3 py-1.5 rounded-lg border border-edge text-content-secondary hover:bg-raised disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          Previous
        </button>
        {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
          let p: number;
          if (totalPages <= 7) {
            p = i + 1;
          } else if (page <= 4) {
            p = i + 1;
            if (i === 6) p = totalPages;
          } else if (page >= totalPages - 3) {
            p = totalPages - 6 + i;
            if (i === 0) p = 1;
          } else {
            p = [1, page - 2, page - 1, page, page + 1, page + 2, totalPages][
              i
            ];
          }
          const isEllipsis =
            totalPages > 7 &&
            ((i === 1 && p !== 2) || (i === 5 && p !== totalPages - 1));
          if (isEllipsis)
            return (
              <span key={i} className="text-xs text-content-muted px-1">
                …
              </span>
            );
          return (
            <button
              key={i}
              onClick={() => onPage(p)}
              className={`text-xs px-3 py-1.5 rounded-lg border transition-colors ${
                p === page
                  ? "bg-accent/10 border-accent/30 text-accent font-medium"
                  : "border-edge text-content-secondary hover:bg-raised"
              }`}
            >
              {p}
            </button>
          );
        })}
        <button
          onClick={() => onPage(page + 1)}
          disabled={page >= totalPages}
          className="text-xs px-3 py-1.5 rounded-lg border border-edge text-content-secondary hover:bg-raised disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
        >
          Next
        </button>
      </div>
    </div>
  );
}

const EMPTY_FILTERS: HistoryParams = {};

export function ScanHistory() {
  const [filters, setFilters] = useState<HistoryParams>(EMPTY_FILTERS);
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const { data: repositories = [], isLoading: reposLoading } = useQuery({
    queryKey: ["repositories"],
    queryFn: listRepositories,
    staleTime: 60_000,
  });

  const { data, isLoading, isError } = useQuery({
    queryKey: ["history", filters, page],
    queryFn: () => listHistory({ ...filters, page, page_size: pageSize }),
    placeholderData: (prev) => prev,
  });

  function applyFilter(partial: Partial<HistoryParams>) {
    setFilters((f) => ({ ...f, ...partial }));
    setPage(1);
  }

  function clearFilters() {
    setFilters(EMPTY_FILTERS);
    setPage(1);
  }

  return (
    <div className="max-w-5xl mx-auto px-6 py-8">
      <div className="flex items-center justify-between mb-6 animate-fade-up">
        <div>
          <h1 className="text-xl font-semibold text-content-primary">
            Scan History
          </h1>
          <p className="text-sm text-content-muted mt-0.5">
            All scans across repositories — admin view
          </p>
        </div>
        {data && (
          <span className="text-xs text-content-muted bg-raised border border-edge px-2.5 py-1 rounded-full">
            {data.total} scan{data.total !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      <FilterBar
        filters={filters}
        repositories={repositories}
        reposLoading={reposLoading}
        onChange={applyFilter}
        onClear={clearFilters}
      />

      {isLoading && !data && (
        <div className="space-y-2">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="bg-surface border border-edge rounded-xl p-4 animate-pulse"
            >
              <div className="h-4 bg-raised rounded w-1/3 mb-2" />
              <div className="h-3 bg-raised rounded w-1/2" />
            </div>
          ))}
        </div>
      )}

      {isError && (
        <div className="bg-sev-high/10 border border-sev-high/30 rounded-xl p-4 text-sm text-sev-high">
          Failed to load history.
        </div>
      )}

      {!isLoading && !isError && data?.items.length === 0 && (
        <div className="flex flex-col items-center justify-center py-24 text-center animate-fade-in">
          <div className="w-14 h-14 rounded-full bg-raised border border-edge flex items-center justify-center mb-4">
            <svg
              width="22"
              height="22"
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
          <p className="text-sm text-content-secondary font-medium">
            No scans found
          </p>
          <p className="text-xs text-content-muted mt-1">
            Try adjusting your filters
          </p>
        </div>
      )}

      {data && data.items.length > 0 && (
        <>
          <div className="space-y-2">
            {data.items.map((scan, i) => (
              <ScanRow key={scan.id} scan={scan} index={i} />
            ))}
          </div>

          <Pagination
            page={page}
            totalPages={data.total_pages}
            total={data.total}
            pageSize={pageSize}
            onPage={setPage}
          />
        </>
      )}
    </div>
  );
}
