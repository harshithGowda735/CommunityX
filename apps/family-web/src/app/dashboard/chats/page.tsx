"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ConversationSession, formatInTimezone } from "@/lib/api";

type ConversationsResponse = {
  items: ConversationSession[];
  page: number;
  page_size: number;
  total: number;
  transcript_sharing_enabled: boolean;
};

export default function ChatsPage() {
  const { token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [data, setData] = useState<ConversationsResponse | null>(null);
  const [language, setLanguage] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !activeMotherId) return;
    let active = true;
    const params = new URLSearchParams({ mother_id: activeMotherId, page_size: "15" });
    if (language) params.set("language", language);
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);
    apiFetch<ConversationsResponse>(`/api/v1/conversations?${params.toString()}`, {}, token)
      .then((res) => {
        if (active) {
          setData(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load conversations");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, activeMotherId, language, dateFrom, dateTo, lastEventTick]);

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Conversations</h1>
        <p className="mt-3 text-[#657067]">
          Pair with a mother account in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to view consent-authorized sessions.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Consent-gated history</p>
        <h1 className="mt-1 text-3xl font-semibold">Conversations</h1>
        <p className="mt-1 text-sm text-[#657067]">
          When transcript sharing is off, only permitted session metadata is displayed. No audio recordings are stored here.
        </p>
      </header>

      <div className="flex flex-wrap gap-3 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-4">
        <select
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className="rounded-xl border border-[#d6ccb8] bg-white px-3 py-2 text-sm"
        >
          <option value="">All languages</option>
          <option value="en-IN">English (India)</option>
          <option value="kn">Kannada</option>
          <option value="hi">Hindi</option>
        </select>
        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="rounded-xl border border-[#d6ccb8] bg-white px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={dateTo}
          onChange={(e) => setDateTo(e.target.value)}
          className="rounded-xl border border-[#d6ccb8] bg-white px-3 py-2 text-sm"
        />
      </div>

      {error && (
        <div className="rounded-2xl border border-[#ecc2bd] bg-[#fbe9e7] px-4 py-3 text-sm text-[#9c2f24]">
          {error}
        </div>
      )}

      {data && !data.transcript_sharing_enabled && (
        <div className="rounded-2xl border border-[#edd2a0] bg-[#fbf0da] px-5 py-3 text-sm text-[#8d5818]">
          Transcript sharing is currently disabled by the mother&apos;s consent preferences. Only session metadata is visible.
        </div>
      )}

      <div className="space-y-4">
        {loading && !data ? (
          <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading conversations...</div>
        ) : data && data.items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
            No conversations match your current filters.
          </div>
        ) : (
          data?.items.map((sess) => (
            <article key={sess.id} className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-base font-semibold text-[#27372f]">
                    {formatInTimezone(sess.created_at, activeMotherTimezone)}
                  </p>
                  <p className="text-xs text-[#657067]">
                    Session {sess.voqalize_session_id} • Language: {sess.language}
                  </p>
                </div>
                <StatusBadge label={sess.status} tone={sess.status === "ended" ? "green" : "amber"} />
              </div>

              {sess.summary && (
                <p className="mt-3 rounded-xl bg-[#fbf8f1] px-4 py-2.5 text-sm text-[#27372f]">
                  {sess.summary}
                </p>
              )}

              {sess.turns.length > 0 && (
                <div className="mt-4 space-y-2 border-t border-[#efe9dc] pt-3">
                  {sess.turns.map((turn) => (
                    <div
                      key={turn.id}
                      className={`rounded-2xl px-4 py-2.5 text-sm ${
                        turn.speaker === "mother"
                          ? "bg-[#e8efe9] text-[#27372f]"
                          : "bg-[#fbf8f1] text-[#555f57]"
                      }`}
                    >
                      <p className="text-xs font-semibold uppercase tracking-wide text-[#657067]">
                        {turn.speaker === "mother" ? "Mother" : "Sakhie"} • {turn.language}
                      </p>
                      <p className="mt-1">
                        {turn.transcript_restricted
                          ? "Transcript restricted by mother's consent settings."
                          : turn.text}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </article>
          ))
        )}
      </div>
    </div>
  );
}
