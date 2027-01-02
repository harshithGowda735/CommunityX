"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { useFamily } from "@/components/FamilyProvider";
import { EscalationPolicyCard } from "@/components/EscalationPolicyCard";
import { reminderTone, StatusBadge } from "@/components/StatusBadge";
import { apiFetch, formatInTimezone, Reminder } from "@/lib/api";

const CATEGORIES = [
  ["food", "Food"],
  ["medication", "Medication"],
  ["water", "Water"],
  ["appointments", "Appointments"],
  ["daily_routine", "Daily routine"],
  ["custom", "Custom care reminder"],
] as const;

const RECURRENCES = [
  ["none", "One-time"],
  ["daily", "Every day"],
  ["weekdays", "Weekdays (Mon–Fri)"],
  ["weekly", "Weekly"],
] as const;

const MEAL_TIMINGS = [
  ["", "Not specified"],
  ["before_food", "Before food"],
  ["after_food", "After food"],
  ["with_food", "With food"],
] as const;

function mealTimingLabel(value?: string | null): string | null {
  if (value === "before_food") return "Before food";
  if (value === "after_food") return "After food";
  if (value === "with_food") return "With food";
  return null;
}

function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function RemindersPage() {
  const { user, token, activeMotherId, activeMotherTimezone, lastEventTick } = useFamily();
  const isSon = user?.role === "son" || user?.role === "daughter";

  const [reminders, setReminders] = useState<Reminder[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState<Reminder["category"]>("medication");
  const [scheduledAt, setScheduledAt] = useState(() => {
    const d = new Date(Date.now() + 60 * 60 * 1000);
    return toLocalInputValue(d.toISOString());
  });
  const [recurrence, setRecurrence] = useState<Reminder["recurrence_rule"]>("daily");
  const [medicineName, setMedicineName] = useState("");
  const [prescribedDosage, setPrescribedDosage] = useState("");
  const [tabletQuantity, setTabletQuantity] = useState("");
  const [mealTiming, setMealTiming] = useState<"" | "before_food" | "after_food" | "with_food">("");
  const [prescriptionConfirmed, setPrescriptionConfirmed] = useState(false);
  const [prescriptionInstructions, setPrescriptionInstructions] = useState("");
  const [saving, setSaving] = useState(false);
  const [selected, setSelected] = useState<Reminder | null>(null);
  const [statusFilter, setStatusFilter] = useState<string>("all");

  const loadReminders = useCallback(async () => {
    if (!token || !activeMotherId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<Reminder[]>(
        `/api/v1/reminders?mother_id=${activeMotherId}`,
        {},
        token
      );
      setReminders(data);
      setSelected((prev) => (prev ? data.find((r) => r.id === prev.id) || null : null));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reminders");
    } finally {
      setLoading(false);
    }
  }, [token, activeMotherId]);

  useEffect(() => {
    const id = setTimeout(() => {
      void loadReminders();
    }, 0);
    return () => clearTimeout(id);
  }, [loadReminders, lastEventTick]);

  function resetForm() {
    setEditingId(null);
    setTitle("");
    setDescription("");
    setCategory("medication");
    setRecurrence("daily");
    setMedicineName("");
    setPrescribedDosage("");
    setTabletQuantity("");
    setMealTiming("");
    setPrescriptionConfirmed(false);
    setPrescriptionInstructions("");
    setScheduledAt(toLocalInputValue(new Date(Date.now() + 60 * 60 * 1000).toISOString()));
  }

  function startEdit(r: Reminder) {
    setEditingId(r.id);
    setTitle(r.title);
    setDescription(r.description || "");
    setCategory(r.category);
    setRecurrence(r.recurrence_rule);
    setMedicineName(r.medicine_name || "");
    setPrescribedDosage(r.prescribed_dosage || "");
    setTabletQuantity(r.tablet_quantity || "");
    setMealTiming(r.meal_timing || "");
    setPrescriptionConfirmed(Boolean(r.prescription_confirmed));
    setPrescriptionInstructions(r.prescription_instructions || "");
    setScheduledAt(toLocalInputValue(r.scheduled_at));
    setNotice(null);
    setError(null);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !activeMotherId) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const iso = new Date(scheduledAt).toISOString();
      const medFields =
        category === "medication"
          ? {
              medicine_name: medicineName.trim() || null,
              prescribed_dosage: prescribedDosage.trim() || null,
              tablet_quantity: tabletQuantity.trim() || null,
              meal_timing: mealTiming || null,
              prescription_confirmed: prescriptionConfirmed,
              prescription_instructions: prescriptionInstructions.trim() || null,
            }
          : {
              medicine_name: null,
              prescribed_dosage: null,
              tablet_quantity: null,
              meal_timing: null,
              prescription_confirmed: false,
              prescription_instructions: null,
            };
      if (editingId) {
        await apiFetch(
          `/api/v1/reminders/${editingId}`,
          {
            method: "PATCH",
            body: JSON.stringify({
              title,
              description: description || null,
              category,
              scheduled_at: iso,
              timezone: activeMotherTimezone,
              recurrence_rule: recurrence,
              ...medFields,
            }),
          },
          token
        );
        setNotice("Reminder updated.");
      } else {
        await apiFetch(
          "/api/v1/reminders",
          {
            method: "POST",
            body: JSON.stringify({
              mother_id: activeMotherId,
              title,
              description: description || null,
              category,
              scheduled_at: iso,
              timezone: activeMotherTimezone,
              recurrence_rule: recurrence,
              ...medFields,
            }),
          },
          token
        );
        setNotice("Reminder scheduled.");
      }
      resetForm();
      await loadReminders();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save reminder");
    } finally {
      setSaving(false);
    }
  }

  async function runAction(id: string, action: "pause" | "resume" | "cancel") {
    if (!token) return;
    setError(null);
    setNotice(null);
    try {
      await apiFetch(`/api/v1/reminders/${id}/${action}`, { method: "POST" }, token);
      setNotice(`Reminder ${action === "cancel" ? "cancelled" : `${action}d`}.`);
      await loadReminders();
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} reminder`);
    }
  }

  if (!activeMotherId) {
    return (
      <section className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-8">
        <h1 className="text-3xl font-semibold">Reminders</h1>
        <p className="mt-3 text-[#657067]">
          Pair with a mother account in{" "}
          <Link href="/dashboard/connection" className="font-semibold text-[#315746] underline">
            Connection
          </Link>{" "}
          before scheduling reminders.
        </p>
      </section>
    );
  }

  const visible =
    statusFilter === "all"
      ? reminders
      : reminders.filter((r) => r.status === statusFilter);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-[#a56f32]">
            {isSon ? "Son-controlled schedule" : "Voice reminder log"}
          </p>
          <h1 className="mt-1 text-3xl font-semibold">Reminders</h1>
          <p className="mt-1 text-sm text-[#657067]">
            Timezone: <strong>{activeMotherTimezone}</strong>. Reminders are marked acknowledged only after mother confirms verbally.
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-[#d6ccb8] bg-[#fffdf8] px-3 py-2 text-sm"
        >
          <option value="all">All statuses</option>
          <option value="scheduled">Scheduled</option>
          <option value="delivered">Delivered</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="not_completed">Not completed</option>
          <option value="missed">Missed</option>
          <option value="paused">Paused</option>
          <option value="cancelled">Cancelled</option>
        </select>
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

      {isSon && (
        <form
          onSubmit={handleSubmit}
          className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-6 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">
              {editingId ? "Edit reminder" : "Create a care reminder"}
            </h2>
            {editingId && (
              <button
                type="button"
                onClick={resetForm}
                className="text-sm font-medium text-[#657067] underline"
              >
                Cancel edit
              </button>
            )}
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-sm font-medium">Title</label>
              <input
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Morning water reminder"
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
              />
            </div>
            <div>
              <label className="block text-sm font-medium">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as Reminder["category"])}
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
              >
                {CATEGORIES.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium">Date & time</label>
              <input
                type="datetime-local"
                required
                value={scheduledAt}
                onChange={(e) => setScheduledAt(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
              />
            </div>
            <div>
              <label className="block text-sm font-medium">Repeat</label>
              <select
                value={recurrence}
                onChange={(e) => setRecurrence(e.target.value as Reminder["recurrence_rule"])}
                className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
              >
                {RECURRENCES.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          {category === "medication" && (
            <div className="rounded-2xl border border-[#dce4d9] bg-[#f7faf5] p-4 space-y-4">
              <div>
                <h3 className="text-sm font-semibold text-[#235038]">
                  Prescription details (optional)
                </h3>
                <p className="mt-0.5 text-xs text-[#657067]">
                  Enter only instructions confirmed from the prescription. Sakhie will never guess missing dosage or meal timing.
                </p>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <label className="block text-xs font-medium text-[#27372f]">Medicine name</label>
                  <input
                    value={medicineName}
                    onChange={(e) => setMedicineName(e.target.value)}
                    placeholder="Exact name from prescription"
                    className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#27372f]">Meal relationship</label>
                  <select
                    value={mealTiming}
                    onChange={(e) =>
                      setMealTiming(
                        e.target.value as "" | "before_food" | "after_food" | "with_food"
                      )
                    }
                    className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3.5 py-2 text-sm"
                  >
                    {MEAL_TIMINGS.map(([value, label]) => (
                      <option key={value || "none"} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#27372f]">
                    Prescribed dosage (optional)
                  </label>
                  <input
                    value={prescribedDosage}
                    onChange={(e) => setPrescribedDosage(e.target.value)}
                    placeholder="Only if explicitly prescribed"
                    className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3.5 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#27372f]">
                    Tablets / quantity (optional)
                  </label>
                  <input
                    value={tabletQuantity}
                    onChange={(e) => setTabletQuantity(e.target.value)}
                    placeholder="Only if explicitly prescribed"
                    className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3.5 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-[#27372f]">
                  Optional prescription instructions
                </label>
                <input
                  value={prescriptionInstructions}
                  onChange={(e) => setPrescriptionInstructions(e.target.value)}
                  placeholder="Optional note confirmed from the prescription"
                  className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-3.5 py-2 text-sm"
                />
              </div>
              <label className="flex items-start gap-2.5 text-xs text-[#27372f]">
                <input
                  type="checkbox"
                  checked={prescriptionConfirmed}
                  onChange={(e) => setPrescriptionConfirmed(e.target.checked)}
                  className="mt-0.5 h-4 w-4 accent-[#315746]"
                />
                <span>
                  I have confirmed these medication instructions directly from the prescription or doctor.
                </span>
              </label>
            </div>
          )}
          <div>
            <label className="block text-sm font-medium">Short spoken instruction</label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Gentle, simple wording Sakhie can read aloud."
              className="mt-1 w-full rounded-xl border border-[#d6ccb8] bg-white px-4 py-2.5 text-base"
            />
          </div>
          <p className="text-xs text-[#657067]">
            Reminder note: Sakhie never provides medication dosage advice or alters prescribed instructions.
          </p>
          <button
            type="submit"
            disabled={saving}
            className="rounded-full bg-[#315746] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#264537] disabled:opacity-60"
          >
            {saving ? "Saving..." : editingId ? "Save changes" : "Schedule reminder"}
          </button>
        </form>
      )}

      <div className="grid gap-5 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-2">
          {loading && reminders.length === 0 ? (
            <div className="rounded-2xl bg-[#fffdf8] p-6 text-[#657067]">Loading reminders...</div>
          ) : visible.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center text-[#657067]">
              No reminders match this view.
            </div>
          ) : (
            visible.map((r) => (
              <article
                key={r.id}
                className="rounded-2xl border border-[#e4dccb] bg-[#fffdf8] p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-lg font-semibold text-[#27372f]">{r.title}</h3>
                      <StatusBadge label={r.status} tone={reminderTone(r.status)} />
                      <StatusBadge label={r.category} tone="slate" />
                    </div>
                    {r.description && <p className="mt-1.5 text-sm text-[#555f57]">{r.description}</p>}
                    {r.category === "medication" && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {mealTimingLabel(r.meal_timing) && (
                          <StatusBadge label={mealTimingLabel(r.meal_timing)!} tone="green" />
                        )}
                        {r.prescription_confirmed && (r.tablet_quantity || r.prescribed_dosage) ? (
                          <StatusBadge
                            label={[r.tablet_quantity, r.prescribed_dosage].filter(Boolean).join(" · ")}
                            tone="green"
                          />
                        ) : (
                          <StatusBadge label="Dosage not confirmed" tone="amber" />
                        )}
                      </div>
                    )}
                    <p className="mt-2 text-xs text-[#657067]">
                      Scheduled: {formatInTimezone(r.scheduled_at, r.timezone)} ({r.timezone}) • Repeat: {r.recurrence_rule} • Deliveries: {r.delivery_attempts}
                    </p>
                    <p className="mt-1 text-xs text-[#657067]">
                      Delivered: {r.last_delivered_at ? formatInTimezone(r.last_delivered_at, r.timezone) : "No"} • Acknowledged: {r.last_acknowledged_at ? formatInTimezone(r.last_acknowledged_at, r.timezone) : "No"} • Taken confirmed: {r.medicine_taken_confirmed_at ? formatInTimezone(r.medicine_taken_confirmed_at, r.timezone) : "No"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setSelected(r)}
                    className="rounded-full border border-[#d6ccb8] px-3 py-1 text-xs font-medium text-[#315746] hover:bg-[#e8efe9]"
                  >
                    History ({r.events.length})
                  </button>
                </div>

                {isSon && r.status !== "cancelled" && (
                  <div className="mt-4 flex flex-wrap gap-2 border-t border-[#efe9dc] pt-3">
                    <button
                      type="button"
                      onClick={() => startEdit(r)}
                      className="rounded-full bg-[#f1ede4] px-3 py-1.5 text-xs font-medium text-[#27372f]"
                    >
                      Edit
                    </button>
                    {r.status === "paused" ? (
                      <button
                        type="button"
                        onClick={() => runAction(r.id, "resume")}
                        className="rounded-full bg-[#e3f0e7] px-3 py-1.5 text-xs font-medium text-[#235038]"
                      >
                        Resume
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => runAction(r.id, "pause")}
                        className="rounded-full bg-[#fbf0da] px-3 py-1.5 text-xs font-medium text-[#8d5818]"
                      >
                        Pause
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => runAction(r.id, "cancel")}
                      className="rounded-full bg-[#fbe9e7] px-3 py-1.5 text-xs font-medium text-[#9c2f24]"
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </article>
            ))
          )}
        </div>

        <aside className="rounded-3xl border border-[#e4dccb] bg-[#fffdf8] p-5 h-fit">
          <h2 className="text-lg font-semibold">Delivery & response history</h2>
          {!selected ? (
            <p className="mt-3 text-sm text-[#657067]">
              Select &ldquo;History&rdquo; on any reminder to inspect delivery and acknowledgement records.
            </p>
          ) : (
            <div className="mt-3 space-y-3">
              <p className="text-sm font-medium text-[#27372f]">{selected.title}</p>
              {selected.events.length === 0 ? (
                <p className="text-xs text-[#657067]">No events yet.</p>
              ) : (
                <ul className="space-y-2">
                  {selected.events.map((ev) => (
                    <li key={ev.id} className="rounded-xl bg-[#fbf8f1] p-3 text-xs">
                      <p className="font-semibold text-[#315746]">
                        {ev.event_type.replaceAll(".", " · ")}
                      </p>
                      {ev.note && <p className="mt-1 text-[#555f57]">{ev.note}</p>}
                      <p className="mt-1 text-[#657067]">
                        {formatInTimezone(ev.created_at, selected.timezone)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </aside>
        {token && activeMotherId && (
          <EscalationPolicyCard
            motherId={activeMotherId}
            token={token}
            timezone={activeMotherTimezone}
            canEdit={isSon}
            tick={lastEventTick}
          />
        )}
      </div>
    </div>
  );
}
