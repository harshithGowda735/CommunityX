"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { StatusBadge } from "@/components/StatusBadge";
import { ActivityEvent, apiFetch, formatInTimezone } from "@/lib/api";

type ActivityPageResponse = {
  items: ActivityEvent[];
  page: number;
  page_size: number;
  total: number;
  sharing_enabled: boolean;
};

type ActionItem = {
  id: string;
  action_type: string;
  arguments: Record<string, unknown>;
  status: string;
  confirmation_required: boolean;
  result_detail: string | null;
  created_at: string;
};

type ActionsResponse = {
  items: ActionItem[];
  sharing_enabled: boolean;
};

function actionTone(status: string): "green" | "amber" | "red" | "slate" {
  if (status === "playing" || status === "completed" || status === "authorized") return "green";
  if (status === "loading" || status === "awaiting_confirmation" || status === "paused") return "amber";
  if (status === "failed" || status === "denied") return "red";
  return "slate";
}

export default function ActivityPage() {
  const { token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const [data, setData] = useState<ActivityPageResponse | null>(null);
  const [actions, setActions] = useState<ActionsResponse | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !activeMotherId) return;
    let active = true;
    Promise.all([
      apiFetch<ActivityPageResponse>(
        `/api/v1/activity?mother_id=${activeMotherId}&page=${page}&page_size=20`,
        {},
        token
      ),
      apiFetch<ActionsResponse>(`/api/v1/actions?mother_id=${activeMotherId}&limit=10`, {}, token),
    ])
      .then(([actRes, actionsRes]) => {
        if (active) {
          setData(actRes);
          setActions(actionsRes);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load activity");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, activeMotherId, page, lastEventTick]);

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Activity timeline</h1>
        <p className="mt-3 text-[#657067]">
          Pair with a mother account in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          to view consent-authorized activity.
        </p>
      </section>
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Chronological feed</p>
        <h1 className="mt-1 text-3xl font-semibold">Activity & actions</h1>
        <p className="mt-1 text-sm text-[#657067]">
          Only events and verified device actions permitted by mother&apos;s active consent settings are shown.
        </p>
      </header>

      {error && (
        <div className="rounded-2xl border border-[#ecc2bd] bg-[#fbe9e7] px-4 py-3 text-sm text-[#9c2f24]">
          {error}
        </div>
      )}

      {data && !data.sharing_enabled && (
        <div className="rounded-2xl border border-[#edd2a0] bg-[#fbf0da] px-5 py-4 text-sm text-[#8d5818]">
          Activity sharing is currently disabled by the mother&apos;s privacy settings.
        </div>
      )}

      {actions && actions.sharing_enabled && actions.items.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-lg font-semibold text-[#27372f]">Device & voice actions</h2>
          {actions.items.map((act) => {
            const label =
              typeof act.arguments.query === "string"
                ? act.arguments.query
                : typeof act.arguments.target === "string"
                ? act.arguments.target
                : act.action_type.replaceAll(".", " ");
            return (
              <article
                key={act.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] px-5 py-4"
              >
                <div>
                  <p className="text-base font-medium text-[#27372f]">
                    {act.action_type.replaceAll(".", " · ")} — {label}
                  </p>
                  <p className="mt-1 text-xs text-[#657067]">
                    {formatInTimezone(act.created_at, activeMotherTimezone)}
                    {act.result_detail ? ` • ${act.result_detail}` : ""}
                  </p>
                </div>
                <StatusBadge label={act.status} tone={actionTone(act.status)} />
              </article>
            );
          })}
        </section>
      )}

      <section className="space-y-3">
        <h2 className="text-lg font-semibold text-[#27372f]">Activity timeline</h2>
        {loading && !data ? (
          <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading activity...</div>
        ) : data && data.items.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
            No authorized activity has been recorded yet.
          </div>
        ) : (
          data?.items.map((item) => (
            <article
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#e4dccb] bg-[#fffdf8] px-5 py-4"
            >
              <div>
                <p className="text-base font-medium text-[#27372f]">{item.summary}</p>
                <p className="mt-1 text-xs text-[#657067]">
                  {formatInTimezone(item.created_at, activeMotherTimezone)}
                </p>
              </div>
              <StatusBadge label={item.event_type.replaceAll(".", " ")} tone="slate" />
            </article>
          ))
        )}
      </section>

      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between pt-2 text-sm">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-full border border-[#d6ccb8] bg-[#fffdf8] px-4 py-2 disabled:opacity-50"
          >
            Previous
          </button>
          <span className="text-[#657067]">
            Page {page} of {Math.ceil(data.total / data.page_size)}
          </span>
          <button
            type="button"
            disabled={page * data.page_size >= data.total}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-full border border-[#d6ccb8] bg-[#fffdf8] px-4 py-2 disabled:opacity-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
