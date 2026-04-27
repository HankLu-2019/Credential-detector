import axios from "axios";

export const api = axios.create({ baseURL: "/api/v1" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  },
);

// ── Auth ─────────────────────────────────────────────────────────────────────

export async function login(username: string, password: string) {
  const form = new URLSearchParams({ username, password });
  const { data } = await api.post("/auth/login", form, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data as { access_token: string; token_type: string };
}

export async function getMe() {
  const { data } = await api.get("/auth/me");
  return data as { id: string; username: string; role: string };
}

// ── Scans ────────────────────────────────────────────────────────────────────

export interface Scan {
  id: string;
  commit_hash: string | null;
  repository: string | null;
  status: string;
  created_at: string;
  findings?: Finding[];
}

export async function listScans(): Promise<Scan[]> {
  const { data } = await api.get("/scans");
  return data;
}

export async function getScan(id: string): Promise<Scan> {
  const { data } = await api.get(`/scans/${id}`);
  return data;
}

// ── Findings ─────────────────────────────────────────────────────────────────

export interface Finding {
  id: string;
  scan_id: string;
  file: string;
  line_number: number;
  credential_type: string;
  severity: "high" | "medium" | "low";
  snippet: string;
  confidence: number;
  status: "active" | "false_positive" | "pending_review";
  llm_reason: string | null;
}

export async function markFalsePositive(findingId: string, reason?: string) {
  const { data } = await api.put(`/findings/${findingId}/false-positive`, {
    reason,
  });
  return data as {
    id: string;
    finding_id: string;
    review_status: string;
    message: string;
  };
}

// ── Review queue ─────────────────────────────────────────────────────────────

export interface ReviewItem {
  request_id: string;
  finding_id: string;
  file: string;
  line_number: number;
  credential_type: string;
  severity: string;
  snippet: string;
  requested_by: string;
  reason: string | null;
  created_at: string;
}

export async function listPendingReviews(): Promise<ReviewItem[]> {
  const { data } = await api.get("/review");
  return data;
}

export async function approveReview(requestId: string) {
  const { data } = await api.put(`/review/${requestId}/approve`);
  return data;
}

export async function rejectReview(requestId: string) {
  const { data } = await api.put(`/review/${requestId}/reject`);
  return data;
}

// ── Admin history ─────────────────────────────────────────────────────────────

export interface ScanSummary {
  id: string;
  repository: string | null;
  commit_hash: string | null;
  status: string;
  created_at: string;
  gerrit_change_number: number | null;
  gerrit_vote_status: string | null;
  findings_total: number;
  findings_high: number;
  findings_medium: number;
  findings_low: number;
  findings_active: number;
  findings_false_positive: number;
  findings_pending_review: number;
}

export interface HistoryResponse {
  items: ScanSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface HistoryParams {
  repository?: string;
  from_date?: string;
  to_date?: string;
  status?: string;
  page?: number;
  page_size?: number;
}

export async function listRepositories(): Promise<string[]> {
  const { data } = await api.get("/history/repositories");
  return data;
}

export async function listHistory(
  params: HistoryParams = {},
): Promise<HistoryResponse> {
  const query: Record<string, string | number> = {};
  if (params.repository) query.repository = params.repository;
  if (params.from_date)
    query.from_date = new Date(params.from_date).toISOString();
  if (params.to_date) query.to_date = new Date(params.to_date).toISOString();
  if (params.status) query.status = params.status;
  if (params.page) query.page = params.page;
  if (params.page_size) query.page_size = params.page_size;
  const { data } = await api.get("/history", { params: query });
  return data;
}
