"use client";

import { useRef } from "react";
import { motion, useScroll, useTransform } from "motion/react";
import {
  ArrowRight,
  Bell,
  CheckCircle2,
  Mic,
  Phone,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

const steps = [
  ["01", "Family creates a connection", "Son or daughter signs in and prepares a private pairing code."],
  ["02", "Consent is explained clearly", "Maa owns her privacy preferences from the very first day."],
  ["03", "Passwordless QR pairing", "Maa scans one QR code. No email or password on her phone."],
  ["04", "Maa speaks naturally", "English, Kannada, Hindi, Kanglish, or Hinglish — her own rhythm."],
  ["05", "Voqalize + Sakhie respond", "Real-time voice runtime meets contextual Brain reasoning."],
  ["06", "Meaningful moments saved", "Only memories and activities permitted by Maa's consent."],
  ["07", "Family sees what matters", "Reminders, acknowledgements, safety alerts, and shared context."],
  ["08", "The next call goes deeper", "Start with \"Tell me about the tulsi\" instead of \"Khana khaya?\""],
] as const;

export function HowItWorksSequence() {
  const containerRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start end", "end start"],
  });

  // Smooth, slow GPU-only scroll choreography
  const phoneX = useTransform(scrollYProgress, [0.08, 0.45], [-36, 0]);
  const laptopX = useTransform(scrollYProgress, [0.08, 0.45], [36, 0]);
  const storyX = useTransform(scrollYProgress, [0.28, 0.65], [-72, 72]);
  const storyOpacity = useTransform(scrollYProgress, [0.2, 0.35, 0.72, 0.85], [0, 1, 1, 0.9]);

  return (
    <div ref={containerRef} className="space-y-12">
      {/* Scroll-linked Android Phone <-> Laptop choreography */}
      <motion.div
        initial={{ opacity: 0, y: 26 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.2 }}
        transition={{ duration: 0.8, ease: EASE }}
        className="relative overflow-hidden rounded-[28px] border border-[#E5E6DC] bg-white/95 p-6 shadow-[0_14px_40px_rgba(25,35,27,0.04)] md:p-10"
      >
        {/* Desktop layout */}
        <div className="hidden items-center justify-between gap-6 lg:flex">
          {/* Android Phone Mockup */}
          <motion.div style={{ x: phoneX }} className="shrink-0">
            <div className="w-[218px] rounded-[30px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_16px_38px_rgba(25,35,27,0.12)]">
              <div className="mx-auto mb-2 h-1 w-12 rounded-full bg-[#19231B]/20" />
              <div className="flex h-[300px] flex-col justify-between rounded-[20px] border border-[#E5E6DC] bg-[#FFFDF8] p-3.5">
                <div className="flex items-center justify-between">
                  <span className="font-pixel text-xs text-[#2F6B22]">Sakhie</span>
                  <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 text-[9px] font-semibold text-[#2F6B22]">
                    EN · KN · HI
                  </span>
                </div>

                <div className="text-center">
                  <p className="font-display text-sm font-medium text-[#19231B]">
                    Namaskara, Maa
                  </p>
                  <p className="mt-0.5 text-[10px] text-[#687267]">Tap once to speak</p>

                  <div className="relative mx-auto mt-4 grid size-[76px] place-items-center rounded-full bg-[#EAF2E4]">
                    <motion.span
                      animate={{ scale: [1, 1.18, 1], opacity: [0.45, 0.08, 0.45] }}
                      transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
                      className="absolute inset-0 rounded-full border border-[#7AC142]"
                    />
                    <div className="grid size-14 place-items-center rounded-full bg-[#2F6B22] text-white shadow-sm">
                      <Mic size={22} />
                    </div>
                  </div>
                  <p className="mt-2.5 text-[10px] font-semibold text-[#2F6B22]">Listening…</p>
                </div>

                <div className="rounded-xl border border-[#E5E6DC] bg-[#F7F6F0] px-2.5 py-2">
                  <p className="text-[9px] font-semibold text-[#2F6B22]">Next reminder</p>
                  <p className="truncate text-[10px] text-[#19231B]">Morning medicine · before food</p>
                </div>
              </div>
            </div>
            <p className="mt-3 text-center font-display text-base font-medium text-[#19231B]">
              Maa&apos;s Android Phone
            </p>
          </motion.div>

          {/* Travelling Consent-Shared Moment Connector */}
          <div className="relative flex flex-1 flex-col items-center justify-center px-2">
            <div className="relative flex w-full items-center justify-center pb-10 pt-4">
              <div className="h-[2px] w-full rounded-full bg-gradient-to-r from-[#7AC142]/45 via-[#D9A441] to-[#2F6B22]/45" />
              <motion.div
                style={{ x: storyX, opacity: storyOpacity }}
                className="absolute top-0 flex items-center gap-2 rounded-full border border-[#D9A441]/55 bg-[#FFFDF8] px-4 py-2 text-xs font-medium text-[#19231B] shadow-sm"
              >
                <Sparkles size={13} className="text-[#D9A441]" />
                <span>Consent-shared moment</span>
                <ArrowRight size={13} className="text-[#2F6B22]" />
              </motion.div>
            </div>
            <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
              <Phone size={13} />
              <span>A better reason to call</span>
            </div>
          </div>

          {/* Laptop Dashboard Mockup */}
          <motion.div style={{ x: laptopX }} className="shrink-0">
            <div className="w-[372px]">
              {/* Screen Bezel */}
              <div className="rounded-t-[18px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_16px_38px_rgba(25,35,27,0.10)]">
                <div className="mb-2 flex items-center justify-between px-1">
                  <div className="flex items-center gap-1.5">
                    <span className="size-2 rounded-full bg-[#D9A441]/70" />
                    <span className="size-2 rounded-full bg-[#7AC142]/70" />
                    <span className="size-2 rounded-full bg-[#2F6B22]/50" />
                  </div>
                  <span className="text-[10px] font-semibold text-[#687267]">
                    Sakhie Family Dashboard
                  </span>
                  <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 text-[9px] font-semibold text-[#2F6B22]">
                    Live SSE
                  </span>
                </div>

                <div className="grid h-[218px] grid-cols-[96px_1fr] gap-2.5 rounded-xl border border-[#E5E6DC] bg-white p-2.5">
                  {/* Mini Sidebar */}
                  <div className="space-y-1 rounded-lg bg-[#1F3A2B] p-2 text-[9px] font-medium text-white/80">
                    <p className="mb-2 font-pixel text-[10px] text-[#7AC142]">Sakhie</p>
                    <p className="rounded bg-white/15 px-1.5 py-1 text-white">Overview</p>
                    <p className="px-1.5 py-0.5">Reminders</p>
                    <p className="px-1.5 py-0.5">Activity</p>
                    <p className="px-1.5 py-0.5">Safety</p>
                    <p className="px-1.5 py-0.5">Memories</p>
                  </div>

                  {/* Mini Content Cards */}
                  <div className="flex flex-col justify-between gap-2">
                    <div className="rounded-lg border border-[#E5E6DC] bg-[#F7F6F0] p-2">
                      <p className="text-[9px] font-semibold text-[#2F6B22]">Good evening</p>
                      <p className="text-[10px] text-[#19231B]">
                        Maa opened Sakhie to listen to a bhajan.
                      </p>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div className="rounded-lg border border-[#7AC142]/45 bg-[#EAF2E4]/55 p-2">
                        <Bell size={11} className="text-[#2F6B22]" />
                        <p className="mt-1 text-[9px] font-semibold text-[#19231B]">Reminder</p>
                        <p className="text-[8px] text-[#687267]">Acknowledged</p>
                      </div>
                      <div className="rounded-lg border border-[#E5E6DC] bg-[#FDF8EC] p-2">
                        <ShieldCheck size={11} className="text-[#8C6115]" />
                        <p className="mt-1 text-[9px] font-semibold text-[#19231B]">Safety</p>
                        <p className="text-[8px] text-[#687267]">OTP redacted</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between rounded-lg border border-[#E5E6DC] px-2 py-1.5 text-[9px]">
                      <span className="font-medium text-[#19231B]">QR Pairing · No passwords</span>
                      <span className="font-semibold text-[#2F6B22]">Active</span>
                    </div>
                  </div>
                </div>
              </div>
              {/* Laptop Base */}
              <div className="mx-auto h-3 w-[108%] -translate-x-[3.7%] rounded-b-xl bg-[#19231B]/90" />
            </div>
            <p className="mt-3 text-center font-display text-base font-medium text-[#19231B]">
              Family Laptop Dashboard
            </p>
          </motion.div>
        </div>

        {/* Tablet & Mobile clean stacked view */}
        <div className="flex flex-col items-center gap-5 text-center lg:hidden">
          <div className="w-[186px] rounded-[26px] border-[3px] border-[#19231B] bg-[#F7F6F0] p-2">
            <div className="rounded-[18px] border border-[#E5E6DC] bg-white p-4">
              <p className="font-pixel text-xs text-[#2F6B22]">Sakhie</p>
              <div className="mx-auto my-3 grid size-12 place-items-center rounded-full bg-[#2F6B22] text-white">
                <Mic size={18} />
              </div>
              <p className="text-[11px] font-medium text-[#19231B]">Maa&apos;s Android Phone</p>
            </div>
          </div>

          <div className="flex items-center gap-2 rounded-full border border-[#D9A441]/55 bg-[#FFFDF8] px-4 py-1.5 text-xs font-medium text-[#19231B]">
            <Sparkles size={13} className="text-[#D9A441]" />
            <span>Consent-shared moment</span>
          </div>

          <div className="w-full max-w-[300px]">
            <div className="rounded-t-xl border-[3px] border-[#19231B] bg-white p-3 text-left">
              <div className="flex items-center justify-between border-b border-[#E5E6DC] pb-2">
                <span className="text-xs font-semibold text-[#19231B]">Family Dashboard</span>
                <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 text-[9px] font-semibold text-[#2F6B22]">
                  Live SSE
                </span>
              </div>
              <p className="mt-2 text-xs text-[#687267]">
                Reminders, activity, safety alerts & approved memories stay gently in sync.
              </p>
            </div>
            <div className="h-2.5 w-full rounded-b-lg bg-[#19231B]/90" />
          </div>
        </div>
      </motion.div>

      {/* 8-step sequence with smooth, slow staggered reveal */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map(([num, title, desc], idx) => (
          <motion.article
            key={num}
            initial={{ opacity: 0, y: 22 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.72, delay: (idx % 4) * 0.08, ease: EASE }}
            whileHover={{ y: -3 }}
            className="rounded-2xl border border-[#E5E6DC] bg-white p-5 transition hover:border-[#7AC142]/70"
          >
            <div className="flex items-center justify-between">
              <span className="font-pixel text-sm text-[#2F6B22]">{num}</span>
              <CheckCircle2 size={15} className="text-[#7AC142]" />
            </div>
            <h3 className="mt-3 text-base font-semibold text-[#19231B]">{title}</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-[#687267]">{desc}</p>
          </motion.article>
        ))}
      </div>
    </div>
  );
}
