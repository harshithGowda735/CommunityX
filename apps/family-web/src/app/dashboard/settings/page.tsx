"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

type ConsentResponse = {
  mother_id: string;
  timezone: string;
  can_edit: boolean;
  permissions: Record<string, boolean>;
};

const LABELS: Array<[string, string, string]> = [
  [
    "conversation_transcript_sharing",
    "Conversation transcript sharing",
    "Allows family members to read spoken utterances and Sakhie's responses.",
  ],
  [
    "activity_sharing",
    "Activity sharing",
    "Allows chronological activity summaries to appear on the family timeline.",
  ],
  [
    "reminder_status_sharing",
    "Reminder status sharing",
    "Allows the son to see reminder delivery and acknowledgement states.",
  ],
  [
    "safety_alert_sharing",
    "Safety alert sharing",
    "Allows scam warnings and emergency requests to appear in the Safety centre.",
  ],
  [
    "voice_note_sharing",
    "Voice-note sharing",
    "Allows family voice notes when enabled.",
  ],
];

export default function SettingsPage() {
  const { token, activeMotherId, lastEventTick } = useFamily();
  const [data, setData] = useState<ConsentResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadConsent = useCallback(async () => {
    if (!token || !activeMotherId) return;
    setError(null);
    try {
      const res = await apiFetch<ConsentResponse>(
        `/api/v1/mothers/${activeMotherId}/consent`,
        {},
        token
      );
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load consent preferences");
    }
  }, [token, activeMotherId]);

  useEffect(() => {
    const id = setTimeout(() => {
      void loadConsent();
    }, 0);
    return () => clearTimeout(id);
  }, [loadConsent, lastEventTick]);

  async function togglePermission(key: string, nextVal: boolean) {
    if (!token || !activeMotherId || !data?.can_edit) return;
    setError(null);
    setNotice(null);
    try {
      const updated = await apiFetch<ConsentResponse>(
        `/api/v1/mothers/${activeMotherId}/consent`,
        {
          method: "PUT",
          body: JSON.stringify({ [key]: nextVal }),
        },
        token
      );
      setData(updated);
      setNotice("Consent preference updated and recorded in the audit log.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update consent");
    }
  }

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Consent & settings</h1>
        <p className="mt-3 text-[#657067]">
          Consent controls require a paired mother account. Visit{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to pair.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Mother owns her privacy</p>
        <h1 className="mt-1 text-3xl font-semibold">Preferences & consent</h1>
        <p className="mt-1 text-sm text-[#657067]">
          {data?.can_edit
            ? "You control exactly what your family can see. Every change is audit-logged."
            : "Read-only view. Only the mother may change her privacy and consent permissions."}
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

      {data && (
        <div className="space-y-3">
          {LABELS.map(([key, title, desc]) => {
            const enabled = Boolean(data.permissions[key]);
            return (
              <article
                key={key}
                className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
              >
                <div>
                  <h2 className="text-base font-semibold text-[#27372f]">{title}</h2>
                  <p className="mt-1 text-sm text-[#657067]">{desc}</p>
                </div>
                {data.can_edit ? (
                  <button
                    type="button"
                    onClick={() => togglePermission(key, !enabled)}
                    className={`rounded-full px-4 py-2 text-xs font-semibold ${
                      enabled
                        ? "bg-[#315746] text-white"
                        : "border border-[#d6ccb8] bg-[#f1ede4] text-[#555f57]"
                    }`}
                  >
                    {enabled ? "Enabled" : "Disabled"}
                  </button>
                ) : (
                  <StatusBadge label={enabled ? "Allowed" : "Restricted"} tone={enabled ? "green" : "slate"} />
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
