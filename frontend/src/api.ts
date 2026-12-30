import type { DecisionBrief } from "./domain/deliberation";
import type {
  CreateDiscussion,
  DiscussionView,
  RuntimeConfig,
} from "./domain/runtime";

const API_BASE = "/api/v1";

/** Expose the HTTP status and a public error message to the UI. */
export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    let message = `API request failed (${response.status})`;
    try {
      const { detail }: { detail?: unknown } = await response.json();
      // FastAPI returns validation errors in an array. Avoid exposing whole objects with inputs or internal details.
      if (typeof detail === "string" && detail) {
        message = detail;
      } else if (Array.isArray(detail) && typeof detail[0]?.msg === "string") {
        message = detail[0].msg.replace(/^Value error, /, "") || message;
      }
    } catch {
      // Keep the HTTP status when mapping HTML and other non-JSON responses to a general error.
    }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

/** Define request shapes and response types for the versioned REST API in one place. */
export const api = {
  config: () => request<RuntimeConfig>(`${API_BASE}/config`),
  getDiscussion: (id: string) =>
    request<DiscussionView>(`${API_BASE}/discussions/${id}`),
  createDiscussion: (payload: CreateDiscussion) =>
    request<DiscussionView>(`${API_BASE}/discussions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitBrief: (id: string, brief: DecisionBrief) =>
    request<DiscussionView>(`${API_BASE}/discussions/${id}/interventions`, {
      method: "POST",
      body: JSON.stringify({ type: "brief_submission", brief }),
    }),
  submitDecision: (
    id: string,
    action: "accept" | "continue",
    feedback: string,
    targetIssueIds: string[],
  ) =>
    request<DiscussionView>(`${API_BASE}/discussions/${id}/interventions`, {
      method: "POST",
      body: JSON.stringify({
        type: "decision_submission",
        action,
        feedback,
        target_issue_ids: targetIssueIds,
      }),
    }),
  stopDiscussion: (id: string) =>
    request<DiscussionView>(`${API_BASE}/discussions/${id}/interventions`, {
      method: "POST",
      body: JSON.stringify({ type: "stop_request" }),
    }),
  deleteDiscussion: (id: string) =>
    request<void>(`${API_BASE}/discussions/${id}`, {
      method: "DELETE",
    }),
};
