"use client";

export function StatusBadge({ label, tone }: { label: string; tone?: "green" | "amber" | "red" | "slate" }) {
  const styles =
    tone === "green"
      ? "bg-[#e3f0e7] text-[#235038] border-[#c4decb]"
      : tone === "amber"
      ? "bg-[#fbf0da] text-[#8d5818] border-[#edd2a0]"
      : tone === "red"
      ? "bg-[#fbe9e7] text-[#9c2f24] border-[#ecc2bd]"
      : "bg-[#f1ede4] text-[#555f57] border-[#ddd5c5]";

  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${styles}`}>
      {label.replaceAll("_", " ")}
    </span>
  );
}

export function reminderTone(status: string): "green" | "amber" | "red" | "slate" {
  if (status === "acknowledged") return "green";
  if (status === "delivered" || status === "scheduled") return "amber";
  if (status === "not_completed" || status === "missed") return "red";
  return "slate";
}

export function severityTone(severity: string): "green" | "amber" | "red" | "slate" {
  if (severity === "critical" || severity === "high") return "red";
  if (severity === "medium") return "amber";
  return "slate";
}
