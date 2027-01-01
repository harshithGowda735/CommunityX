"use client";

import { useRef } from "react";
import { motion, useScroll, useTransform } from "motion/react";
import { ArrowRight, CheckCircle2, Laptop, Phone, Smartphone, Sparkles } from "lucide-react";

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

  // Smooth desktop transform sequence
  const phoneX = useTransform(scrollYProgress, [0.1, 0.45], [-40, 0]);
  const laptopX = useTransform(scrollYProgress, [0.1, 0.45], [40, 0]);
  const storyX = useTransform(scrollYProgress, [0.32, 0.62], [-90, 90]);
  const storyOpacity = useTransform(scrollYProgress, [0.28, 0.42, 0.68, 0.8], [0, 1, 1, 0.85]);

  return (
    <div ref={containerRef} className="space-y-12">
      {/* Scroll-linked Phone <-> Laptop choreography */}
      <div className="relative overflow-hidden rounded-[24px] border border-[#E5E6DC] bg-white p-6 md:p-10">
        <div className="hidden items-center justify-between gap-6 md:flex">
          <motion.div
            style={{ x: phoneX }}
            className="flex w-[250px] flex-col items-center rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-5 text-center"
          >
            <div className="grid size-11 place-items-center rounded-full bg-[#EAF2E4] text-[#2F6B22]">
              <Smartphone size={20} />
            </div>
            <p className="mt-3 font-display text-lg font-medium text-[#19231B]">Maa&apos;s Phone</p>
            <p className="mt-1 text-xs text-[#687267]">One warm talk button, zero clutter</p>
          </motion.div>

          {/* Travelling story card + call connection */}
          <div className="relative flex flex-1 flex-col items-center justify-center py-6">
            <div className="h-[2px] w-full bg-gradient-to-r from-[#7AC142]/40 via-[#D9A441] to-[#2F6B22]/40" />
            <motion.div
              style={{ x: storyX, opacity: storyOpacity }}
              className="absolute flex items-center gap-2 rounded-full border border-[#D9A441]/50 bg-[#FFFDF8] px-4 py-2 text-xs font-medium text-[#19231B] shadow-sm"
            >
              <Sparkles size={14} className="text-[#D9A441]" />
              Consent-shared moment
              <ArrowRight size={13} className="text-[#2F6B22]" />
            </motion.div>
            <div className="mt-8 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-[#2F6B22]">
              <Phone size={13} />
              A better reason to call
            </div>
          </div>

          <motion.div
            style={{ x: laptopX }}
            className="flex w-[250px] flex-col items-center rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-5 text-center"
          >
            <div className="grid size-11 place-items-center rounded-full bg-[#EAF2E4] text-[#2F6B22]">
              <Laptop size={20} />
            </div>
            <p className="mt-3 font-display text-lg font-medium text-[#19231B]">Family Dashboard</p>
            <p className="mt-1 text-xs text-[#687267]">Reminders, safety & shared context</p>
          </motion.div>
        </div>

        {/* Mobile simplified fade-in layout */}
        <div className="flex flex-col items-center gap-4 text-center md:hidden">
          <div className="flex items-center gap-3">
            <div className="grid size-10 place-items-center rounded-full bg-[#EAF2E4] text-[#2F6B22]">
              <Smartphone size={18} />
            </div>
            <ArrowRight size={16} className="text-[#D9A441]" />
            <div className="grid size-10 place-items-center rounded-full bg-[#EAF2E4] text-[#2F6B22]">
              <Laptop size={18} />
            </div>
          </div>
          <p className="text-sm font-medium text-[#19231B]">
            Consent-shared moments flow gently from Maa&apos;s phone to the family dashboard.
          </p>
        </div>
      </div>

      {/* 8-step sequence */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map(([num, title, desc], idx) => (
          <motion.article
            key={num}
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.3 }}
            transition={{ duration: 0.4, delay: idx * 0.04 }}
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
