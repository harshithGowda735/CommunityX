"use client";

import { useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { API_BASE_URL, apiFetch, formatInTimezone } from "@/lib/api";

type PairingCodeResponse = {
  pairing_code: string;
  mother_display_name: string;
  caregiver_name: string;
  caregiver_role: string;
  expires_at: string;
};

export default function ConnectionPage() {
  const {
    user,
    token,
    relationships,
    activeMotherId,
    setActiveMotherId,
    refreshFamilies,
  } = useFamily();
  const isCaregiver = user?.role === "son" || user?.role === "daughter";

  const [motherName, setMotherName] = useState("Amma");
  const [qrData, setQrData] = useState<PairingCodeResponse | null>(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function generateQr(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setGenerating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<PairingCodeResponse>(
        "/api/v1/families/pairing-code",
        {
          method: "POST",
          body: JSON.stringify({ mother_display_name: motherName.trim() || "Amma" }),
        },
        token
      );
      setQrData(res);
      setNotice("QR code generated. Scan it on your mother's Android phone—no email or password needed.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate QR code");
    } finally {
      setGenerating(false);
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

  const qrPayload = qrData
    ? JSON.stringify({
        type: "sakhie_pair",
        pairing_code: qrData.pairing_code,
        api_base_url: API_BASE_URL,
      })
    : "";

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">One-scan setup</p>
        <h1 className="mt-1 text-3xl font-semibold">Connect mother&apos;s phone</h1>
        <p className="mt-1 text-sm text-[#657067]">
          Generate a secure one-time QR code. When your mother&apos;s Android app scans it, her phone connects automatically with no email or password required.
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

      {isCaregiver && (
        <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6">
          <h2 className="text-xl font-semibold">Generate pairing QR code</h2>
          <form onSubmit={generateQr} className="mt-4 flex flex-wrap gap-3">
            <input
              type="text"
              required
              value={motherName}
              onChange={(e) => setMotherName(e.target.value)}
              placeholder="Mother's name (e.g., Amma)"
              className="min-w-64 flex-1 rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
            />
            <button
              type="submit"
              disabled={generating}
              className="rounded-full bg-[#315746] px-6 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
            >
              {generating ? "Generating..." : qrData ? "Regenerate QR" : "Generate QR code"}
            </button>
          </form>

          {qrData && (
            <div className="mt-6 flex flex-col items-center gap-4 rounded-2xl bg-[#fbf8f1] p-6 sm:flex-row sm:items-start">
              <div className="rounded-2xl border border-[#e4dccb] bg-white p-4">
                <QRCodeSVG value={qrPayload} size={180} bgColor="#ffffff" fgColor="#27372f" />
              </div>
              <div className="space-y-2 text-sm text-[#555f57]">
                <p className="text-base font-semibold text-[#27372f]">
                  Scan this from your mother&apos;s Android app
                </p>
                <p>
                  Paired as: <strong>{qrData.mother_display_name}</strong> • Caller voice name:{" "}
                  <strong>{qrData.caregiver_name}</strong> ({qrData.caregiver_role})
                </p>
                <p>
                  One-time code:{" "}
                  <code className="rounded bg-[#efe9dc] px-2 py-0.5 font-mono text-xs text-[#27372f]">
                    {qrData.pairing_code}
                  </code>
                </p>
                <p className="text-xs text-[#657067]">
                  Expires at {new Date(qrData.expires_at).toLocaleTimeString()} (valid for 15 minutes, single use).
                </p>
              </div>
            </div>
          )}
        </section>
      )}

      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-[#27372f]">Connected family relationships</h2>
        {relationships.filter((r) => r.status !== "revoked").length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
            No paired phones yet. Generate a QR code above to connect your mother&apos;s Android phone.
          </div>
        ) : (
          relationships
            .filter((r) => r.status !== "revoked")
            .map((rel) => (
            <article
              key={rel.id}
              className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
            >
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-lg font-semibold text-[#27372f]">
                    {isCaregiver ? rel.mother_name : rel.family_name}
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
                {isCaregiver && rel.status === "accepted" && (
                  <>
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
                    <button
                      type="button"
                      onClick={() => respondPairing(rel.id, "revoke")}
                      className="rounded-full bg-[#fbe9e7] px-3 py-1.5 text-xs font-semibold text-[#9c2f24]"
                    >
                      Remove
                    </button>
                  </>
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
