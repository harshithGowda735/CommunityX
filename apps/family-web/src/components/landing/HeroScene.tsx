"use client";

import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  CheckCircle2,
  Mic,
  Play,
  ShieldCheck,
  Sparkles,
  Square,
  Volume2,
} from "lucide-react";

type DemoScene = {
  id: string;
  label: string;
  maaText: string;
  workingText: string;
  sakhieText: string;
  dashTitle: string;
  dashPill: string;
  dashBody: string;
  footerSub: string;
};

const DEMO_SCENES: DemoScene[] = [
  {
    id: "medicine",
    label: "Medicine",
    maaText: "“Maga, should I take my morning medicine now?”",
    workingText: "Checking confirmed reminder…",
    sakhieText: "“Yes Maa, your reminder says to take it before food.”",
    dashTitle: "Morning medicine",
    dashPill: "Acknowledged",
    dashBody: "Before-food reminder spoken aloud and acknowledged by Maa.",
    footerSub: "Prescription-confirmed · Never guesses dosage",
  },
  {
    id: "bhajan",
    label: "Bhajan",
    maaText: "“Beta, play a Hanuman bhajan for me.”",
    workingText: "Opening YouTube playback…",
    sakhieText: "“Playing Hanuman bhajan for you now, Maa.”",
    dashTitle: "Voice action",
    dashPill: "Active",
    dashBody: "Maa asked for a Hanuman bhajan. Opened on YouTube.",
    footerSub: "Natural speech · EN · KN · HI",
  },
  {
    id: "temple",
    label: "Temple ride",
    maaText: "“I want to go to ISKCON temple.”",
    workingText: "Opening Uber with destination…",
    sakhieText: "“Opening Uber, Maa. Tell me the auto fare you see.”",
    dashTitle: "Temple travel",
    dashPill: "In Uber",
    dashBody: "ISKCON Temple prefilled. Waiting for Maa to report the fare.",
    footerSub: "User-reported fare · Never auto-books",
  },
  {
    id: "safety",
    label: "Safety check",
    maaText: "“Someone sent a bank KYC link. Should I open it?”",
    workingText: "Running deterministic safety check…",
    sakhieText: "“Wait Maa, please don't open it or share any OTP.”",
    dashTitle: "Safety Centre",
    dashPill: "Warned",
    dashBody: "Suspicious link flagged. OTP digits redacted on device.",
    footerSub: "On-device redaction · Zero SMS scraping",
  },
];

type TurnPhase = "maa" | "working" | "sakhie";

