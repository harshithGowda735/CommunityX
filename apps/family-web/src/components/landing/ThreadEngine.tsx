"use client";

import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { Pause, Play, RotateCcw } from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

type EngineStage = {
  step: number;
  title: string;
  owner: "Voqalize" | "Sakhie";
  role: string;
  line1: string;
  line2: string;
};

// Verified directly against installed voqalize-android-sdk (0.1.0-beta.1),
// voqalize-agent-sdk (0.18.0), services/agent-brain, and services/api.
// No invented latency numbers.
const STAGES: EngineStage[] = [
  {
    step: 1,
    title: "Maa speaks",
    owner: "Sakhie",
    role: "Explicit tap",
    line1: "Audio capture begins only when Maa taps Talk or the Quick Settings tile.",
    line2: "No always-listening microphone running in the background.",
  },
  {
    step: 2,
    title: "Android SDK",
    owner: "Voqalize",
    role: "0.1.0-beta.1",
    line1: "The native Kotlin client uses the Voqalize Android SDK to capture speech.",
    line2: "It manages session state, mute, and clean disconnect handling.",
  },
  {
    step: 3,
    title: "WebRTC session",
    owner: "Voqalize",
    role: "Real-time audio",
    line1: "Voqalize carries live two-way audio over a WebRTC session.",
    line2: "Supports barge-in interruption so Maa can speak naturally.",
  },
  {
    step: 4,
    title: "Speech to text",
    owner: "Voqalize",
    role: "audira-multi",
    line1: "Transcribes English, Kannada, Hindi, and natural mixed speech.",
    line2: "Passes the finished turn to Sakhie's self-hosted Brain.",
  },
  {
    step: 5,
    title: "Brain + LLM",
    owner: "Sakhie",
    role: "Python + Groq",
    line1: "Sakhie Brain (voqalize-agent-sdk 0.18.0) attaches reminders, memory, and travel state.",
    line2: "Groq routes multilingual intent into structured tool proposals.",
  },
  {
    step: 6,
    title: "Safety check + “yes”",
    owner: "Sakhie",
    role: "Guardrails first",
    line1: "Deterministic rules run first for scams, dosage safety, and OTP redaction.",
    line2: "Consequential actions wait for explicit confirmation from Maa.",
  },
  {
    step: 7,
    title: "Action on phone/API",
    owner: "Sakhie",
    role: "FastAPI + Gateway",
    line1: "FastAPI validates auth and consent before storing events or reminders.",
    line2: "Android Action Gateway executes allowlisted actions only — never UPI automation.",
  },
  {
    step: 8,
    title: "Text to speech",
    owner: "Voqalize",
    role: "aurivox-1/rohan",
    line1: "Voqalize streams the spoken reply back in Maa's selected language.",
    line2: "Uses SpeechStart → SpeechChunk → guaranteed SpeechEnd in try/finally.",
  },
  {
    step: 9,
    title: "Maa hears the reply",
    owner: "Sakhie",
    role: "Warm response",
    line1: "Maa hears a calm, clear answer and stays ready for the next turn.",
    line2: "Every turn can be reviewed on the dashboard only if consent allows.",
  },
];

