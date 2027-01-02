"use client";

import { useState } from "react";
import { Mic, Radio, ShieldCheck, Sparkles, Volume2 } from "lucide-react";

type MagaPreviewProps = {
  motherName: string | null;
  connectionStatus: "active" | "offline";
  lastSessionLanguage?: string | null;
  lastSessionStatus?: string | null;
  transcriptAllowed: boolean;
  lastUpdatedText?: string | null;
};

type DemoPreviewState = "idle" | "listening" | "thinking" | "speaking";

const PREVIEW_STATES: {
  id: DemoPreviewState;
  label: string;
  caption: string;
  ring: string;
}[] = [
  {
    id: "idle",
    label: "Idle",
    caption: "Calm resting presence waiting for Maa to tap Talk.",
    ring: "border-[#E5E6DC]",
  },
  {
    id: "listening",
    label: "Listening",
    caption: "Attentive while Maa speaks in Kannada, Hindi, or English.",
    ring: "border-[#7AC142]",
  },
  {
    id: "thinking",
    label: "Thinking",
    caption: "Checking reminders, memory & safety rules before replying.",
    ring: "border-[#D9A441]",
  },
  {
    id: "speaking",
    label: "Speaking",
    caption: "Real-time lip sync driven by Voqalize viseme events on Android.",
    ring: "border-[#2F6B22]",
  },
];

function formatLanguageLabel(code?: string | null): string {
  if (!code) return "EN · KN · HI";
  if (code.startsWith("kn")) return "ಕನ್ನಡ (kn-IN)";
  if (code.startsWith("hi")) return "हिंदी (hi-IN)";
  if (code.startsWith("en")) return "English (en-IN)";
  return code;
}

export function MeetMagaCard({
  motherName,
  connectionStatus,
  lastSessionLanguage,
  lastSessionStatus,
  transcriptAllowed,
  lastUpdatedText,
}: MagaPreviewProps) {
  const [previewState, setPreviewState] = useState<DemoPreviewState>("idle");
  const isLive = connectionStatus === "active" && lastSessionStatus === "active";
  const activeMeta = PREVIEW_STATES.find((s) => s.id === previewState) || PREVIEW_STATES[0];

  return (
    <section className="rounded-3xl border border-[#E5E6DC] bg-[#FFFFFF] p-6 shadow-sm md:p-7">
      <div className="grid items-center gap-7 lg:grid-cols-[260px_1fr]">
        {/* Mobile-phone-style Maga preview frame */}
        <div className="mx-auto w-[236px] rounded-[34px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_18px_40px_rgba(25,35,27,0.12)]">
          <div className="mx-auto mb-2 h-1.5 w-14 rounded-full bg-[#19231B]/20" />
          <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFDF8] p-3.5 text-center">
            <div className="mb-2.5 flex items-center justify-between text-[10px]">
              <span className="font-semibold text-[#2F6B22]">Maga</span>
              <span
                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-semibold ${
                  isLive
                    ? "bg-[#EAF2E4] text-[#2F6B22]"
                    : "bg-[#F0EFE6] text-[#687267]"
                }`}
              >
                <span
                  className={`size-1.5 rounded-full ${
                    isLive ? "bg-[#2F6B22]" : "bg-[#687267]"
                  }`}
                />
                {isLive ? "Live session" : "Preview"}
              </span>
            </div>

            <div
              className={`relative mx-auto overflow-hidden rounded-2xl border-2 bg-[#F7F6F0] transition-colors ${activeMeta.ring}`}
            >
              {/* Same consistent realistic Maga portrait used as Android offline/fallback identity */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/maga-avatar.jpg"
                alt="Maga — Maa's AI companion"
                className="aspect-[4/4.6] w-full object-cover object-top"
              />
              <div className="absolute inset-x-2 bottom-2 flex items-center justify-center gap-1.5 rounded-full bg-[#19231B]/75 px-3 py-1 text-[10px] font-medium text-white backdrop-blur-sm">
                {previewState === "listening" && <Mic size={11} className="text-[#7AC142]" />}
                {previewState === "thinking" && <Sparkles size={11} className="text-[#D9A441]" />}
                {previewState === "speaking" && <Volume2 size={11} className="text-[#7AC142]" />}
                {previewState === "idle" && <Radio size={11} className="text-white/80" />}
                <span>{isLive ? "Session connected" : activeMeta.label}</span>
              </div>
            </div>

            <p className="mt-2.5 text-[11px] font-semibold text-[#19231B]">
              {formatLanguageLabel(lastSessionLanguage)}
            </p>
            <p className="mt-0.5 text-[10px] leading-snug text-[#687267]">
              {isLive
                ? `Connected to ${motherName || "Maa"}'s active voice call.`
                : "Offline preview — no live call active."}
            </p>
          </div>
        </div>

        {/* Right: Companion explanation & honest status */}
        <div className="space-y-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
              Voqalize Avatar · Character: rohan
            </p>
            <h2 className="mt-1 font-display text-2xl font-medium text-[#19231B] md:text-3xl">
              Meet Maga — Maa&apos;s AI Companion
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#687267]">
              On {motherName || "Maa"}&apos;s Android phone, Maga renders natively using{" "}
              <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-xs text-[#19231B]">
                com.voqalize:voqalize-avatar
              </code>{" "}
              with voice{" "}
              <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-xs text-[#19231B]">
                aurivox-1/rohan
              </code>
              . Mouth shapes (visemes) sync directly with Voqalize&apos;s real-time WebRTC audio —
              no separate video stream and no duplicate microphone.
            </p>
          </div>

          {/* Interactive preview state selector (clearly labelled as UI preview) */}
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#687267]">
              Avatar state preview
            </p>
            <div className="flex flex-wrap gap-2">
              {PREVIEW_STATES.map((st) => (
                <button
                  key={st.id}
                  type="button"
                  onClick={() => setPreviewState(st.id)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                    previewState === st.id
                      ? "bg-[#2F6B22] text-white"
                      : "border border-[#E5E6DC] bg-[#F7F6F0] text-[#19231B] hover:border-[#7AC142]"
                  }`}
                >
                  {st.label}
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-[#687267]">{activeMeta.caption}</p>
          </div>

          {/* Conversation / consent honesty box */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-3.5 text-xs">
              <p className="font-semibold text-[#19231B]">Session state</p>
              <p className="mt-1 text-[#687267]">
                {isLive
                  ? `Active voice session · ${formatLanguageLabel(lastSessionLanguage)}`
                  : lastUpdatedText
                  ? `Mother currently offline · Last seen ${lastUpdatedText}`
                  : "Waiting for mother's phone to start a call."}
              </p>
            </div>

            <div className="rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-3.5 text-xs">
              <p className="flex items-center gap-1.5 font-semibold text-[#19231B]">
                <ShieldCheck size={13} className="text-[#2F6B22]" />
                Consent boundary
              </p>
              <p className="mt-1 text-[#687267]">
                {transcriptAllowed
                  ? "Transcript sharing is enabled by Maa. No separate audio stream runs in this dashboard."
                  : "Transcript sharing is currently disabled by Maa. Only permitted status metadata is shown."}
              </p>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