export function HeroScene() {
  const [sceneIdx, setSceneIdx] = useState(0);
  const [phase, setPhase] = useState<TurnPhase>("maa");
  const [isSpeakingDemo, setIsSpeakingDemo] = useState(false);

  const scene = DEMO_SCENES[sceneIdx];
  const bars = [10, 20, 28, 16, 26, 14, 22, 12];

  const stopSpeech = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setIsSpeakingDemo(false);
  }, []);

  // Auto-cycle through Maa speaks -> Sakhie works -> Sakhie replies
  useEffect(() => {
    if (isSpeakingDemo) return;
    const delay = phase === "working" ? 1500 : 2800;
    const timer = setTimeout(() => {
      if (phase === "maa") {
        setPhase("working");
      } else if (phase === "working") {
        setPhase("sakhie");
      } else {
        setPhase("maa");
        setSceneIdx((i) => (i + 1) % DEMO_SCENES.length);
      }
    }, delay);
    return () => clearTimeout(timer);
  }, [phase, isSpeakingDemo]);

  useEffect(() => {
    return () => stopSpeech();
  }, [stopSpeech]);

  const playVoiceDemo = () => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (isSpeakingDemo) {
      stopSpeech();
      return;
    }

    stopSpeech();
    setIsSpeakingDemo(true);
    setPhase("maa");

    const maaUtterance = new SpeechSynthesisUtterance(
      scene.maaText.replaceAll("“", "").replaceAll("”", "")
    );
    maaUtterance.lang = "en-IN";
    maaUtterance.rate = 0.94;
    maaUtterance.pitch = 0.92;

    const sakhieUtterance = new SpeechSynthesisUtterance(
      scene.sakhieText.replaceAll("“", "").replaceAll("”", "")
    );
    sakhieUtterance.lang = "en-IN";
    sakhieUtterance.rate = 0.98;
    sakhieUtterance.pitch = 1.05;

    maaUtterance.onend = () => {
      setPhase("working");
      setTimeout(() => {
        setPhase("sakhie");
        window.speechSynthesis.speak(sakhieUtterance);
      }, 650);
    };
    sakhieUtterance.onend = () => setIsSpeakingDemo(false);
    sakhieUtterance.onerror = () => setIsSpeakingDemo(false);
    maaUtterance.onerror = () => setIsSpeakingDemo(false);

    window.speechSynthesis.speak(maaUtterance);
  };

  return (
    <div className="space-y-5">
      {/* Side-by-side Maa's Phone & Family Dashboard Laptop */}
      <div className="relative flex flex-col items-center justify-center gap-6 sm:flex-row sm:items-end sm:gap-5">
        {/* LEFT: Maa's Mobile showing live Maa -> Working -> Sakhie conversation */}
        <div className="relative z-10 w-[208px] shrink-0 rounded-[28px] border-[3px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_22px_50px_rgba(25,35,27,0.14)]">
          <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-[#19231B]/20" />
          <div className="flex h-[292px] flex-col justify-between rounded-[20px] border border-[#E5E6DC] bg-white p-3">
            {/* Phone Header */}
            <div className="flex items-center justify-between">
              <span className="font-pixel text-[11px] font-semibold text-[#2F6B22]">
                Sakhie
              </span>
              <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 font-devanagari text-[9px] font-semibold text-[#2F6B22]">
                हिंदी · ಕನ್ನಡ
              </span>
            </div>

            {/* Active Voice Orb + Waveform */}
            <div className="flex flex-col items-center text-center">
              <div
                className={`relative grid size-14 place-items-center rounded-full ${
                  phase === "maa"
                    ? "bg-[#EAF2E4]"
                    : phase === "working"
                    ? "bg-[#FDF8EC]"
                    : "bg-[#EAF2E4]"
                }`}
              >
                <motion.div
                  animate={{ scale: [1, 1.24, 1], opacity: [0.55, 0.1, 0.55] }}
                  transition={{ duration: 1.9, repeat: Infinity, ease: "easeInOut" }}
                  className={`absolute inset-0 rounded-full ${
                    phase === "working" ? "bg-[#D9A441]/45" : "bg-[#7AC142]/45"
                  }`}
                />
                <div
                  className={`relative grid size-10 place-items-center rounded-full text-white ${
                    phase === "working" ? "bg-[#B88324]" : "bg-[#2F6B22]"
                  }`}
                >
                  {phase === "sakhie" ? (
                    <Volume2 size={18} />
                  ) : phase === "working" ? (
                    <Sparkles size={17} />
                  ) : (
                    <Mic size={18} />
                  )}
                </div>
              </div>

              <div className="mt-2 flex h-5 items-center gap-0.5">
                {bars.map((h, i) => (
                  <motion.span
                    key={i}
                    animate={{
                      height:
                        phase === "working"
                          ? [4, 9, 4]
                          : [Math.max(4, h * 0.25), h * 0.65, Math.max(4, h * 0.25)],
                    }}
                    transition={{
                      duration: phase === "working" ? 0.8 : 0.95,
                      repeat: Infinity,
                      delay: i * 0.08,
                    }}
                    className={`w-1 rounded-full ${
                      phase === "working" ? "bg-[#B88324]" : "bg-[#2F6B22]"
                    }`}
                  />
                ))}
              </div>
              <p className="mt-1 font-pixel text-[9px] uppercase tracking-wider text-[#2F6B22]">
                {phase === "maa"
                  ? "Maa speaking"
                  : phase === "working"
                  ? "Sakhie working"
                  : "Sakhie replying"}
              </p>
            </div>

            {/* Live Back-and-Forth Chat Bubbles */}
            <div className="space-y-1.5 text-left">
              <div
                className={`rounded-xl px-2.5 py-1.5 text-[10px] leading-snug transition ${
                  phase === "maa"
                    ? "border border-[#7AC142] bg-[#EAF2E4] font-medium text-[#19231B]"
                    : "bg-[#F7F6F0] text-[#687267]"
                }`}
              >
                <span className="block text-[8px] font-semibold uppercase tracking-wide text-[#2F6B22]">
                  Maa
                </span>
                {scene.maaText}
              </div>

              <AnimatePresence mode="wait">
                {phase === "working" ? (
                  <motion.div
                    key="working"
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -4 }}
                    className="rounded-xl border border-[#D9A441]/60 bg-[#FDF8EC] px-2.5 py-1.5 text-[10px] font-medium text-[#8C6115]"
                  >
                    {scene.workingText}
                  </motion.div>
                ) : (
                  <motion.div
                    key="reply"
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -4 }}
                    className={`rounded-xl px-2.5 py-1.5 text-[10px] leading-snug transition ${
                      phase === "sakhie"
                        ? "border border-[#2F6B22] bg-[#2F6B22] font-medium text-white"
                        : "bg-[#F7F6F0] text-[#687267]"
                    }`}
                  >
                    <span
                      className={`block text-[8px] font-semibold uppercase tracking-wide ${
                        phase === "sakhie" ? "text-[#EAF2E4]" : "text-[#687267]"
                      }`}
                    >
                      Sakhie
                    </span>
                    {scene.sakhieText}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </div>

        {/* Travelling pulse between devices */}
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
                    key={scene.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    transition={{ duration: 0.3 }}
                    className="rounded-xl border border-[#D9A441]/50 bg-[#FDF8EC] p-3"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-[#19231B]">
                        {scene.dashTitle}
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[10px] font-semibold text-[#2F6B22]">
                        <CheckCircle2 size={10} />
                        {scene.dashPill}
                      </span>
                    </div>
                    <p className="mt-1.5 text-[11px] leading-snug text-[#574A31]">
                      {scene.dashBody}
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
                  <p className="mt-1 text-[10px] text-[#687267]">{scene.footerSub}</p>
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

      {/* Controls: Hear voice demo + Scene switcher */}
      <div className="flex flex-wrap items-center justify-center gap-2 sm:justify-end">
        <button
          type="button"
          onClick={playVoiceDemo}
          className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
            isSpeakingDemo
              ? "bg-[#19231B] text-white"
              : "bg-[#2F6B22] text-white hover:bg-[#25551B]"
          }`}
        >
          {isSpeakingDemo ? <Square size={11} /> : <Play size={11} />}
          {isSpeakingDemo ? "Stop voice" : "Hear voice demo"}
        </button>

        {DEMO_SCENES.map((st, idx) => (
          <button
            key={st.id}
            type="button"
            onClick={() => {
              stopSpeech();
              setSceneIdx(idx);
              setPhase("maa");
            }}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
              sceneIdx === idx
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
