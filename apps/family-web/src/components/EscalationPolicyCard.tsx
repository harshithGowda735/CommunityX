"use client";

import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone } from "@/lib/api";

interface EscalationPolicy {
  mother_id: string;
  enabled: boolean;
  escalation_delay_minutes: number;
  quiet_hours_start: string;
  quiet_hours_end: string;
  max_attempts: number;
  calling_consent: boolean;
  opted_out: boolean;
  real_provider_configured: boolean;
}

interface CallAttempt {
  id: string;
  reminder_id: string;
  provider: string;
  is_simulation: boolean;
  status: string;
  attempt_number: number;
  block_reason: string | null;
  mother_response: string | null;
  created_at: string;
}

export function EscalationPolicyCard({
  motherId,
  token,
  timezone,
  canEdit,
  tick,
}: {
  motherId: string;
  token: string;
  timezone: string;
  canEdit: boolean;
  tick: number;
}) {
  const [policy, setPolicy] = useState<EscalationPolicy | null>(null);
  const [attempts, setAttempts] = useState<CallAttempt[]>([]);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [p, a] = await Promise.all([
        apiFetch<EscalationPolicy>(`/api/v1/calling/policy?mother_id=${motherId}`, {}, token),
        apiFetch<{ items: CallAttempt[] }>(`/api/v1/calling/attempts?mother_id=${motherId}`, {}, token),
      ]);
      setPolicy(p);
      setAttempts(a.items || []);
    } catch {
      // Quietly omit if offline
    }
  }, [motherId, token]);

  useEffect(() => {
    const id = setTimeout(() => {
      void load();
    }, 0);
    return () => clearTimeout(id);
  }, [load, tick]);

  async function toggleEnabled() {
    if (!policy || !canEdit) return;
    setSaving(true);
    setMsg(null);
    try {
      const updated = await apiFetch<EscalationPolicy>(
        `/api/v1/calling/policy?mother_id=${motherId}`,
        { method: "PUT", body: JSON.stringify({ enabled: !policy.enabled }) },
        token
      );
      setPolicy(updated);
      setMsg("Escalation policy updated.");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Could not update policy");
    } finally {
      setSaving(false);
    }
  }

  if (!policy) return null;

  return (
    <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-semibold text-[#27372f]">Optional call escalation</h2>
        <StatusBadge
          label={policy.real_provider_configured ? "Provider active" : "Simulation / disabled"}
          tone="amber"
        />
      </div>
      <p className="text-xs text-[#657067]">
        Real PSTN reminder calls stay disabled until an approved Indian telephony provider, credentials, and explicit mother consent are configured.
      </p>
      <div className="grid gap-2 text-xs text-[#4b574f]">
        <div className="flex justify-between">
          <span>Delay before escalation</span>
          <span className="font-medium">{policy.escalation_delay_minutes} min</span>
        </div>
        <div className="flex justify-between">
          <span>Quiet hours</span>
          <span className="font-medium">{policy.quiet_hours_start} – {policy.quiet_hours_end}</span>
        </div>
        <div className="flex justify-between">
          <span>Max attempts</span>
          <span className="font-medium">{policy.max_attempts}</span>
        </div>
        <div className="flex justify-between">
          <span>Mother calling consent</span>
          <span className="font-medium">{policy.calling_consent ? "Granted" : "Not granted"}</span>
        </div>
        <div className="flex justify-between">
          <span>Opted out</span>
          <span className="font-medium">{policy.opted_out ? "Yes" : "No"}</span>
        </div>
      </div>
      {canEdit && (
        <button
          type="button"
          disabled={saving}
          onClick={toggleEnabled}
          className="rounded-full border border-[#315746] px-4 py-1.5 text-xs font-semibold text-[#315746]"
        >
          {policy.enabled ? "Disable escalation policy" : "Enable escalation policy"}
        </button>
      )}
      {msg && <p className="text-xs text-[#315746]">{msg}</p>}
      {attempts.length > 0 && (
        <div className="pt-2 border-t border-[#ece5d6]">
          <p className="text-xs font-semibold text-[#315746] mb-1.5">Recent call attempts</p>
          <ul className="space-y-1.5">
            {attempts.slice(0, 4).map((at) => (
              <li key={at.id} className="rounded-xl bg-[#fbf8f1] p-2 text-[11px] text-[#4b574f]">
                <div className="flex items-center gap-1.5 font-semibold">
                  <span>{at.status.replaceAll("_", " ")}</span>
                  {at.is_simulation && <span className="text-[#a56f32]">(Simulation)</span>}
                </div>
                {at.block_reason && <p>{at.block_reason}</p>}
                {at.mother_response && <p>Response: {at.mother_response.replaceAll("_", " ")}</p>}
                <p className="text-[#657067]">{formatInTimezone(at.created_at, timezone)}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
