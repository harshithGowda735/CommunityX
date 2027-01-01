"use client";

import { useState } from "react";
import { motion } from "motion/react";
import {
  Activity,
  Brain,
  Cpu,
  Gauge,
  Mic,
  ShieldCheck,
  Smartphone,
  Waves,
} from "lucide-react";

const nodes = [
  {
    id: "maa",
    icon: Mic,
    label: "Maa speaks",
    sub: "EN · KN · HI",
    tag: "Explicit tap",
    color: "#2F6B22",
    detail:
      "Voice capture starts only when Maa taps Talk or the Quick Settings tile. Zero covert always-listening microphone.",
  },
  {
    id: "sdk",
    icon: Smartphone,
    label: "Voqalize SDK",
    sub: "0.1.0-beta.1",
    tag: "Android WebRTC",
    color: "#2F6B22",
    detail:
      "Native Kotlin + Compose client opens a secure WebRTC audio session to Voqalize Runtime with low-jitter cellular UDP.",
  },
  {
    id: "runtime",
    icon: Waves,
    label: "Voqalize Runtime",
    sub: "audira-multi",
    tag: "STT + TTS + Turns",
    color: "#D9A441",
    detail:
      "Handles real-time speech input/output, multilingual STT (en-IN, kn, hi, patience=7), aurivox-1/rohan TTS, AckConfig, and 45s IdleConfig.",
  },
  {
    id: "brain",
    icon: Brain,
    label: "Sakhie Brain",
    sub: "Python · v0.8.0",
    tag: "Agents SDK 0.18.0",
    color: "#2F6B22",
    detail:
      "Self-hosted Brain owns context: active reminders, confirmed memories, Uber travel state, active safety incidents, and guaranteed SpeechEnd().",
  },
  {
    id: "policy",
    icon: ShieldCheck,
    label: "Groq + FastAPI",
    sub: "openai/gpt-oss-20b",
    tag: "Policy & Safety",
    color: "#2F6B22",
    detail:
      "Groq routes multilingual intent into structured tool calls. FastAPI enforces auth, consent, deterministic scam rules, and financial-app 403 blocks.",
  },
  {
    id: "gateway",
    icon: Cpu,
    label: "Action Gateway",
    sub: "Android OS",
    tag: "Validated only",
    color: "#D9A441",
    detail:
      "Executes allowlisted actions only: direct YouTube autoplay, Uber handoff, floating bubble, PhonePe/GPay safe launch, and opt-in NotificationListener.",
  },
] as const;

const liveMetrics = [
  { value: "70 ms", label: "WebRTC RTT", note: "cellular, udp" },
  { value: "0.0%", label: "Packet loss", note: "live session f0bde65f" },
  { value: "2 ms", label: "Audio jitter", note: "concealed 0.4%" },
  { value: "1.14 s", label: "Session connect", note: "835 ms answer + 307 ms ICE" },
  { value: "1.21 s", label: "Agent ready", note: "from call start" },
] as const;

const turnSteps = [
  {
    label: "1. Audio capture",
    title: "Explicit tap to speak",
    detail: "No always-listening mic. Audio starts on tap via the main circle button or Quick Settings tile.",
  },
  {
    label: "2. Voqalize STT",
    title: "Multilingual recognition",
    detail: "audira-multi recognizes English, Kannada, Hindi, and natural code-switching with patience=7.",
  },
  {
    label: "3. Brain context",
    title: "Real state attached",
    detail: "Reads active reminder, pending memory, active Uber handoff, and any open safety incident before routing.",
  },
  {
    label: "4. Safety & policy",
    title: "Deterministic guardrails first",
    detail: "FastAPI validates consent, OTP redaction, allowlists, and hard blocks on UPI automation before any action executes.",
  },
  {
    label: "5. Streaming reply",
    title: "Urgent warning speaks first",
    detail: "SpeechStart → incremental SpeechChunk(s) → guaranteed SpeechEnd() inside try/finally so turns never stall in silence.",
  },
] as const;

