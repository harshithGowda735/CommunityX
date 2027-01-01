"use client";

import { useState } from "react";
import { motion } from "motion/react";
import {
  Activity,
  ArrowRight,
  Brain,
  Cpu,
  Radio,
  ShieldCheck,
  Smartphone,
  Waves,
} from "lucide-react";

const archCards = [
  {
    icon: Smartphone,
    title: "Voqalize Android SDK",
    tag: "0.1.0-beta.1",
    desc: "Establishes the real-time WebRTC voice session from the native Kotlin + Compose app.",
  },
  {
    icon: Waves,
    title: "Real-time voice runtime",
    tag: "WebRTC · audira-multi",
    desc: "Handles speech input/output, streaming turns, multilingual STT (EN/KN/HI), and aurivox-1/rohan TTS.",
  },
  {
    icon: Brain,
    title: "Sakhie's self-hosted Brain",
    tag: "Python · Agents SDK 0.18.0",
    desc: "Owns intent routing via Groq (openai/gpt-oss-20b), memory recall, reminders, safety follow-ups, and travel state.",
  },
  {
    icon: Activity,
    title: "Voice interaction & lifecycle",
    tag: "Ack · Idle · Streaming",
    desc: "Uses AckConfig, 45s IdleConfig, guaranteed SpeechEnd() on every turn, and chunked urgent safety warnings.",
  },
  {
    icon: ShieldCheck,
    title: "Android & backend actions",
    tag: "FastAPI · Action Gateway",
    desc: "Every action is allowlisted, consent-checked, and executed safely — never automating UPI payments or PINs.",
  },
] as const;

const turnSteps = [
  {
    label: "1. Maa speaks",
    title: "Audio captured on explicit tap",
    detail: "Voice capture starts only when Maa taps Talk or the Quick Settings tile. No covert always-listening microphone.",
  },
  {
    label: "2. Voqalize STT",
    title: "Multilingual transcription",
    detail: "Configured with audira-multi (en-IN, kn, hi, patience=7) so natural pauses and code-switching are respected.",
  },
  {
    label: "3. Brain receives turn",
    title: "Context assembled safely",
    detail: "Sakhie's Brain checks active reminder, pending memory, active Uber travel state, and active safety incident.",
  },
  {
    label: "4. Intent & policy",
    title: "Groq routes a structured tool call",
    detail: "FastAPI validates authorization, consent, allowlists, and hard safety floors (deterministic scam rules & UPI blocks).",
  },
  {
    label: "5. Streaming reply",
    title: "Urgent warning speaks first",
    detail: "SpeechStart → SpeechChunk(s) → guaranteed SpeechEnd() ensures no silent hanging turns even if a tool call fails.",
  },
] as const;

const flowNodes = [
  "Maa speaks",
  "Voqalize SDK",
  "Voqalize runtime",
  "Sakhie Brain",
  "Groq + FastAPI",
  "Action Gateway",
] as const;

export function VoqalizeSection() {
  const [activeStep, setActiveStep] = useState(0);

  return (
    <div className="space-y-12">
      {/* 5-card architecture */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {archCards.map((card, i) => {
          const Icon = card.icon;
          return (
            <motion.article
              key={card.title}
              initial={{ opacity: 0, y: 14 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.4, delay: i * 0.05 }}
              className="rounded-2xl border border-[#E5E6DC] bg-white p-6"
            >
              <div className="flex items-center justify-between">
                <div className="grid size-10 place-items-center rounded-xl bg-[#EAF2E4] text-[#2F6B22]">
                  <Icon size={20} />
                </div>
                <span className="rounded-full bg-[#F0EFE6] px-2.5 py-1 text-[11px] font-medium text-[#687267]">
                  {card.tag}
                </span>
              </div>
              <h3 className="mt-4 text-lg font-semibold text-[#19231B]">{card.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#687267]">{card.desc}</p>
            </motion.article>
          );
        })}

        {/* Clear boundary card */}
        <motion.article
          initial={{ opacity: 0, y: 14 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.25 }}
          transition={{ duration: 0.4, delay: 0.25 }}
          className="rounded-2xl border border-[#D9A441]/45 bg-[#FDF8EC] p-6"
        >
          <div className="grid size-10 place-items-center rounded-xl bg-[#D9A441]/20 text-[#9B6B16]">
            <Cpu size={20} />
          </div>
          <h3 className="mt-4 text-lg font-semibold text-[#19231B]">Clean boundary</h3>
          <p className="mt-2 text-sm leading-relaxed text-[#574A31]">
            Voqalize powers the voice runtime. It does not read SMS inboxes, launch Android apps, execute UPI payments, or dial PSTN numbers.
          </p>
        </motion.article>
      </div>

      {/* Animated architecture flow strip */}
      <div className="rounded-[24px] border border-[#E5E6DC] bg-[#F0EFE6] p-6">
        <p className="mb-4 text-xs font-semibold uppercase tracking-[0.14em] text-[#2F6B22]">
          Real request flow
        </p>
        <div className="flex flex-wrap items-center gap-2">
          {flowNodes.map((node, idx) => (
            <div key={node} className="flex items-center gap-2">
              <motion.div
                initial={{ opacity: 0.7 }}
                whileInView={{ opacity: 1 }}
                viewport={{ once: true }}
                className="flex items-center gap-2 rounded-full border border-[#E5E6DC] bg-white px-3.5 py-2 text-xs font-semibold text-[#19231B]"
              >
                <Radio size={12} className="text-[#7AC142]" />
                {node}
              </motion.div>
              {idx < flowNodes.length - 1 && <ArrowRight size={14} className="text-[#687267]" />}
            </div>
          ))}
        </div>
      </div>

      {/* Interactive Under the Hood voice-turn timeline */}
      <div className="rounded-[24px] border border-[#E5E6DC] bg-white p-6 md:p-8">
        <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
              Under the hood
            </p>
            <h3 className="mt-1 font-display text-2xl font-medium text-[#19231B] md:text-3xl">
              Every conversation has an engineering story.
            </h3>
          </div>
          <p className="text-xs text-[#687267]">Click any step to inspect the real implementation</p>
        </div>

        <div className="mt-6 flex flex-wrap gap-2">
          {turnSteps.map((s, idx) => (
            <button
              key={s.label}
              type="button"
              onClick={() => setActiveStep(idx)}
              className={`rounded-full px-4 py-2 text-xs font-semibold transition ${
                activeStep === idx
                  ? "bg-[#2F6B22] text-white"
                  : "border border-[#E5E6DC] bg-[#F7F6F0] text-[#19231B] hover:border-[#7AC142]"
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>

        <motion.div
          key={activeStep}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="mt-5 rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-5"
        >
          <p className="font-display text-xl font-medium text-[#19231B]">
            {turnSteps[activeStep].title}
          </p>
          <p className="mt-2 text-sm leading-relaxed text-[#687267]">
            {turnSteps[activeStep].detail}
          </p>
        </motion.div>
      </div>
    </div>
  );
}
