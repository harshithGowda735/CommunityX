"use client";

import { useState } from "react";
import { ShieldCheck } from "lucide-react";

type CompanionPreviewProps = {
  motherName: string | null;
  connectionStatus: "active" | "offline";
  lastSessionLanguage?: string | null;
  lastSessionStatus?: string | null;
  transcriptAllowed: boolean;
  lastUpdatedText?: string | null;
};

type DemoPreviewState = "idle" | "listening" | "thinking" | "speaking";

const SWITCHABLE_CHARACTERS = [
  { id: "rohan", label: "Rohan", voice: "aurivox-1/rohan" },
  { id: "aditya", label: "Aditya", voice: "aurivox-1/aditya" },
  { id: "karthik", label: "Karthik", voice: "aurivox-1/karthik" },
  { id: "nikhil", label: "Nikhil", voice: "aurivox-1/nikhil" },
  { id: "priya", label: "Priya", voice: "aurivox-1/priya" },
  { id: "kavya", label: "Kavya", voice: "aurivox-1/kavya" },
] as const;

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
}: CompanionPreviewProps) {
  const [previewState, setPreviewState] = useState<DemoPreviewState>("idle");
  const [selectedChar, setSelectedChar] = useState<string>("rohan");
  const isLive = connectionStatus === "active" && lastSessionStatus === "active";
  const activeMeta = PREVIEW_STATES.find((s) => s.id === previewState) || PREVIEW_STATES[0];
  const currentChar =
    SWITCHABLE_CHARACTERS.find((c) => c.id === selectedChar) || SWITCHABLE_CHARACTERS[0];

  return (
    <section className="rounded-3xl border border-[#E5E6DC] bg-[#FFFFFF] p-6 shadow-sm md:p-7">
      <div className="grid items-center gap-7 lg:grid-cols-[260px_1fr]">
        {/* Mobile-phone-style clean companion preview frame (no pills overlaid on face) */}
        <div className="mx-auto w-[236px] rounded-[34px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_18px_40px_rgba(25,35,27,0.12)]">
          <div className="mx-auto mb-2 h-1.5 w-14 rounded-full bg-[#19231B]/20" />
          <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFDF8] p-3.5 text-center">
            <div
              className={`relative mx-auto overflow-hidden rounded-2xl border-2 bg-[#F7F6F0] transition-colors ${activeMeta.ring}`}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/maga-avatar.jpg"
                alt={`${currentChar.label} — AI companion preview`}
                className="aspect-[4/4.6] w-full object-cover object-top"
              />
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

        {/* Right: Switchable Voqalize characters & honest status */}
        <div className="space-y-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
              Voqalize Avatar · Switchable characters
            </p>
            <h2 className="mt-1 font-display text-2xl font-medium text-[#19231B] md:text-3xl">
              Live Companion Preview
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#687267]">
              On {motherName || "Maa"}&apos;s Android phone, the companion renders natively using{" "}
              <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-xs text-[#19231B]">
                com.voqalize:voqalize-avatar
              </code>{" "}
              with matching voice{" "}
              <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-xs text-[#19231B]">
                {currentChar.voice}
              </code>
              . Mouth shapes (visemes) sync directly with Voqalize&apos;s real-time WebRTC audio —
              no separate video stream and no duplicate microphone.
            </p>
          </div>

          {/* Switchable character picker */}
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#687267]">
              Supported Indian characters
            </p>
            <div className="flex flex-wrap gap-2">
              {SWITCHABLE_CHARACTERS.map((ch) => (
                <button
                  key={ch.id}
                  type="button"
                  onClick={() => setSelectedChar(ch.id)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                    selectedChar === ch.id
                      ? "bg-[#2F6B22] text-white"
                      : "border border-[#E5E6DC] bg-[#F7F6F0] text-[#19231B] hover:border-[#7AC142]"
                  }`}
                >
                  {ch.label}
                </button>
              ))}
            </div>
          </div>

          {/* Interactive preview state selector */}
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
                      ? "bg-[#19231B] text-white"
                      : "border border-[#E5E6DC] bg-[#F7F6F0] text-[#19231B] hover:border-[#7AC142]"
                  }`}
                >
                  {st.label}
                </button>
              ))}
            </div>
            <p className="mt-2 text-xs text-[#687267]">{activeMeta.caption}</p>
          </div>

          {/* Session & consent honesty */}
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
