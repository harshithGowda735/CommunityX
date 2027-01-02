export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_SAKHIE_API_BASE_URL || "http://127.0.0.1:8001"
).replace(/\/$/, "");

export type User = {
  id: string;
  role: "son" | "daughter" | "mother";
  display_name: string;
  email: string | null;
  timezone: string;
  last_active_at: string | null;
  created_at: string;
};

export type FamilyRelationship = {
  id: string;
  mother_id: string;
  family_id: string;
  status: "pending" | "accepted" | "revoked";
  consent_revocable: boolean;
  mother_name: string | null;
  mother_email: string | null;
  mother_timezone: string | null;
  mother_last_active_at: string | null;
  family_name: string | null;
  accepted_at: string | null;
  created_at: string;
};

export type ReminderEvent = {
  id: string;
  reminder_id: string;
  mother_id: string;
  voice_session_id: string | null;
  actor_id: string | null;
  event_type: string;
  note: string | null;
  created_at: string;
};

export type Reminder = {
  id: string;
  mother_id: string;
  created_by_id: string;
  title: string;
  description: string | null;
  category: "food" | "medication" | "water" | "appointments" | "daily_routine" | "custom";
  scheduled_at: string;
  timezone: string;
  recurrence_rule: "none" | "daily" | "weekdays" | "weekly";
  status: "scheduled" | "delivered" | "acknowledged" | "not_completed" | "missed" | "paused" | "cancelled";
  next_delivery_at: string | null;
  delivery_attempts: number;
  last_delivered_at: string | null;
  last_acknowledged_at: string | null;
  medicine_name?: string | null;
  prescribed_dosage?: string | null;
  tablet_quantity?: string | null;
  meal_timing?: "before_food" | "after_food" | "with_food" | null;
  prescription_confirmed?: boolean;
  prescription_instructions?: string | null;
  medicine_taken_confirmed_at?: string | null;
  created_at: string;
  updated_at: string;
  events: ReminderEvent[];
};

export type DashboardSummary = {
  mother: {
    id: string;
    display_name: string;
    timezone: string;
    last_active_at: string | null;
    connection_status: "active" | "offline";
  };
  last_voice_session: {
    id: string;
    voqalize_session_id: string;
    status: string;
    language: string;
    created_at: string;
    ended_at: string | null;
  } | null;
  interactions_today: number;
  recent_conversations_count: number;
  reminders: {
    pending: number;
    completed: number;
    missed: number;
    delivered: number;
    not_completed: number;
  };
  open_safety_alerts: number;
  recent_alerts: Array<{
    id: string;
    title: string;
    severity: string;
    is_simulation: boolean;
    follow_up_needed: boolean;
    created_at: string;
  }>;
  recent_actions: Array<{
    id: string;
    event_type: string;
    summary: string;
    created_at: string;
  }>;
  consent: Record<string, boolean>;
  updated_at: string;
};

export type ActivityEvent = {
  id: string;
  mother_id: string;
  voice_session_id: string | null;
  event_type: string;
  summary: string;
  consent_key: string;
  created_at: string;
};

export type ConversationSession = {
  id: string;
  voqalize_session_id: string;
  status: string;
  language: string;
  created_at: string;
  ended_at: string | null;
  summary: string | null;
  transcript_sharing_enabled: boolean;
  turns: Array<{
    id: string;
    voice_session_id: string;
    speaker: "mother" | "sakhie";
    text: string | null;
    language: string;
    actions: string[];
    created_at: string;
    transcript_restricted: boolean;
  }>;
};

export type SafetyAlert = {
  id: string;
  mother_id: string;
  voice_session_id: string | null;
  alert_type: string;
  severity: "low" | "medium" | "high" | "critical";
  title: string;
  detected_summary: string;
  action_taken: string;
  follow_up_needed: boolean;
  is_simulation: boolean;
  resolved_at: string | null;
  created_at: string;
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // keep default detail
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

export function formatInTimezone(iso: string | null | undefined, tz = "Asia/Kolkata"): string {
  if (!iso) return "—";
  try {
    return new Intl.DateTimeFormat("en-IN", {
      timeZone: tz,
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(iso));
  } catch {
    return new Date(iso).toLocaleString();
  }
}
