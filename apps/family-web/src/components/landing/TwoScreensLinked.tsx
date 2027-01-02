"use client";

import { useState } from "react";
import { motion } from "motion/react";
import { Bell, Music, ShieldAlert, Sparkles } from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

const LINKED_EVENTS = [
  {
    id: "reminder",
    icon: Bell,
    phoneTitle: "Morning medicine reminder",
    phoneNote: "“Take it before food.” · Confirmed",
    dashTitle: "Medicine reminder",
    dashStatus: "Delivered · Acknowledged",
    dashNote: "Taken confirmation tracked separately.",
  },
  {
    id: "bhajan",
    icon: Music,
    phoneTitle: "Played Hanuman bhajan",
    phoneNote: "Opened directly in YouTube",
    dashTitle: "Voice action",
    dashStatus: "music.play",
    dashNote: "Verified playback request from Android.",
  },
  {
    id: "scam",
    icon: ShieldAlert,
    phoneTitle: "Suspicious link warning",
    phoneNote: "OTP numbers redacted on device",
    dashTitle: "Safety Centre alert",
    dashStatus: "Follow-up asked",
    dashNote: "Redacted evidence only — zero raw OTPs.",
  },
  {
    id: "memory",
    icon: Sparkles,
    phoneTitle: "“Remember filter coffee?”",
    phoneNote: "Saved only after Maa said yes",
    dashTitle: "Approved memory",
    dashStatus: "Read-only insight",
    dashNote: "Family sees only mother-approved entries.",
  },
] as const;

export function TwoScreensLinked() {
  const [hoveredId, setHoveredId] = useState<string>("reminder");

  return (
    <section className="mx-auto max-w-[1200px] px-5 py-20 md:py-40">
      <div className="mb-12 max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
          Two screens, one thread
        </p>
        <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
          Hover either side to see how they stay in sync.
        </h2>
      </div>

      {/* 12-column grid: Phone 5 cols, Dashboard 7 cols */}
      <div className="grid grid-cols-1 items-start gap-8 md:grid-cols-12">
        {/* Maa's Phone (5 columns) */}
        <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:col-span-5">
          <div className="mb-5 flex items-center justify-between border-b border-[#E5E6DC] pb-3">
            <div>
              <p className="font-display text-xl font-medium text-[#19231B]">Maa&apos;s phone</p>
              <p className="text-xs text-[#687267]">Native Android · Kotlin & Compose</p>
            </div>
            <span className="rounded-full bg-[#EAF2E4] px-2.5 py-0.5 text-[10px] font-semibold text-[#2F6B22]">
              Voice-first
            </span>
          </div>

          <div className="space-y-2.5">
            {LINKED_EVENTS.map((ev) => {
              const Icon = ev.icon;
              const active = hoveredId === ev.id;
              return (
                <motion.button
                  key={ev.id}
                  type="button"
                  onMouseEnter={() => setHoveredId(ev.id)}
                  onFocus={() => setHoveredId(ev.id)}
                  onClick={() => setHoveredId(ev.id)}
                  animate={{ x: active ? 4 : 0 }}
                  transition={{ duration: 0.22, ease: EASE }}
                  className={`flex w-full items-start gap-3 rounded-2xl border p-3.5 text-left transition ${
                    active
                      ? "border-[#2F6B22] bg-[#EAF2E4]/65"
                      : "border-[#E5E6DC] bg-[#F7F6F0]/70 hover:border-[#7AC142]"
                  }`}
                >
                  <span
                    className={`mt-0.5 grid size-8 shrink-0 place-items-center rounded-xl ${
                      active ? "bg-[#2F6B22] text-white" : "bg-white text-[#2F6B22]"
                    }`}
                  >
                    <Icon size={15} />
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#19231B]">{ev.phoneTitle}</p>
                    <p className="mt-0.5 text-xs text-[#687267]">{ev.phoneNote}</p>
                  </div>
                </motion.button>
              );
            })}
          </div>
        </div>

        {/* Family Dashboard (7 columns) */}
        <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:col-span-7">
          <div className="mb-5 flex items-center justify-between border-b border-[#E5E6DC] pb-3">
            <div>
              <p className="font-display text-xl font-medium text-[#19231B]">Family dashboard</p>
              <p className="text-xs text-[#687267]">Next.js · Consent-gated live updates</p>
            </div>
            <span className="rounded-full bg-[#FDF8EC] px-2.5 py-0.5 text-[10px] font-semibold text-[#8C6115]">
              QR-paired · No passwords
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {LINKED_EVENTS.map((ev) => {
              const Icon = ev.icon;
              const active = hoveredId === ev.id;
              return (
                <motion.button
                  key={ev.id}
                  type="button"
                  onMouseEnter={() => setHoveredId(ev.id)}
                  onFocus={() => setHoveredId(ev.id)}
                  onClick={() => setHoveredId(ev.id)}
                  animate={{ y: active ? -3 : 0 }}
                  transition={{ duration: 0.22, ease: EASE }}
                  className={`flex flex-col rounded-2xl border p-4 text-left transition ${
                    active
                      ? "border-[#D9A441] bg-[#FDF8EC]/70"
                      : "border-[#E5E6DC] bg-[#F7F6F0]/60 hover:border-[#D9A441]/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`grid size-8 place-items-center rounded-xl ${
                        active ? "bg-[#D9A441] text-[#19231B]" : "bg-white text-[#2F6B22]"
                      }`}
                    >
                      <Icon size={15} />
                    </span>
                    <span className="rounded-full bg-white px-2.5 py-0.5 text-[10px] font-semibold text-[#687267]">
                      {ev.dashStatus}
                    </span>
                  </div>
                  <p className="mt-3 text-sm font-semibold text-[#19231B]">{ev.dashTitle}</p>
                  <p className="mt-1 text-xs leading-relaxed text-[#687267]">{ev.dashNote}</p>
                </motion.button>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
