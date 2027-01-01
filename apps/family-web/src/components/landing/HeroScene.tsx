"use client";

import { motion } from "motion/react";
import { Leaf, Mic } from "lucide-react";

/**
 * Original pixel-inspired warm illustration:
 * Maa by the evening window, a tulsi plant swaying gently, soft honey light,
 * a smartphone emitting a gentle voice waveform, and a subtle arc reaching family.
 */
export function HeroScene() {
  const bars = [14, 24, 34, 22, 30, 18, 26, 14];

  return (
    <div className="relative mx-auto w-full max-w-[540px] overflow-hidden rounded-[24px] border border-[#E5E6DC] bg-[#F0EFE6] p-6 shadow-[0_18px_50px_rgba(25,35,27,0.06)]">
      {/* Subtle grid texture */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.22]"
        style={{
          backgroundImage:
            "linear-gradient(to right, #D8DACD 1px, transparent 1px), linear-gradient(to bottom, #D8DACD 1px, transparent 1px)",
          backgroundSize: "24px 24px",
        }}
      />

      {/* Warm evening window */}
      <div className="relative grid gap-5">
        <div className="relative flex h-[250px] items-end justify-between overflow-hidden rounded-2xl border border-[#E5E6DC] bg-gradient-to-b from-[#FDF6E3] via-[#F7EAD0] to-[#EAF2E4] px-6 pt-6">
          {/* Glowing sun / evening light */}
          <motion.div
            animate={{ scale: [1, 1.05, 1], opacity: [0.85, 1, 0.85] }}
            transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
            className="absolute right-10 top-6 size-20 rounded-full bg-[#D9A441]/30 blur-[2px]"
          />
          <div className="absolute right-[52px] top-[36px] size-14 rounded-full bg-[#D9A441]/55" />

          {/* Window frame bars */}
          <div className="pointer-events-none absolute inset-0 grid grid-cols-2">
            <div className="border-r border-[#FFFFFF]/70" />
            <div />
          </div>
          <div className="pointer-events-none absolute inset-x-0 top-1/2 border-t border-[#FFFFFF]/70" />

          {/* Tulsi plant swaying gently */}
          <motion.div
            animate={{ rotate: [-1.5, 1.5, -1.5] }}
            transition={{ duration: 5.5, repeat: Infinity, ease: "easeInOut" }}
            style={{ transformOrigin: "bottom center" }}
            className="relative z-10 flex flex-col items-center"
          >
            <div className="flex items-end gap-0.5 text-[#2F6B22]">
              <Leaf size={22} className="-rotate-45 fill-[#7AC142]" />
              <Leaf size={28} className="fill-[#2F6B22]" />
              <Leaf size={20} className="rotate-45 fill-[#7AC142]" />
            </div>
            <div className="h-9 w-12 rounded-b-xl rounded-t-sm border border-[#B37E32]/40 bg-[#D9A441]/75" />
          </motion.div>

          {/* Stylized silhouette / warm chair card representing Maa */}
          <div className="relative z-10 flex flex-col items-center">
            <div className="mb-2 rounded-full border border-[#E5E6DC] bg-white/90 px-3 py-1 text-[11px] font-medium text-[#2F6B22] shadow-sm">
              <span className="font-devanagari">नमस्ते, माँ</span>
            </div>
            <div className="flex h-[132px] w-[140px] flex-col items-center justify-end rounded-t-[60px] border border-[#E5E6DC] bg-white/90 px-4 pb-3 shadow-sm">
              {/* Gentle voice ring */}
              <div className="relative grid size-14 place-items-center rounded-full bg-[#EAF2E4]">
                <motion.div
                  animate={{ scale: [1, 1.28, 1], opacity: [0.6, 0.15, 0.6] }}
                  transition={{ duration: 2.6, repeat: Infinity, ease: "easeInOut" }}
                  className="absolute inset-0 rounded-full bg-[#7AC142]/40"
                />
                <div className="relative grid size-10 place-items-center rounded-full bg-[#2F6B22] text-white">
                  <Mic size={18} />
                </div>
              </div>
              <p className="mt-2 font-pixel text-[11px] tracking-wide text-[#2F6B22]">
                LISTENING
              </p>
              <div className="mt-1.5 flex h-6 items-center gap-1">
                {bars.map((h, i) => (
                  <motion.span
                    key={i}
                    animate={{ height: [Math.max(4, h * 0.3), h * 0.65, Math.max(4, h * 0.3)] }}
                    transition={{
                      duration: 1.1,
                      repeat: Infinity,
                      delay: i * 0.08,
                      ease: "easeInOut",
                    }}
                    className="w-1 rounded-full bg-[#2F6B22]"
                  />
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Bottom floating connection card */}
        <div className="relative z-10 flex items-center justify-between gap-4 rounded-2xl border border-[#E5E6DC] bg-white px-4 py-3 shadow-sm">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#687267]">
              Illustrative preview
            </p>
            <p className="mt-0.5 text-sm font-medium text-[#19231B]">
              &ldquo;Maa, the tulsi has new leaves.&rdquo;
            </p>
          </div>
          <div className="flex items-center gap-2 rounded-full bg-[#EAF2E4] px-3 py-1.5 text-xs font-semibold text-[#2F6B22]">
            <span className="size-2 rounded-full bg-[#7AC142]" />
            Ready to share
          </div>
        </div>
      </div>
    </div>
  );
}
