"use client";

import { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { listCharacters, type CharacterInfo } from "@voqalize/avatar";

type CompanionPreviewProps = {
  motherName: string | null;
  connectionStatus: "active" | "offline";
  lastSessionLanguage?: string | null;
  lastSessionStatus?: string | null;
  transcriptAllowed: boolean;
  lastUpdatedText?: string | null;
};

type DemoPreviewState = "idle" | "listening" | "thinking" | "speaking";

const PREFERRED_ORDER = ["rohan", "aditya", "karthik", "nikhil", "priya", "kavya"];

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

function capitalize(name: string): string {
  return name ? name[0].toUpperCase() + name.slice(1) : name;
}

export function MeetMagaCard({
  motherName,
  connectionStatus,
  lastSessionLanguage,
  lastSessionStatus,
  transcriptAllowed,
  lastUpdatedText,
}: CompanionPreviewProps) {
  const [characters, setCharacters] = useState<CharacterInfo[]>([]);
  const [loadingChars, setLoadingChars] = useState(true);
  const [charError, setCharError] = useState<string | null>(null);
  const [selectedCharName, setSelectedCharName] = useState<string>("rohan");
  const [previewState, setPreviewState] = useState<DemoPreviewState>("idle");

  useEffect(() => {
    let active = true;
    listCharacters()
      .then((roster) => {
        if (!active) return;
        const indian = roster.filter(
          (c) =>
            c.ethnicity.includes("south-asian") &&
            (c.languages.some((l) => l.startsWith("kn") || l.startsWith("hi")) ||
              PREFERRED_ORDER.includes(c.name))
        );
        const list = indian.length > 0 ? indian : [...roster];
        list.sort((a, b) => {
          const ia = PREFERRED_ORDER.indexOf(a.name);
          const ib = PREFERRED_ORDER.indexOf(b.name);
          if (ia !== -1 && ib !== -1) return ia - ib;
          if (ia !== -1) return -1;
          if (ib !== -1) return 1;
          return a.name.localeCompare(b.name);
        });
        setCharacters(list);
        if (list.length > 0 && !list.some((c) => c.name === "rohan")) {
          setSelectedCharName(list[0].name);
        }
        setCharError(null);
      })
      .catch((err) => {
        if (!active) return;
        setCharError(
          err instanceof Error ? err.message : "Could not load Voqalize characters."
        );
      })
      .finally(() => {
        if (active) setLoadingChars(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const currentChar =
    characters.find((c) => c.name === selectedCharName) || characters[0] || null;
  const isLive = connectionStatus === "active" && lastSessionStatus === "active";
  const activeMeta = PREVIEW_STATES.find((s) => s.id === previewState) || PREVIEW_STATES[0];

  return (
    <section className="rounded-3xl border border-[#E5E6DC] bg-[#FFFFFF] p-6 shadow-sm md:p-7">
      <div className="grid items-center gap-7 lg:grid-cols-[260px_1fr]">
        {/* Mobile-phone-style preview frame displaying the real Voqalize character face */}
        <div className="mx-auto w-[236px] rounded-[34px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-2.5 shadow-[0_18px_40px_rgba(25,35,27,0.12)]">
          <div className="mx-auto mb-2 h-1.5 w-14 rounded-full bg-[#19231B]/20" />
          <div className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFDF8] p-3.5 text-center">
            <div
              className={`relative mx-auto overflow-hidden rounded-2xl border-2 bg-[#F7F6F0] transition-colors ${activeMeta.ring}`}
            >
              {currentChar?.still ? (
                /* Real Voqalize character still fetched directly from @voqalize/avatar runtime */
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  key={currentChar.name}
                  src={currentChar.still}
                  alt={`Voqalize character ${capitalize(currentChar.name)}`}
                  className="aspect-[4/4.6] w-full object-cover object-top"
                />
              ) : (
                <div className="flex aspect-[4/4.6] w-full items-center justify-center p-4 text-xs text-[#687267]">
                  {loadingChars
                    ? "Loading Voqalize avatar…"
                    : charError || "Character unavailable"}
                </div>
              )}
            </div>

            <p className="mt-2.5 text-[11px] font-semibold text-[#19231B]">
              {currentChar ? capitalize(currentChar.name) : "—"} ·{" "}
              {formatLanguageLabel(lastSessionLanguage)}
            </p>
            <p className="mt-0.5 text-[10px] leading-snug text-[#687267]">
              {isLive
                ? `Connected to ${motherName || "Maa"}'s active voice call.`
                : "Offline preview — real Voqalize character roster."}
            </p>
          </div>
        </div>

        {/* Right: Switchable real Voqalize characters & honest status */}
        <div className="space-y-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
              Voqalize Avatar · @voqalize/avatar
            </p>
            <h2 className="mt-1 font-display text-2xl font-medium text-[#19231B] md:text-3xl">
              Live Companion Preview
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[#687267]">
              Choose any real character from the live Voqalize catalog. On{" "}
              {motherName || "Maa"}&apos;s Android phone,{" "}
              <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-xs text-[#19231B]">
                com.voqalize:voqalize-avatar
              </code>{" "}
              animates the selected face in real time using viseme lip-sync over WebRTC.
            </p>
          </div>

          {/* Live character selector with thumbnails */}
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#687267]">
              Switch Voqalize character
            </p>
            {loadingChars ? (
              <p className="text-xs text-[#687267]">Loading live Voqalize character catalog…</p>
            ) : charError ? (
              <p className="text-xs text-[#9c2f24]">{charError}</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {characters.map((ch) => {
                  const selected = ch.name === selectedCharName;
                  return (
                    <button
                      key={ch.name}
                      type="button"
                      onClick={() => setSelectedCharName(ch.name)}
                      className={`inline-flex items-center gap-2 rounded-full border py-1 pl-1 pr-3 text-xs font-semibold transition ${
                        selected
                          ? "border-[#2F6B22] bg-[#2F6B22] text-white"
                          : "border-[#E5E6DC] bg-[#F7F6F0] text-[#19231B] hover:border-[#7AC142]"
                      }`}
                    >
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={ch.still}
                        alt={capitalize(ch.name)}
                        className="size-6 rounded-full object-cover object-top"
                      />
                      <span>{capitalize(ch.name)}</span>
                    </button>
                  );
                })}
              </div>
            )}
            {currentChar && (
              <p className="mt-2 text-xs text-[#687267]">
                Suggested voice:{" "}
                <code className="rounded bg-[#F0EFE6] px-1.5 py-0.5 text-[11px] text-[#19231B]">
                  {currentChar.suggestedVoices[0] || "—"}
                </code>{" "}
                · Age {currentChar.age.min}–{currentChar.age.max} ·{" "}
                {currentChar.tags.join(", ")}
              </p>
            )}
          </div>

          {/* Interactive ring state preview */}
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#687267]">
              Session state border preview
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
