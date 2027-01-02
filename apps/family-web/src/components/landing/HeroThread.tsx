"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { ArrowRight } from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

export function HeroThread() {
  return (
    <section className="relative mx-auto max-w-[1200px] px-5 pb-24 pt-14 md:pb-32 md:pt-20">
      <div className="grid grid-cols-1 items-center gap-12 md:grid-cols-12 md:gap-8">
        {/* Left: Editorial Headline (7 columns) */}
        <div className="md:col-span-7">
          <motion.p
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, ease: EASE }}
            className="mb-5 text-sm font-medium tracking-wide text-[#2F6B22]"
          >
            Voice-first companion · backed by Voqalize
          </motion.p>

          <h1 className="font-display text-[44px] font-medium leading-[1.03] tracking-[-0.025em] text-[#19231B] md:text-[88px]">
            <span className="block overflow-hidden">
              <motion.span
                className="block"
                initial={{ opacity: 0, y: 36 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, delay: 0.05, ease: EASE }}
              >
                So they call
              </motion.span>
            </span>
            <span className="block overflow-hidden">
              <motion.span
                className="block"
                initial={{ opacity: 0, y: 36 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, delay: 0.16, ease: EASE }}
              >
                each other.
              </motion.span>
            </span>
          </h1>

          <motion.p
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.28, ease: EASE }}
            className="mt-7 max-w-lg text-[18px] leading-relaxed text-[#687267]"
          >
            Sakhie is for the hours between two-minute phone calls — a calm voice in{" "}
            <span className="font-devanagari text-[#19231B]">अपनी भाषा</span> so Maa is never
            left navigating a screen in silence.
          </motion.p>

          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45, delay: 0.38, ease: EASE }}
            className="mt-9 flex flex-wrap items-center gap-4"
          >
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-7 py-3.5 text-base font-semibold text-white transition hover:bg-[#25551B]"
            >
              Try it now
              <ArrowRight size={17} />
            </Link>
            <a
              href="#engine"
              className="text-sm font-medium text-[#687267] underline underline-offset-4 transition hover:text-[#2F6B22]"
            >
              See how the voice engine works
            </a>
          </motion.div>
        </div>

        {/* Right: Pixel Maa at a warm window, phone glowing (5 columns) */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2, ease: EASE }}
          className="relative md:col-span-5"
        >
          <div className="relative overflow-hidden rounded-[20px] border border-[#E5E6DC] bg-[#FFFFFF] p-6">
            {/* Warm window glow behind pixel art */}
            <motion.div
              aria-hidden="true"
              animate={{ opacity: [0.55, 0.85, 0.55] }}
              transition={{ duration: 4.2, repeat: Infinity, ease: "easeInOut" }}
              className="pointer-events-none mx-auto mb-4 flex h-[280px] w-full max-w-[360px] items-center justify-center rounded-2xl border border-[#E5E6DC]"
              style={{
                background:
                  "radial-gradient(circle at 65% 35%, rgba(217,164,65,0.34), rgba(247,246,240,0.95) 68%)",
              }}
            >
              {/* Crisp Pixel-Art SVG: Maa sitting by window, tulsi plant, glowing phone */}
              <svg
                viewBox="0 0 32 24"
                className="h-[224px] w-[298px]"
                style={{ imageRendering: "pixelated" }}
                role="img"
                aria-label="Pixel illustration of Maa sitting by a warm window with a glowing phone"
              >
                {/* Window frame */}
                <rect x="4" y="2" width="16" height="14" fill="#F7F6F0" stroke="#19231B" strokeWidth="0.6" />
                <rect x="11.7" y="2" width="0.6" height="14" fill="#E5E6DC" />
                <rect x="4" y="8.7" width="16" height="0.6" fill="#E5E6DC" />
                {/* Evening sun / warm sky */}
                <rect x="6" y="4" width="4" height="4" fill="#D9A441" opacity="0.85" />
                <rect x="5" y="10" width="6" height="5" fill="#EAF2E4" />

                {/* Tulsi pot on sill */}
                <rect x="6" y="13" width="3" height="3" fill="#B88324" />
                <rect x="7" y="11" width="1" height="2" fill="#2F6B22" />
                <rect x="6" y="10" width="1" height="1" fill="#7AC142" />
                <rect x="8" y="10" width="1" height="1" fill="#7AC142" />

                {/* Floor / sill */}
                <rect x="2" y="16" width="28" height="1" fill="#E5E6DC" />

                {/* Maa silhouette (pixel figure in warm green saree) */}
                {/* Head + hair bun */}
                <rect x="21" y="7" width="3" height="3" fill="#19231B" />
                <rect x="24" y="8" width="1" height="2" fill="#19231B" />
                <rect x="21" y="8" width="2" height="2" fill="#E8C29E" />
                {/* Saree / shoulders */}
                <rect x="19" y="10" width="6" height="6" fill="#2F6B22" />
                <rect x="19" y="10" width="2" height="4" fill="#7AC142" />
                <rect x="18" y="16" width="8" height="4" fill="#2F6B22" />

                {/* Glowing phone in hand */}
                <rect x="16" y="12" width="2" height="3" fill="#19231B" />
                <rect x="16.3" y="12.4" width="1.4" height="2.2" fill="#7AC142" />
                {/* Soft pixel light dots from phone */}
                <rect x="14.5" y="12" width="0.7" height="0.7" fill="#D9A441" opacity="0.9" />
                <rect x="14.2" y="13.5" width="0.7" height="0.7" fill="#7AC142" opacity="0.8" />
                <rect x="15" y="10.8" width="0.7" height="0.7" fill="#D9A441" opacity="0.7" />
              </svg>
            </motion.div>

            {/* Subtle breathing waveform under pixel scene */}
            <div className="flex items-center justify-between gap-4 border-t border-[#E5E6DC] pt-4">
              <div>
                <p className="font-pixel text-xs text-[#2F6B22]">LISTENING · READY</p>
                <p className="mt-0.5 text-xs text-[#687267]">Tap once to speak in EN · KN · HI</p>
              </div>
              <div className="flex h-7 items-center gap-1" aria-hidden="true">
                {[0.35, 0.7, 1, 0.6, 0.85, 0.45].map((h, i) => (
                  <motion.span
                    key={i}
                    animate={{ scaleY: [0.35, h, 0.4] }}
                    transition={{
                      duration: 1.6 + i * 0.14,
                      repeat: Infinity,
                      ease: "easeInOut",
                      delay: i * 0.12,
                    }}
                    className="h-6 w-1 origin-center rounded-full bg-[#2F6B22]"
                  />
                ))}
              </div>
            </div>
          </div>

          {/* Where the thread begins */}
          <div className="pointer-events-none flex justify-center" aria-hidden="true">
            <svg width="2" height="56" viewBox="0 0 2 56" className="overflow-visible">
              <motion.line
                x1="1"
                y1="0"
                x2="1"
                y2="56"
                stroke="#2F6B22"
                strokeWidth="2"
                strokeDasharray="4 4"
                initial={{ pathLength: 0, opacity: 0 }}
                animate={{ pathLength: 1, opacity: 0.7 }}
                transition={{ duration: 0.6, delay: 0.45, ease: EASE }}
              />
              <circle cx="1" cy="2" r="3.5" fill="#D9A441" />
            </svg>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
