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
    "Allows family members to read spoken utterances and responses.",
  ],
  [
    "activity_sharing",
    "Activity sharing",
    "Allows chronological activity summaries to appear on the family timeline.",
  ],
  [
    "reminder_status_sharing",
    "Reminder status sharing",
    "Allows the son or daughter to see reminder delivery and acknowledgement states.",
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
  [
    "memory_sharing",
    "Long-term memory sharing",
    "Allows your mother's confirmed, shared memories to appear in the Memories tab.",
  ],
];

export default function SettingsPage() {
  const { user, token, activeMotherId, lastEventTick, updateProfile } = useFamily();
  const isCaregiver = user?.role === "son" || user?.role === "daughter";

  const [displayName, setDisplayName] = useState(user?.display_name || "");
  const [role, setRole] = useState<"son" | "daughter">(
    user?.role === "daughter" ? "daughter" : "son"
  );
  const [savingProfile, setSavingProfile] = useState(false);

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

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setSavingProfile(true);
    setError(null);
    setNotice(null);
    try {
      await updateProfile({ display_name: displayName.trim(), role });
      setNotice(
        `Saved. Calls to your mother will now speak "${displayName.trim()}" (${role}).`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update profile");
    } finally {
      setSavingProfile(false);
    }
  }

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

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Identity & privacy</p>
        <h1 className="mt-1 text-3xl font-semibold">Settings & consent</h1>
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

      {isCaregiver && (
        <form
          onSubmit={saveProfile}
          className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6 space-y-4"
        >
          <div>
            <h2 className="text-xl font-semibold text-[#27372f]">Your voice & dashboard identity</h2>
            <p className="mt-1 text-sm text-[#657067]">
              When your mother talks on her phone, the assistant will say <strong>your name</strong> instead of &ldquo;Sakhie&rdquo;.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-[#27372f]">Your name</label>
              <input
                type="text"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-[#27372f]">I am her</label>
              <div className="mt-1 grid grid-cols-2 gap-2">
                {(["son", "daughter"] as const).map((option) => (
                  <button
                    key={option}
                    type="button"
                    onClick={() => setRole(option)}
                    className={`rounded-xl border px-3 py-2.5 text-sm font-semibold capitalize transition ${
                      role === option
                        ? "border-[#315746] bg-[#315746] text-white"
                        : "border-[#d6ccb8] bg-white text-[#27372f] hover:bg-[#fbf8f1]"
                    }`}
                  >
                    {option}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <button
            type="submit"
            disabled={savingProfile}
            className="rounded-full bg-[#315746] px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {savingProfile ? "Saving..." : "Save name & role"}
          </button>
        </form>
      )}

      {!activeMotherId ? (
        <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
          <h2 className="text-xl font-semibold">Mother&apos;s consent preferences</h2>
          <p className="mt-2 text-sm text-[#657067]">
            Consent controls appear after scanning the QR code in{" "}
            <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
              Connection
            </Link>
            .
          </p>
        </section>
      ) : (
        data && (
          <div className="space-y-3">
            <h2 className="text-xl font-semibold text-[#27372f]">Mother&apos;s consent preferences</h2>
            <p className="text-sm text-[#657067]">
              {data.can_edit
                ? "You control exactly what your family can see. Every change is audit-logged."
                : "Read-only view. Only the mother may change her privacy and consent permissions."}
            </p>
            {LABELS.map(([key, title, desc]) => {
              const enabled = Boolean(data.permissions[key]);
              return (
                <article
                  key={key}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
                >
                  <div>
                    <h3 className="text-base font-semibold text-[#27372f]">{title}</h3>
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
        )
      )}
    </div>
  );
}
