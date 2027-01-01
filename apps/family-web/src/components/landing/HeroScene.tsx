"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  Bell,
  CheckCircle2,
  Mic,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Volume2,
} from "lucide-react";

type HeroStateKey = "idle" | "listening" | "speaking" | "reminder" | "safety";

const HERO_STATES: {
  key: HeroStateKey;
  label: string;
  phoneBadge: string;
  phoneTitle: string;
  phoneLine: string;
  phoneSub: string;
  dashTitle: string;
  dashPill: string;
  dashBody: string;
}[] = [
  {
    key: "listening",
    label: "Listening",
    phoneBadge: "LISTENING",
    phoneTitle: "नमस्ते, माँ",
    phoneLine: "“Beta, play a Hanuman bhajan”",
    phoneSub: "Speaking naturally · EN · KN · HI",
    dashTitle: "Active session",
    dashPill: "Live",
    dashBody: "Maa opened Sakhie to listen to a bhajan.",
  },
  {
    key: "speaking",
    label: "Speaking",
    phoneBadge: "SPEAKING",
    phoneTitle: "Sakhie",
    phoneLine: "“Opening Hanuman bhajan for you, Maa.”",
    phoneSub: "Warm Indian voice · aurivox-1/rohan",
    dashTitle: "Shared moment",
    dashPill: "Consented",
    dashBody: "“The tulsi has new leaves.”",
  },
  {
    key: "reminder",
    label: "Reminder",
    phoneBadge: "REMINDER",
    phoneTitle: "Morning tablet",
    phoneLine: "“Have you taken it, Maa?”",
    phoneSub: "Scheduled by family · Not auto-marked done",
    dashTitle: "Morning tablet",
    dashPill: "Acknowledged",
    dashBody: "Maa responded verbally: “Yes, I took it.”",
  },
  {
    key: "safety",
    label: "Safety check",
    phoneBadge: "WARNING",
    phoneTitle: "Suspicious APK",
    phoneLine: "“Wait Maa, please don't open this file.”",
    phoneSub: "OTP & numbers redacted on-device",
    dashTitle: "Safety Centre",
    dashPill: "Needs review",
    dashBody: "Simulated warning · Family follow-up ready.",
  },
  {
    key: "idle",
    label: "Idle",
    phoneBadge: "READY",
    phoneTitle: "नमस्ते, माँ",
    phoneLine: "“The tulsi has new leaves.”",
    phoneSub: "One warm tap whenever she wants to talk",
    dashTitle: "Next call idea",
    dashPill: "Ready",
    dashBody: "Start with: “Maa, tell me about the tulsi.”",
  },
];

