"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { MeetMagaCard } from "@/components/MeetMagaCard";
import { StatusBadge, severityTone } from "@/components/StatusBadge";
import { apiFetch, DashboardSummary, formatInTimezone } from "@/lib/api";

function getTimeGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function ReminderChart({
  pending,
  delivered,
  completed,
  missed,
}: {
  pending: number;
  delivered: number;
  completed: number;
  missed: number;
}) {
  const bars = [
    { label: "Scheduled", value: Math.max(pending - delivered, 0), color: "#c9973e" },
    { label: "Delivered", value: delivered, color: "#e9bb73" },
    { label: "Completed", value: completed, color: "#315746" },
    { label: "Missed / Not done", value: missed, color: "#b84b3e" },
  ];
  const total = bars.reduce((sum, b) => sum + b.value, 0);
  const maxVal = Math.max(...bars.map((b) => b.value), 1);
  const completionPct = total > 0 ? Math.round((completed / total) * 100) : 0;
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (completionPct / 100) * circumference;

  return (
    <article className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold text-[#27372f]">Reminders overview graph</h2>
          <p className="text-xs text-[#657067]">
            Live breakdown from PostgreSQL ({total} total reminder{total === 1 ? "" : "s"})
          </p>
        </div>
        <Link href="/dashboard/reminders" className="text-sm font-medium text-[#315746] underline">
          Manage reminders
        </Link>
      </div>

      <div className="mt-6 grid items-center gap-6 md:grid-cols-[150px_1fr]">
        {/* Completion ring */}
        <div className="flex flex-col items-center">
          <svg width="120" height="120" viewBox="0 0 120 120" className="-rotate-90">
            <circle cx="60" cy="60" r={radius} fill="none" stroke="#efe9dc" strokeWidth="12" />
            <circle
              cx="60"
              cy="60"
              r={radius}
              fill="none"
              stroke="#315746"
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={dashOffset}
            />
          </svg>
          <p className="-mt-[74px] text-2xl font-semibold text-[#27372f]">{completionPct}%</p>
          <p className="mt-10 text-xs text-[#657067]">Acknowledged</p>
        </div>

        {/* Horizontal bar graph */}
        <div className="space-y-3.5">
          {bars.map((bar) => {
            const widthPct = total > 0 ? Math.max((bar.value / maxVal) * 100, bar.value > 0 ? 8 : 0) : 0;
            return (
              <div key={bar.label} className="space-y-1">
                <div className="flex justify-between text-sm">
                  <span className="font-medium text-[#27372f]">{bar.label}</span>
                  <span className="font-semibold text-[#555f57]">{bar.value}</span>
                </div>
                <div className="h-3.5 w-full overflow-hidden rounded-full bg-[#efe9dc]">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{ width: `${widthPct}%`, backgroundColor: bar.color }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </article>
  );
}

export default function DashboardPage() {
  const { user, token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !activeMotherId) return;
    let active = true;
    apiFetch<DashboardSummary>(`/api/v1/dashboard/summary?mother_id=${activeMotherId}`, {}, token)
      .then((res) => {
        if (active) {
          setSummary(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load summary");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, activeMotherId, lastEventTick]);

  const greeting = `${getTimeGreeting()}, ${user?.display_name || "family"}`;

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <p className="text-sm font-medium text-[#a56f32]">{greeting}</p>
        <h1 className="mt-1 text-3xl font-semibold">Connect your mother&apos;s phone</h1>
        <p className="mt-3 text-base text-[#657067]">
          Generate a QR code in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          and scan it on your mother&apos;s Android phone—no email or password required.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-[#a56f32]">{greeting}</p>
          <h1 className="mt-1 text-3xl font-semibold text-[#27372f]">
            {summary?.mother.display_name ? `${summary.mother.display_name}'s care overview` : "Family overview"}
          </h1>
          {user && (
            <p className="mt-1 text-xs text-[#657067]">
              Voice assistant introduces itself as <strong>{user.display_name}</strong> ({user.role}).{" "}
              <Link href="/dashboard/settings" className="font-medium text-[#315746] underline">
                Change name / role
              </Link>
            </p>
          )}
        </div>
        {summary && (
          <StatusBadge
            label={summary.mother.connection_status === "active" ? "In voice session" : "Offline"}
            tone={summary.mother.connection_status === "active" ? "green" : "slate"}
          />
        )}
      </header>

      {error && (
        <div className="rounded-2xl border border-[#ecc2bd] bg-[#fbe9e7] px-5 py-4 text-sm text-[#9c2f24]">
          {error}
        </div>
      )}

      {loading && !summary && (
        <div className="rounded-2xl bg-[#fffdf8] p-8 text-[#657067]">Loading live overview...</div>
      )}

      {summary && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
              <p className="text-sm text-[#657067]">Last active</p>
              <p className="mt-2 text-lg font-semibold text-[#27372f]">
                {formatInTimezone(summary.mother.last_active_at, activeMotherTimezone)}
              </p>
              <p className="mt-1 text-xs text-[#657067]">Timezone: {summary.mother.timezone}</p>
            </article>
            <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
              <p className="text-sm text-[#657067]">Pending reminders</p>
              <p className="mt-2 text-3xl font-semibold text-[#a56f32]">{summary.reminders.pending}</p>
              <p className="mt-1 text-xs text-[#657067]">{summary.reminders.delivered} awaiting acknowledgement</p>
            </article>
            <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
              <p className="text-sm text-[#657067]">Completed reminders</p>
              <p className="mt-2 text-3xl font-semibold text-[#315746]">{summary.reminders.completed}</p>
              <p className="mt-1 text-xs text-[#657067]">Explicitly acknowledged by mother</p>
            </article>
            <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
              <p className="text-sm text-[#657067]">Missed / not completed</p>
              <p className="mt-2 text-3xl font-semibold text-[#9c2f24]">{summary.reminders.missed}</p>
              <p className="mt-1 text-xs text-[#657067]">
                {summary.open_safety_alerts} open safety alert{summary.open_safety_alerts === 1 ? "" : "s"}
              </p>
            </article>
          </div>

          <MeetMagaCard
            motherName={summary.mother.display_name}
            connectionStatus={summary.mother.connection_status}
            lastSessionLanguage={summary.last_voice_session?.language}
            lastSessionStatus={summary.last_voice_session?.status}
            transcriptAllowed={Boolean(summary.consent?.conversation_transcript_sharing)}
            lastUpdatedText={
              summary.mother.last_active_at
                ? formatInTimezone(summary.mother.last_active_at, activeMotherTimezone)
                : null
            }
          />

          <ReminderChart
            pending={summary.reminders.pending}
            delivered={summary.reminders.delivered}
            completed={summary.reminders.completed}
            missed={summary.reminders.missed}
          />

          <div className="grid gap-5 lg:grid-cols-2">
            <article className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-semibold">Recent activity</h2>
                <Link href="/dashboard/activity" className="text-sm font-medium text-[#315746] underline">
                  View all
                </Link>
              </div>
              {summary.recent_actions.length === 0 ? (
                <p className="mt-4 text-sm text-[#657067]">No authorized activity recorded yet.</p>
              ) : (
                <ul className="mt-4 space-y-3">
                  {summary.recent_actions.map((item) => (
                    <li key={item.id} className="rounded-2xl bg-[#fbf8f1] px-4 py-3">
                      <p className="text-sm font-medium text-[#27372f]">{item.summary}</p>
                      <p className="mt-1 text-xs text-[#657067]">
                        {formatInTimezone(item.created_at, activeMotherTimezone)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </article>

            <article className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-semibold">Safety & voice session</h2>
                <Link href="/dashboard/safety" className="text-sm font-medium text-[#315746] underline">
                  Safety centre
                </Link>
              </div>

              <div className="mt-4 rounded-2xl bg-[#fbf8f1] p-4">
                <p className="text-xs font-medium uppercase tracking-wide text-[#657067]">
                  Last voice session
                </p>
                {summary.last_voice_session ? (
                  <div className="mt-2 space-y-1 text-sm">
                    <p className="font-medium text-[#27372f]">
                      {formatInTimezone(summary.last_voice_session.created_at, activeMotherTimezone)}
                    </p>
                    <p className="text-[#657067]">
                      Status: {summary.last_voice_session.status} • Language: {summary.last_voice_session.language}
                    </p>
                  </div>
                ) : (
                  <p className="mt-2 text-sm text-[#657067]">No voice sessions recorded yet.</p>
                )}
              </div>

              <p className="mt-5 text-sm text-[#657067]">
                Interactions today: <strong className="text-[#27372f]">{summary.interactions_today}</strong> •
                Total sessions: <strong className="text-[#27372f]">{summary.recent_conversations_count}</strong> •
                Memory sharing:{" "}
                <Link href="/dashboard/memories" className="font-semibold text-[#315746] underline">
                  {summary.consent.memory_sharing ? "Shared" : "Private"}
                </Link>
              </p>

              {summary.recent_alerts.length > 0 && (
                <ul className="mt-4 space-y-2">
                  {summary.recent_alerts.map((al) => (
                    <li key={al.id} className="flex items-center justify-between gap-3 rounded-xl bg-[#fbf8f1] px-3 py-2.5">
                      <span className="text-sm text-[#27372f]">
                        {al.is_simulation ? "[SIM] " : ""}
                        {al.title}
                      </span>
                      <StatusBadge label={al.severity} tone={severityTone(al.severity)} />
                    </li>
                  ))}
                </ul>
              )}
            </article>
          </div>
        </>
      )}
    </div>
  );
}
