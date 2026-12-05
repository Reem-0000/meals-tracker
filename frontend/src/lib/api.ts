import type {
  AnalysisJobResponse,
  AuthConfig,
  CalendarMonthResponse,
  DailyInsight,
  DaySummary,
  MealCategory,
  PhotoAttachment,
  ProfileResponse,
  TokenResponse,
  UserPublic,
  WeightSummary,
} from "../types/api";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";
const TOKEN_KEY = "meals_tracker_token";

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

function safeParseJson(text: string): Record<string, unknown> | null {
  if (!text) return null;
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return null;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError("Network error: unable to reach the server.", 0);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const text = await res.text();
  const data = safeParseJson(text);

  if (!res.ok) {
    if (res.status === 401 && token && !path.startsWith("/api/v1/auth/login")) {
      setStoredToken(null);
      unauthorizedHandler?.();
    }
    const detail = data?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail) && detail[0]?.msg
          ? String(detail[0].msg)
          : `Server error (${res.status})`;
    throw new ApiError(message, res.status);
  }

  if (data === null && text.trim().length > 0) {
    throw new ApiError("Received unexpected non-JSON response from server.", res.status);
  }
  return data as T;
}

export const api = {
  authConfig: () => request<AuthConfig>("/api/v1/auth/config"),
  register: (payload: {
    email: string;
    password: string;
    display_name: string;
    invite_code?: string;
  }) =>
    request<TokenResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request<UserPublic>("/api/v1/auth/me"),

  getProfile: () => request<ProfileResponse>("/api/v1/profile"),
  updateProfile: (payload: Partial<ProfileResponse>) =>
    request<ProfileResponse>("/api/v1/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  getDaySummary: (dateStr: string) => request<DaySummary>(`/api/v1/days/${dateStr}`),
  getCalendarMonth: (year: number, month: number) =>
    request<CalendarMonthResponse>(`/api/v1/days/calendar/${year}/${month}`),

  upsertWeight: (payload: { log_date: string; weight_kg: number; note?: string }) =>
    request<WeightSummary>("/api/v1/weight", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  toggleHabit: (payload: { log_date: string; habit_key: string; completed: boolean }) =>
    request<{ completed: boolean }>("/api/v1/habits/toggle", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteMeal: (mealId: string) =>
    request<void>(`/api/v1/meals/${mealId}`, { method: "DELETE" }),

  analyzeMeal: (payload: {
    log_date: string;
    logged_time: string;
    category: MealCategory;
    text: string;
    photos: PhotoAttachment[];
    meal_id_to_fix?: string | null;
  }) =>
    request<AnalysisJobResponse>("/api/v1/meals/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getAnalysisJob: (jobId: string) => request<AnalysisJobResponse>(`/api/v1/meals/jobs/${jobId}`),

  generateInsights: (dateStr: string) =>
    request<DailyInsight>(`/api/v1/insights/${dateStr}/generate`, {
      method: "POST",
    }),
};
