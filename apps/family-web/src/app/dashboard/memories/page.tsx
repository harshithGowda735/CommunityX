"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone } from "@/lib/api";

type SharedMemory = {
  id: string;
  mother_id: string;
  category: string;
  content: string;
  status: string;
  shared_with_family: boolean;
  source_note: string | null;
  version: number;
  last_confirmed_at: string | null;
  created_at: string;
  updated_at: string;
};

type MemoriesResponse = {
  items: SharedMemory[];
  sharing_enabled: boolean;
};

type MemoryInsights = {
  sharing_enabled: boolean;
  total: number;
  by_status: Record<string, number>;
  by_category: Record<string, number>;
};

const CATEGORIES = [
  ["", "All categories"],
  ["preference", "Preferences"],
  ["daily_routine", "Daily routines"],
  ["family_relationship", "Family relationships"],
  ["important_date", "Important dates"],
  ["personal_context", "Personal context"],
  ["frequent_topic", "Frequent topics"],
] as const;

function memoryTone(status: string): "green" | "amber" | "red" | "slate" {
  if (status === "confirmed") return "green";
  if (status === "pending") return "amber";
  if (status === "superseded" || status === "archived") return "slate";
  return "slate";
}

export default function MemoriesPage() {
  const { token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [data, setData] = useState<MemoriesResponse | null>(null);
  const [insights, setInsights] = useState<MemoryInsights | null>(null);
  const [category, setCategory] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !activeMotherId) return;
    let active = true;
    const params = new URLSearchParams({ mother_id: activeMotherId });
    if (category) params.set("category", category);
    if (statusFilter) params.set("status", statusFilter);

    Promise.all([
      apiFetch<MemoriesResponse>(`/api/v1/memories?${params.toString()}`, {}, token),
      apiFetch<MemoryInsights>(`/api/v1/memories/insights?mother_id=${activeMotherId}`, {}, token),
    ])
      .then(([memRes, insRes]) => {
        if (active) {
          setData(memRes);
          setInsights(insRes);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load memories");
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token, activeMotherId, category, statusFilter, lastEventTick]);

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Memories</h1>
        <p className="mt-3 text-[#657067]">
          Connect your mother&apos;s phone in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to view consent-authorized memory insights.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Mother-owned context</p>
        <h1 className="mt-1 text-3xl font-semibold">Memories</h1>
        <p className="mt-1 text-sm text-[#657067]">
          Read-only view of memories your mother chose to share. Only she may confirm, edit, archive, or forget them.
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-[#ecc2bd] bg-[#fbe9e7] px-4 py-3 text-sm text-[#9c2f24]">
          {error}
        </div>
      )}

      {data && !data.sharing_enabled ? (
        <section className="rounded-3xl border border-[#edd2a0] bg-[#fbf0da] p-8">
          <h2 className="text-xl font-semibold text-[#8d5818]">Memory sharing is off</h2>
          <p className="mt-2 text-sm text-[#8d5818]">
            Your mother has not enabled memory sharing on her phone. You can always check her active sharing permissions in{" "}
            <Link href="/dashboard/settings" className="font-semibold underline">
              Consent & settings
            </Link>
            .
          </p>
        </section>
      ) : (
        <>
          {insights && (
            <div className="grid gap-4 sm:grid-cols-3">
              <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
                <p className="text-sm text-[#657067]">Shared memories</p>
                <p className="mt-2 text-3xl font-semibold text-[#315746]">{insights.total}</p>
              </article>
              <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
                <p className="text-sm text-[#657067]">Confirmed</p>
                <p className="mt-2 text-3xl font-semibold text-[#27372f]">
                  {insights.by_status.confirmed || 0}
                </p>
              </article>
              <article className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5">
                <p className="text-sm text-[#657067]">Awaiting mother&apos;s okay</p>
                <p className="mt-2 text-3xl font-semibold text-[#a56f32]">
                  {insights.by_status.pending || 0}
                </p>
              </article>
            </div>
          )}

          <div className="flex flex-wrap gap-3 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-4">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-xl border border-[#d6ccb8] bg-white px-3 py-2 text-sm"
            >
              {CATEGORIES.map(([val, label]) => (
                <option key={val} value={val}>
                  {label}
                </option>
              ))}
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-xl border border-[#d6ccb8] bg-white px-3 py-2 text-sm"
            >
              <option value="">All statuses</option>
              <option value="confirmed">Confirmed</option>
              <option value="pending">Pending confirmation</option>
              <option value="superseded">Superseded</option>
              <option value="archived">Archived</option>
            </select>
          </div>

          <div className="space-y-3">
            {loading && !data ? (
              <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading shared memories...</div>
            ) : data && data.items.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
                No shared memories match your filters yet.
              </div>
            ) : (
              data?.items.map((mem) => (
                <article
                  key={mem.id}
                  className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge label={mem.status} tone={memoryTone(mem.status)} />
                    <StatusBadge label={mem.category.replaceAll("_", " ")} tone="slate" />
                    {mem.version > 1 && <StatusBadge label={`v${mem.version}`} tone="slate" />}
                  </div>
                  <p className="mt-3 text-base font-medium text-[#27372f]">{mem.content}</p>
                  <p className="mt-2 text-xs text-[#657067]">
                    Added {formatInTimezone(mem.created_at, activeMotherTimezone)}
                    {mem.last_confirmed_at
                      ? ` • Last confirmed ${formatInTimezone(mem.last_confirmed_at, activeMotherTimezone)}`
                      : ""}
                    {mem.source_note ? ` • ${mem.source_note}` : ""}
                  </p>
                </article>
              ))
            )}
          </div>
        </>
      )}
    </div>
  );
}
