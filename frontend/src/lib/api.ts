import type {
  ApprovalApplyResponse,
  Health,
  InvestigationDetail,
  InvestigationSummary,
  LoginResponse,
  User,
  Workspace
} from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE ?? "/api").replace(/\/$/, "");
const TOKEN_KEY = "flagsleuth.token";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getToken(): string | null {
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  window.localStorage.removeItem(TOKEN_KEY);
}

function errorDetail(payload: unknown): string {
  if (payload && typeof payload === "object" && "detail" in payload) {
    const detail = (payload as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          item && typeof item === "object" && "msg" in item
            ? String((item as { msg: unknown }).msg)
            : String(item)
        )
        .join("; ");
    }
  }
  return "The request could not be completed.";
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError(
      "The FlagSleuth API is unreachable. Is the backend running on port 8000?",
      0
    );
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    if (response.status === 401 && path !== "/auth/login") {
      clearToken();
      window.dispatchEvent(new Event("flagsleuth:unauthorized"));
    }
    throw new ApiError(errorDetail(payload), response.status);
  }

  return payload as T;
}

export interface CreateInvestigationInput {
  title: string;
  bug_report: string;
}

export const api = {
  login(email: string, password: string): Promise<LoginResponse> {
    return request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password })
    });
  },

  me(): Promise<User> {
    return request<User>("/auth/me");
  },

  health(): Promise<Health> {
    return request<Health>("/health");
  },

  workspace(): Promise<Workspace> {
    return request<Workspace>("/workspace");
  },

  listInvestigations(): Promise<InvestigationSummary[]> {
    return request<InvestigationSummary[]>("/investigations");
  },

  getInvestigation(id: string): Promise<InvestigationDetail> {
    return request<InvestigationDetail>(`/investigations/${id}`);
  },

  createInvestigation(
    input: CreateInvestigationInput
  ): Promise<InvestigationDetail> {
    return request<InvestigationDetail>("/investigations", {
      method: "POST",
      body: JSON.stringify(input)
    });
  },

  decideApproval(
    id: string,
    decision: "approve" | "reject",
    note: string,
    confirm: boolean
  ): Promise<InvestigationDetail> {
    return request<InvestigationDetail>(
      `/investigations/${id}/approval/decision`,
      {
        method: "POST",
        body: JSON.stringify({ decision, note, confirm })
      }
    );
  },

  applyApproval(
    id: string,
    expectedSnapshotHash: string,
    confirm: boolean
  ): Promise<ApprovalApplyResponse> {
    return request<ApprovalApplyResponse>(
      `/investigations/${id}/approval/apply`,
      {
        method: "POST",
        body: JSON.stringify({
          confirm,
          expected_snapshot_hash: expectedSnapshotHash
        })
      }
    );
  }
};
