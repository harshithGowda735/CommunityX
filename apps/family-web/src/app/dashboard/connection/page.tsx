"use client";

import { useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone } from "@/lib/api";

export default function ConnectionPage() {
  const {
    user,
    token,
    relationships,
    activeMotherId,
    setActiveMotherId,
    refreshFamilies,
  } = useFamily();
  const [motherEmail, setMotherEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function requestPairing(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      await apiFetch(
        "/api/v1/families/request",
        {
          method: "POST",
          body: JSON.stringify({ mother_email: motherEmail }),
        },
        token
      );
      setMotherEmail("");
      setNotice("Pairing request sent. Waiting for mother's acceptance.");
      await refreshFamilies();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send pairing request");
    } finally {
      setSubmitting(false);
    }
  }

  async function respondPairing(id: string, action: "accept" | "revoke") {
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiFetch(`/api/v1/families/${id}/${action}`, { method: "POST" }, token);
      setNotice(action === "accept" ? "Pairing accepted." : "Pairing revoked.");
      await refreshFamilies();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Could not ${action} pairing`);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Mother-approved pairing</p>
        <h1 className="mt-1 text-3xl font-semibold">Family connection</h1>
        <p className="mt-1 text-sm text-[#657067]">
          Dashboard access requires an accepted family relationship. Mothers can revoke access at any time.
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

      {user?.role === "son" && (
        <form
          onSubmit={requestPairing}
          className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6"
        >
          <h2 className="text-xl font-semibold">Request pairing with mother</h2>
          <div className="mt-4 flex flex-wrap gap-3">
            <input
              type="email"
              required
              value={motherEmail}
              onChange={(e) => setMotherEmail(e.target.value)}
              placeholder="mother@example.com"
              className="min-w-64 flex-1 rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
            />
            <button
              type="submit"
              disabled={submitting}
              className="rounded-full bg-[#315746] px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
            >
              {submitting ? "Sending..." : "Send request"}
            </button>
          </div>
        </form>
      )}

      <div className="space-y-3">
        {relationships.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
            No family pairing requests yet.
          </div>
        ) : (
          relationships.map((rel) => (
            <article
              key={rel.id}
              className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
            >
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-lg font-semibold text-[#27372f]">
                    {user?.role === "son" ? rel.mother_name : rel.family_name}
                  </h3>
                  <StatusBadge
                    label={rel.status}
                    tone={rel.status === "accepted" ? "green" : rel.status === "pending" ? "amber" : "red"}
                  />
                </div>
                <p className="mt-1 text-xs text-[#657067]">
                  Timezone: {rel.mother_timezone || "Asia/Kolkata"} • Last active:{" "}
                  {formatInTimezone(rel.mother_last_active_at, rel.mother_timezone || "Asia/Kolkata")}
                </p>
              </div>
              <div className="flex gap-2">
                {user?.role === "son" && rel.status === "accepted" && (
                  <button
                    type="button"
                    onClick={() => setActiveMotherId(rel.mother_id)}
                    className={`rounded-full px-4 py-1.5 text-xs font-semibold ${
                      activeMotherId === rel.mother_id
                        ? "bg-[#315746] text-white"
                        : "border border-[#d6ccb8] text-[#315746]"
                    }`}
                  >
                    {activeMotherId === rel.mother_id ? "Active" : "Select"}
                  </button>
                )}
                {user?.role === "mother" && rel.status === "pending" && (
                  <button
                    type="button"
                    onClick={() => respondPairing(rel.id, "accept")}
                    className="rounded-full bg-[#315746] px-4 py-1.5 text-xs font-semibold text-white"
                  >
                    Accept pairing
                  </button>
                )}
                {user?.role === "mother" && rel.status === "accepted" && (
                  <button
                    type="button"
                    onClick={() => respondPairing(rel.id, "revoke")}
                    className="rounded-full bg-[#fbe9e7] px-4 py-1.5 text-xs font-semibold text-[#9c2f24]"
                  >
                    Revoke access
                  </button>
                )}
              </div>
            </article>
          ))
        )}
      </div>
    </div>
  );
}
