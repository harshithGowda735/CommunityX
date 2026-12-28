"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge, severityTone } from "@/components/StatusBadge";
import { apiFetch, DashboardSummary, formatInTimezone } from "@/lib/api";

export default function DashboardPage() {
  const { token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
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

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <p className="text-sm font-medium text-[#a56f32]">Setup required</p>
        <h1 className="mt-1 text-3xl font-semibold">Family overview</h1>
        <p className="mt-3 text-base text-[#657067]">
          No accepted mother pairing yet. Go to{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to send or accept a pairing request.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-[#a56f32]">Today</p>
          <h1 className="mt-1 text-3xl font-semibold text-[#27372f]">
            {summary?.mother.display_name ? `${summary.mother.display_name}'s care overview` : "Family overview"}
          </h1>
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

          <div className="grid gap-5 lg:grid-cols-2">
            <article className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-semibold">Recent activity</h2>
                <Link href="/dashboard/activity" className="text-sm font-medium text-[#315746] underline">
                  View all
                </Link>
              </div>
              {summary.recent_actions.length === 0 ? (
                <p className="mt-4 text-sm text-[#657067]">
                  No authorized activity recorded yet.
                </p>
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
                Total sessions: <strong className="text-[#27372f]">{summary.recent_conversations_count}</strong>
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
