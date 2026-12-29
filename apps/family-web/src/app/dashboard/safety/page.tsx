"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { severityTone, StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone, SafetyAlert } from "@/lib/api";

export default function SafetyPage() {
  const { user, token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [alerts, setAlerts] = useState<SafetyAlert[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAlerts = useCallback(async () => {
    if (!token || !activeMotherId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<SafetyAlert[]>(
        `/api/v1/safety/alerts?mother_id=${activeMotherId}`,
        {},
        token
      );
      setAlerts(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load safety alerts");
    } finally {
      setLoading(false);
    }
  }, [token, activeMotherId]);

  useEffect(() => {
    const id = setTimeout(() => {
      void loadAlerts();
    }, 0);
    return () => clearTimeout(id);
  }, [loadAlerts, lastEventTick]);

  async function resolveAlert(id: string) {
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiFetch(`/api/v1/safety/alerts/${id}/resolve`, { method: "POST" }, token);
      setNotice("Safety alert marked resolved.");
      await loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resolve alert");
    }
  }

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Safety centre</h1>
        <p className="mt-3 text-[#657067]">
          Pair with a mother account in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to monitor safety alerts.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Protection & follow-up</p>
        <h1 className="mt-1 text-3xl font-semibold">Safety centre</h1>
        <p className="mt-1 text-sm text-[#657067]">
          Sakhie never accesses real OTPs, intercepts SMS, or initiates financial transactions. Simulated demo alerts are explicitly labeled.
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-[#ecc2bd] bg-[#fbe9e7] px-4 py-3 text-sm text-[#9c2f24]">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-2xl border border-[#c4decb] bg-[#e3f0e7] px-4 py-3 text-sm text-[#235038]">
          {notice}
        </div>
      )}

      <div className="space-y-4">
        {loading && alerts.length === 0 ? (
          <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading safety alerts...</div>
        ) : alerts.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
            No safety alerts have been recorded.
          </div>
        ) : (
          alerts.map((al) => (
            <article key={al.id} className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-semibold text-[#27372f]">{al.title}</h2>
                    <StatusBadge label={al.severity} tone={severityTone(al.severity)} />
                    {al.is_simulation && <StatusBadge label="Simulation" tone="amber" />}
                    {al.resolved_at && <StatusBadge label="Resolved" tone="green" />}
                  </div>
                  <p className="mt-1 text-xs text-[#657067]">
                    {al.alert_type.replaceAll("_", " ")} • {formatInTimezone(al.created_at, activeMotherTimezone)}
                  </p>
                </div>
                {(user?.role === "son" || user?.role === "daughter") && !al.resolved_at && (
                  <button
                    type="button"
                    onClick={() => resolveAlert(al.id)}
                    className="rounded-full bg-[#315746] px-4 py-1.5 text-xs font-semibold text-white"
                  >
                    Mark followed up
                  </button>
                )}
              </div>
              <div className="mt-4 grid gap-3 text-sm md:grid-cols-2">
                <div className="rounded-2xl bg-[#fbf8f1] p-4">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#657067]">
                    What Sakhie detected
                  </p>
                  <p className="mt-1 text-[#27372f]">{al.detected_summary}</p>
                </div>
                <div className="rounded-2xl bg-[#fbf8f1] p-4">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#657067]">
                    Action taken
                  </p>
                  <p className="mt-1 text-[#27372f]">{al.action_taken}</p>
                </div>
              </div>
              <p className="mt-3 text-xs text-[#657067]">
                Family follow-up needed: <strong>{al.follow_up_needed ? "Yes" : "No"}</strong>
              </p>
            </article>
          ))
        )}
      </div>
    </div>
  );
}
