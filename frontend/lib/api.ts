import type {
  BrandCreate,
  BrandOut,
  CostReport,
  OpportunityDetailOut,
  OpportunityListOut,
  OpportunityStatus,
  Stats,
  TokenOut,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const TOKEN_KEY = "trendsync_token";
const EMAIL_KEY = "trendsync_email";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setSession(token: string, email: string): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(EMAIL_KEY, email);
}

export function getEmail(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(EMAIL_KEY);
}

export function clearSession(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(EMAIL_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
  }
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(0, "Can't reach the server — is the backend running?");
  }

  if (res.status === 401 && typeof window !== "undefined" && !path.startsWith("/auth/")) {
    clearSession();
    window.location.href = "/login";
    throw new ApiError(401, "Session expired");
  }

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (Array.isArray(body.detail) && body.detail[0]?.msg) detail = body.detail[0].msg;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }

  return res.json() as Promise<T>;
}

/* ---------- auth ---------- */

export function login(email: string, password: string): Promise<TokenOut> {
  return apiFetch("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
}

export function register(email: string, password: string, brand: BrandCreate): Promise<TokenOut> {
  return apiFetch("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password, brand }),
  });
}

/* ---------- opportunities ---------- */

export function listOpportunities(params: {
  status?: OpportunityStatus;
  skip?: number;
  limit?: number;
}): Promise<OpportunityListOut> {
  const qs = new URLSearchParams();
  if (params.status) qs.set("status", params.status);
  qs.set("skip", String(params.skip ?? 0));
  qs.set("limit", String(params.limit ?? 20));
  return apiFetch(`/opportunities?${qs}`);
}

export function getOpportunity(id: string): Promise<OpportunityDetailOut> {
  return apiFetch(`/opportunities/${id}`);
}

export function markSeen(id: string): Promise<{ message: string }> {
  return apiFetch(`/opportunities/${id}/seen`, { method: "POST" });
}

export function submitFeedback(id: string, feedback: "up" | "down"): Promise<{ message: string }> {
  return apiFetch(`/opportunities/${id}/feedback`, {
    method: "POST",
    body: JSON.stringify({ feedback }),
  });
}

export function updateOpportunityStatus(
  id: string,
  status: OpportunityStatus,
): Promise<OpportunityDetailOut> {
  return apiFetch(`/opportunities/${id}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

/* ---------- brand ---------- */

export function getMyBrand(): Promise<BrandOut> {
  return apiFetch("/brands/me");
}

export function updateMyBrand(changes: Partial<BrandCreate>): Promise<BrandOut> {
  return apiFetch("/brands/me", { method: "PATCH", body: JSON.stringify(changes) });
}

/* ---------- admin ---------- */

export function getStats(): Promise<Stats> {
  return apiFetch("/admin/stats");
}

export function getCostReport(windowDays: number): Promise<CostReport> {
  return apiFetch(`/admin/cost-report?window_days=${windowDays}`);
}
