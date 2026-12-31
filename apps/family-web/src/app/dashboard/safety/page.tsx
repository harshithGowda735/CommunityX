"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { severityTone, StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone } from "@/lib/api";

interface FollowUpAnswer {
  question_id: string;
  answer_redacted: string;
  answered_at: string;
}

interface SafetyIncident {
  id: string;
  alert_type: string;
  severity: "low" | "medium" | "high" | "critical";
  risk_category: string | null;
  title: string;
  detected_summary: string;
  action_taken: string;
  recommended_action: string | null;
  indicators: string[];
  evidence_provenance: string;
  detection_confidence: string;
  source_app: string | null;
  redacted_snippet: string | null;
  follow_up_answers: FollowUpAnswer[];
  incident_status: string;
  is_simulation: boolean;
  warning_acknowledged_at: string | null;
  resolved_at: string | null;
  created_at: string;
}

export default function SafetyPage() {
  const { user, token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [incidents, setIncidents] = useState<SafetyIncident[]>([]);
  const [restricted, setRestricted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadIncidents = useCallback(async () => {
    if (!token || !activeMotherId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<{ items: SafetyIncident[]; consent_restricted: boolean }>(
        `/api/v1/safety/incidents?mother_id=${activeMotherId}`,
        {},
        token
      );
      setIncidents(data.items || []);
      setRestricted(Boolean(data.consent_restricted));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load safety incidents");
    } finally {
      setLoading(false);
    }
  }, [token, activeMotherId]);

  useEffect(() => {
    const id = setTimeout(() => {
      void loadIncidents();
    }, 0);
    return () => clearTimeout(id);
  }, [loadIncidents, lastEventTick]);

  async function resolveAlert(id: string) {
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiFetch(`/api/v1/safety/incidents/${id}/resolve`, { method: "POST" }, token);
      setNotice("Safety incident marked resolved.");
      await loadIncidents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resolve incident");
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
          Sakhie never reads real OTPs, deletes SMS, opens suspicious links, or automates payments. Notification monitoring is opt-in and redacts sensitive codes on-device.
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

      {restricted ? (
        <div className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8 text-sm text-[#657067]">
          Safety alert sharing is currently turned off by your mother in her privacy preferences.
        </div>
      ) : (
        <div className="space-y-4">
          {loading && incidents.length === 0 ? (
            <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading safety incidents...</div>
          ) : incidents.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
              No safety incidents have been recorded.
            </div>
          ) : (
            incidents.map((al) => (
              <article key={al.id} className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-lg font-semibold text-[#27372f]">{al.title}</h2>
                      <StatusBadge label={al.severity} tone={severityTone(al.severity)} />
                      <StatusBadge label={al.incident_status.replaceAll("_", " ")} tone="slate" />
                      {al.is_simulation && <StatusBadge label="Simulation" tone="amber" />}
                      {al.resolved_at && <StatusBadge label="Resolved" tone="green" />}
                    </div>
                    <p className="mt-1 text-xs text-[#657067]">
                      {(al.risk_category || al.alert_type).replaceAll("_", " ")}
                      {al.source_app ? ` • ${al.source_app}` : ""}
                      {" • "}provenance: {al.evidence_provenance.replaceAll("_", " ")}
                      {" • "}
                      {formatInTimezone(al.created_at, activeMotherTimezone)}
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

                <p className="mt-3 text-sm text-[#39463e]">{al.detected_summary}</p>
                {al.redacted_snippet && (
                  <p className="mt-2 rounded-xl bg-[#f7f2e6] px-3 py-2 text-xs text-[#4b574f]">
                    Redacted evidence: {al.redacted_snippet}
                  </p>
                )}
                {al.indicators && al.indicators.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {al.indicators.map((ind) => (
                      <span
                        key={ind}
                        className="rounded-full border border-[#e4dccb] bg-[#fdfaf2] px-2.5 py-0.5 text-[11px] text-[#5e6961]"
                      >
                        {ind.replaceAll("_", " ")}
                      </span>
                    ))}
                  </div>
                )}
                <p className="mt-3 text-xs text-[#556159]">
                  <strong>Advice delivered:</strong> {al.recommended_action || al.action_taken}
                </p>
                {al.warning_acknowledged_at && (
                  <p className="mt-1 text-xs text-[#235038]">
                    Warning acknowledged by mother at {formatInTimezone(al.warning_acknowledged_at, activeMotherTimezone)}
                  </p>
                )}
                {al.follow_up_answers && al.follow_up_answers.length > 0 && (
                  <div className="mt-3 rounded-2xl border border-[#e8e0cf] bg-[#fbf8f0] p-3">
                    <p className="text-xs font-semibold text-[#315746]">Follow-up answers (redacted)</p>
                    <ul className="mt-1 space-y-1 text-xs text-[#4b574f]">
                      {al.follow_up_answers.map((ans, idx) => (
                        <li key={`${ans.question_id}-${idx}`}>
                          • {ans.answer_redacted}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            ))
          )}
        </div>
      )}
    </div>
  );
}