export function HeroScene() {
  const [index, setIndex] = useState(0);
  const bars = [12, 22, 30, 18, 28, 16, 24, 12];

  useEffect(() => {
    const id = setInterval(() => {
      setIndex((i) => (i + 1) % HERO_STATES.length);
    }, 5000);
    return () => clearInterval(id);
  }, []);

  const current = HERO_STATES[index];

  return (
    <div className="space-y-5">
      {/* Free-style, unboxed side-by-side devices */}
      <div className="relative flex flex-col items-center justify-center gap-6 sm:flex-row sm:items-end sm:gap-5">
        {/* LEFT: Maa's Mobile */}
        <div className="relative z-10 w-[196px] shrink-0 rounded-[28px] border-[3px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_22px_50px_rgba(25,35,27,0.14)]">
          <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-[#19231B]/20" />
          <div className="flex h-[272px] flex-col items-center justify-between rounded-[20px] border border-[#E5E6DC] bg-white px-3 py-4 text-center">
            <div className="flex w-full items-center justify-between">
              <span className="font-pixel text-[11px] font-semibold text-[#2F6B22]">
                Sakhie
              </span>
              <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 font-devanagari text-[9px] font-semibold text-[#2F6B22]">
                हिंदी · ಕನ್ನಡ
              </span>
            </div>

            <AnimatePresence mode="wait">
              <motion.div
                key={current.key}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.35 }}
                className="flex flex-col items-center"
              >
                <p className="font-display text-sm font-medium text-[#19231B]">
                  {current.phoneTitle}
                </p>
                <div
                  className={`relative mt-2.5 grid size-16 place-items-center rounded-full ${
                    current.key === "safety" ? "bg-[#FDF8EC]" : "bg-[#EAF2E4]"
                  }`}
                >
                  <motion.div
                    animate={{ scale: [1, 1.25, 1], opacity: [0.55, 0.12, 0.55] }}
                    transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
                    className={`absolute inset-0 rounded-full ${
                      current.key === "safety" ? "bg-[#D9A441]/45" : "bg-[#7AC142]/45"
                    }`}
                  />
                  <div
                    className={`relative grid size-11 place-items-center rounded-full text-white ${
                      current.key === "safety" ? "bg-[#B88324]" : "bg-[#2F6B22]"
                    }`}
                  >
                    {current.key === "safety" ? (
                      <ShieldAlert size={19} />
                    ) : current.key === "speaking" ? (
                      <Volume2 size={19} />
                    ) : current.key === "reminder" ? (
                      <Bell size={19} />
                    ) : (
                      <Mic size={19} />
                    )}
                  </div>
                </div>
                <div className="mt-2.5 flex h-5 items-center gap-0.5">
                  {bars.map((h, i) => (
                    <motion.span
                      key={i}
                      animate={{
                        height:
                          current.key === "idle"
                            ? 5
                            : [Math.max(4, h * 0.25), h * 0.6, Math.max(4, h * 0.25)],
                      }}
                      transition={{
                        duration: 1.0,
                        repeat: current.key === "idle" ? 0 : Infinity,
                        delay: i * 0.08,
                      }}
                      className={`w-1 rounded-full ${
                        current.key === "safety" ? "bg-[#B88324]" : "bg-[#2F6B22]"
                      }`}
                    />
                  ))}
                </div>
                <p className="mt-1 font-pixel text-[9px] tracking-wider text-[#2F6B22]">
                  {current.phoneBadge}
                </p>
              </motion.div>
            </AnimatePresence>

            <div className="w-full rounded-xl bg-[#EAF2E4] px-2.5 py-2 text-[10px] font-medium leading-tight text-[#2F6B22]">
              {current.phoneLine}
            </div>
          </div>
        </div>

        {/* Travelling subtle connection pulse */}
        <motion.div
          animate={{ x: [-4, 4, -4] }}
          transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
          className="hidden shrink-0 flex-col items-center pb-28 sm:flex"
        >
          <div className="grid size-8 place-items-center rounded-full border border-[#D9A441]/60 bg-white text-[#D9A441] shadow-sm">
            <Sparkles size={14} />
          </div>
          <div className="mt-1.5 h-[2px] w-6 bg-gradient-to-r from-[#7AC142] to-[#D9A441]" />
        </motion.div>

        {/* RIGHT: Spacious Son / Daughter Dashboard Laptop */}
        <div className="w-full min-w-0 flex-1 sm:max-w-[440px]">
          <div className="rounded-t-[22px] border-[3px] border-[#19231B] bg-white p-4 shadow-[0_24px_56px_rgba(25,35,27,0.13)] sm:p-5">
            <div className="mb-3.5 flex items-center justify-between border-b border-[#E5E6DC] pb-2.5">
              <div className="flex items-center gap-1.5">
                <span className="size-2.5 rounded-full bg-[#E5E6DC]" />
                <span className="size-2.5 rounded-full bg-[#E5E6DC]" />
                <span className="size-2.5 rounded-full bg-[#E5E6DC]" />
              </div>
              <span className="text-[11px] font-semibold text-[#2F6B22]">
                Son / Daughter Dashboard
              </span>
            </div>

            <div className="grid grid-cols-[84px_1fr] gap-3.5">
              <div className="space-y-1.5 rounded-xl bg-[#2F6B22] p-2.5 text-[10px] font-medium text-white/85">
                <div className="rounded-md bg-white/15 px-2 py-1.5 text-white">Overview</div>
                <div className="px-2 py-1">Reminders</div>
                <div className="px-2 py-1">Memories</div>
                <div className="px-2 py-1">Safety</div>
              </div>

              <div className="space-y-2.5">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={current.key}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    transition={{ duration: 0.3 }}
                    className="rounded-xl border border-[#D9A441]/50 bg-[#FDF8EC] p-3"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-[#19231B]">
                        {current.dashTitle}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[10px] font-semibold text-[#2F6B22]">
                        <CheckCircle2 size={10} />
                        {current.dashPill}
                      </span>
                    </div>
                    <p className="mt-1.5 text-[11px] leading-snug text-[#574A31]">
                      {current.dashBody}
                    </p>
                  </motion.div>
                </AnimatePresence>

                <div className="rounded-xl border border-[#E5E6DC] bg-[#F7F6F0] p-3">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-[11px] font-semibold text-[#19231B]">
                      <ShieldCheck size={12} className="text-[#2F6B22]" />
                      Privacy guard
                    </span>
                    <span className="text-[10px] font-medium text-[#2F6B22]">Active</span>
                  </div>
                  <p className="mt-1 text-[10px] text-[#687267]">{current.phoneSub}</p>
                </div>

                <div className="rounded-xl border border-[#E5E6DC] bg-white p-3">
                  <p className="text-[10px] font-semibold text-[#687267]">QR pairing</p>
                  <p className="mt-0.5 text-[11px] font-medium text-[#19231B]">
                    Single-use · No passwords on Maa&apos;s phone
                  </p>
                </div>
              </div>
            </div>
          </div>
          <div className="mx-auto h-3 w-[94%] rounded-b-2xl bg-[#19231B]/85 shadow-md" />
        </div>
      </div>

      {/* Clean state pills below the unboxed devices */}
      <div className="flex flex-wrap items-center justify-center gap-2 sm:justify-end">
        <span className="mr-1 text-[10px] font-medium uppercase tracking-[0.12em] text-[#687267]">
          Illustrative · 5s auto
        </span>
        {HERO_STATES.map((st, idx) => (
          <button
            key={st.key}
            type="button"
            onClick={() => setIndex(idx)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
              index === idx
                ? "bg-[#7AC142] text-[#19231B] shadow-sm"
                : "border border-[#E5E6DC] bg-white text-[#687267] hover:border-[#7AC142] hover:text-[#19231B]"
            }`}
          >
            {st.label}
          </button>
        ))}
      </div>
    </div>
  );
}