export function ThreadEngine() {
  const [active, setActive] = useState(0);
  const [playing, setPlaying] = useState(true);
  const [interrupted, setInterrupted] = useState(false);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => {
      setInterrupted(false);
      setActive((prev) => (prev + 1) % STAGES.length);
    }, 2400);
    return () => clearInterval(id);
  }, [playing]);

  function handleInterrupt() {
    setPlaying(false);
    setInterrupted(true);
    setActive(0);
  }

  function handlePlay() {
    setInterrupted(false);
    setPlaying(true);
  }

  const current = STAGES[active];

  return (
    <section id="engine" className="mx-auto max-w-[1200px] px-5 py-20 md:py-40">
      <div className="mb-10 flex flex-col justify-between gap-6 md:flex-row md:items-end">
        <div className="max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
            The Voice Engine · backed by Voqalize
          </p>
          <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
            Nine honest stages, cleanly owned.
          </h2>
          <p className="mt-3 text-[18px] leading-relaxed text-[#687267]">
            Voqalize handles the real-time voice transport, speech-to-text, and text-to-speech.
            Sakhie owns context, safety rules, consent, and phone actions.
          </p>
        </div>

        {/* Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handlePlay}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold transition ${
              playing
                ? "bg-[#2F6B22] text-white"
                : "border border-[#E5E6DC] bg-white text-[#19231B] hover:border-[#7AC142]"
            }`}
          >
            <Play size={13} />
            Play
          </button>
          <button
            type="button"
            onClick={() => setPlaying(false)}
            className={`inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-xs font-semibold transition ${
              !playing && !interrupted
                ? "bg-[#19231B] text-white"
                : "border border-[#E5E6DC] bg-white text-[#19231B] hover:border-[#7AC142]"
            }`}
          >
            <Pause size={13} />
            Pause
          </button>
          <button
            type="button"
            onClick={handleInterrupt}
            className="inline-flex items-center gap-1.5 rounded-full border border-[#D9A441] bg-[#FDF8EC] px-4 py-2 text-xs font-semibold text-[#8C6115] transition hover:bg-[#D9A441]/20"
          >
            <RotateCcw size={13} />
            Interrupt
          </button>
        </div>
      </div>

      {/* Legend */}
      <div className="mb-6 flex flex-wrap items-center gap-5 text-xs font-medium text-[#687267]">
        <span className="inline-flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-[#7AC142]" />
          Voqalize (SDK · WebRTC · STT · TTS)
        </span>
        <span className="inline-flex items-center gap-2">
          <span className="size-2.5 rounded-full bg-[#D9A441]" />
          Sakhie (Brain · Safety · Phone/API)
        </span>
        {interrupted && (
          <span className="rounded-full bg-[#FDF8EC] px-3 py-0.5 text-[#8C6115]">
            Interrupted — returned to listening
          </span>
        )}
      </div>

      {/* Pipeline: Horizontal on desktop, vertical on mobile */}
      <div className="relative">
        {/* Desktop thread line */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute left-4 right-4 top-[26px] hidden h-[2px] bg-[#E5E6DC] lg:block"
        >
          <motion.div
            animate={{ scaleX: (active + 0.5) / STAGES.length }}
            transition={{ duration: 0.45, ease: EASE }}
            className="h-full origin-left bg-[#2F6B22]"
          />
        </div>

        {/* Mobile vertical thread line */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-4 left-[23px] top-4 w-[2px] bg-[#E5E6DC] lg:hidden"
        />

        <div className="grid grid-cols-1 gap-3 lg:grid-cols-9 lg:gap-2">
          {STAGES.map((stage, idx) => {
            const isActive = idx === active;
            const isVoqalize = stage.owner === "Voqalize";
            return (
              <motion.button
                key={stage.step}
                type="button"
                onClick={() => {
                  setPlaying(false);
                  setInterrupted(false);
                  setActive(idx);
                }}
                animate={{
                  y: isActive ? -6 : 0,
                }}
                transition={{ duration: 0.3, ease: EASE }}
                className={`relative flex items-center gap-4 rounded-2xl border p-3.5 text-left transition lg:flex-col lg:items-center lg:gap-2 lg:px-2 lg:py-3 lg:text-center ${
                  isActive
                    ? isVoqalize
                      ? "border-[#7AC142] bg-[#FFFFFF] shadow-[0_8px_24px_rgba(122,193,66,0.18)]"
                      : "border-[#D9A441] bg-[#FFFFFF] shadow-[0_8px_24px_rgba(217,164,65,0.20)]"
                    : "border-[#E5E6DC] bg-[#FFFFFF]/80 hover:border-[#19231B]/30"
                }`}
              >
                {/* Stage dot / number */}
                <span
                  className={`relative z-10 grid size-7 shrink-0 place-items-center rounded-full text-xs font-semibold ${
                    isVoqalize
                      ? isActive
                        ? "bg-[#2F6B22] text-white"
                        : "bg-[#EAF2E4] text-[#2F6B22]"
                      : isActive
                      ? "bg-[#D9A441] text-[#19231B]"
                      : "bg-[#FDF8EC] text-[#8C6115]"
                  }`}
                >
                  {stage.step}
                </span>

                <div className="min-w-0">
                  <p className="text-xs font-semibold leading-snug text-[#19231B]">{stage.title}</p>
                  <span
                    className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[10px] font-medium ${
                      isVoqalize
                        ? "bg-[#EAF2E4] text-[#2F6B22]"
                        : "bg-[#FDF8EC] text-[#8C6115]"
                    }`}
                  >
                    {stage.owner}
                  </span>
                </div>
              </motion.button>
            );
          })}
        </div>
      </div>

      {/* Active stage two-line explanation */}
      <motion.div
        key={current.step}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.28, ease: EASE }}
        className="mt-8 rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:flex md:items-center md:justify-between md:gap-8"
      >
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-pixel text-xs text-[#687267]">STAGE 0{current.step} / 09</span>
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                current.owner === "Voqalize"
                  ? "bg-[#EAF2E4] text-[#2F6B22]"
                  : "bg-[#FDF8EC] text-[#8C6115]"
              }`}
            >
              {current.owner} · {current.role}
            </span>
          </div>
          <h3 className="mt-2 font-display text-2xl font-medium text-[#19231B]">
            {current.title}
          </h3>
          <p className="mt-2 text-sm leading-relaxed text-[#687267]">{current.line1}</p>
          <p className="mt-1 text-sm leading-relaxed text-[#687267]">{current.line2}</p>
        </div>
      </motion.div>
    </section>
  );
}