export function VoqalizeSection() {
  const [selectedNode, setSelectedNode] = useState(2); // highlight Voqalize Runtime by default
  const [activeStep, setActiveStep] = useState(0);

  return (
    <div className="space-y-8">
      {/* ANIMATED ARCHITECTURE CANVAS */}
      <div className="relative overflow-hidden rounded-[26px] border border-[#E5E6DC] bg-gradient-to-br from-[#FFFFFF] via-[#F7F6F0] to-[#EAF2E4]/70 p-6 shadow-[0_14px_40px_rgba(25,35,27,0.05)] md:p-9">
        {/* Subtle whisper grid */}
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.26]"
          style={{
            backgroundImage:
              "linear-gradient(to right, #D8DACD 1px, transparent 1px), linear-gradient(to bottom, #D8DACD 1px, transparent 1px)",
            backgroundSize: "28px 28px",
          }}
        />

        <div className="relative">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#E5E6DC] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#2F6B22]">
              <span className="relative flex size-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#7AC142] opacity-75" />
                <span className="relative inline-flex size-2 rounded-full bg-[#2F6B22]" />
              </span>
              Interactive Architecture · Click any node
            </div>
            <span className="text-[11px] font-medium text-[#687267]">
              Voice runtime separated from reasoning & execution
            </span>
          </div>

          {/* Animated pipeline row */}
          <div className="relative grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            {/* Desktop animated travelling pulse line */}
            <div className="pointer-events-none absolute left-6 right-6 top-10 hidden h-[2px] overflow-hidden bg-[#E5E6DC] lg:block">
              <motion.div
                animate={{ x: ["-30%", "130%"] }}
                transition={{ duration: 3.4, repeat: Infinity, ease: "linear" }}
                className="h-full w-1/3 bg-gradient-to-r from-transparent via-[#7AC142] to-transparent"
              />
            </div>

            {nodes.map((node, idx) => {
              const Icon = node.icon;
              const isActive = selectedNode === idx;
              return (
                <motion.button
                  key={node.id}
                  type="button"
                  onClick={() => setSelectedNode(idx)}
                  whileHover={{ y: -3 }}
                  whileTap={{ scale: 0.98 }}
                  className={`relative flex flex-col items-center rounded-2xl border p-4 text-center transition ${
                    isActive
                      ? "border-[#2F6B22] bg-white shadow-[0_10px_28px_rgba(47,107,34,0.14)]"
                      : "border-[#E5E6DC] bg-white/85 hover:border-[#7AC142]"
                  }`}
                >
                  <div
                    className={`relative grid size-11 place-items-center rounded-xl transition ${
                      isActive ? "bg-[#2F6B22] text-white" : "bg-[#EAF2E4] text-[#2F6B22]"
                    }`}
                  >
                    <Icon size={20} />
                    {isActive && (
                      <motion.span
                        animate={{ scale: [1, 1.45, 1], opacity: [0.5, 0, 0.5] }}
                        transition={{ duration: 2, repeat: Infinity }}
                        className="absolute inset-0 rounded-xl border border-[#7AC142]"
                      />
                    )}
                  </div>
                  <p className="mt-3 text-sm font-semibold text-[#19231B]">{node.label}</p>
                  <p className="mt-0.5 font-pixel text-[10px] text-[#2F6B22]">{node.sub}</p>
                  <span className="mt-2 rounded-full bg-[#F0EFE6] px-2 py-0.5 text-[10px] font-medium text-[#687267]">
                    {node.tag}
                  </span>
                </motion.button>
              );
            })}
          </div>

          {/* Active node detail drawer */}
          <motion.div
            key={selectedNode}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
            className="mt-6 flex flex-col gap-3 rounded-2xl border border-[#E5E6DC] bg-white/95 p-5 sm:flex-row sm:items-center sm:justify-between"
          >
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
                {nodes[selectedNode].tag}
              </p>
              <p className="mt-1 font-display text-xl font-medium text-[#19231B]">
                {nodes[selectedNode].label}
              </p>
              <p className="mt-1 max-w-2xl text-sm leading-relaxed text-[#687267]">
                {nodes[selectedNode].detail}
              </p>
            </div>
            <div className="shrink-0 rounded-xl border border-[#E5E6DC] bg-[#EAF2E4] px-3.5 py-2 text-xs font-medium text-[#2F6B22]">
              Voice runtime · Reasoning · Safety<br />
              cleanly separated across layers.
            </div>
          </motion.div>
        </div>
      </div>

      {/* REAL MEASURED LATENCY & QUALITY STRIP */}
      <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:p-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Gauge size={18} className="text-[#2F6B22]" />
            <h3 className="font-display text-xl font-medium text-[#19231B]">
              Measured real-device Voqalize WebRTC telemetry
            </h3>
          </div>
          <span className="rounded-full bg-[#EAF2E4] px-3 py-1 text-[11px] font-semibold text-[#2F6B22]">
            iQOO I2302 · session f0bde65f · cellular UDP
          </span>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {liveMetrics.map((m, idx) => (
            <motion.div
              key={m.label}
              initial={{ opacity: 0, y: 10 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.35, delay: idx * 0.05 }}
              className="rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-4"
            >
              <p className="font-display text-2xl font-semibold text-[#2F6B22]">{m.value}</p>
              <p className="mt-1 text-xs font-semibold text-[#19231B]">{m.label}</p>
              <p className="mt-0.5 text-[11px] text-[#687267]">{m.note}</p>
            </motion.div>
          ))}
        </div>
        <p className="mt-3 text-[11px] text-[#687267]">
          Values captured directly from live Android logcat on physical device <code className="text-[#19231B]">10BE7C2JB4000E3</code>. Configured speech languages: <strong className="text-[#19231B]">English (en-IN), Kannada (kn), and Hindi (hi)</strong> via <code className="text-[#19231B]">audira-multi</code>.
        </p>
      </div>

      {/* INTERACTIVE UNDER THE HOOD TURN TIMELINE */}
      <div className="rounded-[24px] border border-[#E5E6DC] bg-white p-6 md:p-8">
        <div className="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
              <Activity size={13} />
              Under the hood
            </p>
            <h3 className="mt-1 font-display text-2xl font-medium text-[#19231B] md:text-3xl">
              Every conversation has an engineering story.
            </h3>
          </div>
          <p className="text-xs text-[#687267]">Click any step to inspect how it works</p>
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
