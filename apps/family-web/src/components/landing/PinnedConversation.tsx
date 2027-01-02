"use client";

import { useRef, useState } from "react";
import { motion, useMotionValueEvent, useScroll, useTransform } from "motion/react";
import { Mic, Volume2 } from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

const STEPS = [
  {
    index: "01",
    label: "Maa asks",
    title: "“How is my morning reminder?”",
    body: "She speaks naturally in Kannada, Hindi, or English after a single tap. No menus, no typing.",
    phoneLine: "Listening…",
    phoneSub: "“ಮಗಾ, ಇವತ್ತಿನ ಮಾತ್ರೆ ಯಾವುದು?”",
  },
  {
    index: "02",
    label: "Sakhie listens",
    title: "Voqalize hears every word calmly.",
    body: "Speech streams over WebRTC using audira-multi. If Maa pauses or interrupts, the conversation adapts naturally.",
    phoneLine: "Thinking safely…",
    phoneSub: "Checking confirmed reminder records",
  },
  {
    index: "03",
    label: "Sakhie replies",
    title: "Only confirmed facts. Never guesses.",
    body: "It repeats the caregiver-entered instruction or asks her to check her prescription — in her preferred language.",
    phoneLine: "Speaking · aurivox-1/rohan",
    phoneSub: "“Your reminder says to take it before food.”",
  },
  {
    index: "04",
    label: "Son sees it",
    title: "A quiet card travels to the dashboard.",
    body: "With Maa’s consent enabled, delivery and acknowledgement appear live on the family dashboard.",
    phoneLine: "Shared with consent",
    phoneSub: "Reminder acknowledged · Ready for his call",
  },
] as const;

export function PinnedConversation() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState(0);

  const { scrollYProgress } = useScroll({
    target: containerRef,
    offset: ["start start", "end end"],
  });

  useMotionValueEvent(scrollYProgress, "change", (latest) => {
    const next = Math.min(3, Math.max(0, Math.floor(latest * 4)));
    setStep((prev) => (prev === next ? prev : next));
  });

  // Subtle GPU-only transforms for the story card & laptop on desktop scroll
  const cardOpacity = useTransform(scrollYProgress, [0.62, 0.72, 0.96], [0, 1, 1]);
  const cardX = useTransform(scrollYProgress, [0.62, 0.9], [0, 150]);
  const laptopOpacity = useTransform(scrollYProgress, [0.65, 0.85], [0, 1]);
  const laptopX = useTransform(scrollYProgress, [0.65, 0.88], [48, 0]);

  const current = STEPS[step];

  return (
    <section id="how-it-works" className="border-y border-[#E5E6DC] bg-[#F0EFE6]/55">
      {/* Desktop pinned 4-step scroll sequence */}
      <div ref={containerRef} className="relative hidden md:block md:h-[260vh]">
        <div className="sticky top-20 mx-auto flex min-h-[calc(100vh-5rem)] max-w-[1200px] flex-col justify-center px-5 py-12">
          <div className="mb-8 flex items-end justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
                One conversation
              </p>
              <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B]">
                From her voice to his screen.
              </h2>
            </div>
            <div className="flex items-center gap-2">
              {STEPS.map((s, idx) => (
                <span
                  key={s.index}
                  className={`h-1.5 rounded-full transition-all duration-300 ${
                    idx === step ? "w-8 bg-[#2F6B22]" : "w-2 bg-[#E5E6DC]"
                  }`}
                />
              ))}
            </div>
          </div>

          <div className="grid grid-cols-12 items-center gap-6">
            {/* Left caption (4 cols) */}
            <div className="col-span-4">
              <motion.div
                key={step}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, ease: EASE }}
                className="rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-6"
              >
                <span className="font-pixel text-xs text-[#D9A441]">
                  STEP {current.index} / 04 · {current.label.toUpperCase()}
                </span>
                <h3 className="mt-3 font-display text-2xl font-medium leading-snug text-[#19231B]">
                  {current.title}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-[#687267]">{current.body}</p>
              </motion.div>
            </div>

            {/* Center: Phone stays still (4 cols) */}
            <div className="relative col-span-4 flex justify-center">
              <div className="relative z-10 w-[252px] rounded-[34px] border-[4px] border-[#19231B] bg-[#F7F6F0] p-3.5">
                <div className="mx-auto mb-3 h-1 w-14 rounded-full bg-[#19231B]/20" />
                <div className="flex h-[320px] flex-col justify-between rounded-[22px] border border-[#E5E6DC] bg-[#FFFFFF] p-4">
                  <div className="flex items-center justify-between text-[10px] font-semibold text-[#687267]">
                    <span className="font-pixel text-[#2F6B22]">Sakhie</span>
                    <span>EN · KN · HI</span>
                  </div>

                  <div className="flex flex-col items-center text-center">
                    <div
                      className={`grid size-16 place-items-center rounded-full transition-colors duration-300 ${
                        step === 1
                          ? "bg-[#EAF2E4] text-[#2F6B22]"
                          : step === 2
                          ? "bg-[#FDF8EC] text-[#8C6115]"
                          : "bg-[#2F6B22] text-white"
                      }`}
                    >
                      {step === 2 ? <Volume2 size={24} /> : <Mic size={24} />}
                    </div>
                    <p className="mt-3 text-xs font-semibold text-[#19231B]">{current.phoneLine}</p>
                    <p className="mt-1.5 text-[11px] leading-relaxed text-[#687267]">
                      {current.phoneSub}
                    </p>
                  </div>

                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#F0EFE6]">
                    <motion.div
                      animate={{ scaleX: (step + 1) / 4 }}
                      transition={{ duration: 0.4, ease: EASE }}
                      className="h-full origin-left rounded-full bg-[#2F6B22]"
                    />
                  </div>
                </div>
              </div>

              {/* Story card flying along the thread toward the laptop */}
              <motion.div
                aria-hidden="true"
                style={{ opacity: cardOpacity, x: cardX }}
                className="pointer-events-none absolute right-2 top-1/2 z-20 -translate-y-1/2 rounded-xl border border-[#7AC142] bg-[#FFFFFF] px-3 py-2 text-[11px] font-medium text-[#2F6B22] shadow-sm"
              >
                Reminder acknowledged
              </motion.div>
            </div>

            {/* Right: Laptop sliding in on step 4 (4 cols) */}
            <div className="col-span-4">
              <motion.div
                style={{ opacity: laptopOpacity, x: laptopX }}
                className="rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-4"
              >
                <div className="flex items-center justify-between border-b border-[#E5E6DC] pb-2.5">
                  <span className="text-xs font-semibold text-[#19231B]">Family Dashboard</span>
                  <span className="rounded-full bg-[#EAF2E4] px-2 py-0.5 text-[10px] font-semibold text-[#2F6B22]">
                    Live SSE
                  </span>
                </div>
                <div className="mt-3 space-y-2.5">
                  <div className="rounded-xl border border-[#7AC142]/60 bg-[#EAF2E4]/50 p-3">
                    <p className="text-xs font-semibold text-[#2F6B22]">Morning medicine</p>
                    <p className="mt-0.5 text-[11px] text-[#687267]">
                      Delivered · Acknowledged with consent
                    </p>
                  </div>
                  <div className="rounded-xl border border-[#E5E6DC] bg-[#F7F6F0] p-3">
                    <p className="text-[11px] font-medium text-[#19231B]">Next call prompt</p>
                    <p className="mt-0.5 text-[11px] text-[#687267]">
                      Ask how her morning went.
                    </p>
                  </div>
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </div>

      {/* Mobile: Simple stacked fade-in steps */}
      <div className="mx-auto max-w-[1200px] px-5 py-20 md:hidden">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
          One conversation
        </p>
        <h2 className="mt-2 font-display text-3xl font-medium tracking-tight text-[#19231B]">
          From her voice to his screen.
        </h2>
        <div className="mt-8 space-y-4">
          {STEPS.map((s) => (
            <motion.article
              key={s.index}
              initial={{ opacity: 0, y: 14 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.4, ease: EASE }}
              className="rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-5"
            >
              <span className="font-pixel text-xs text-[#D9A441]">
                {s.index} · {s.label.toUpperCase()}
              </span>
              <h3 className="mt-2 font-display text-xl font-medium text-[#19231B]">{s.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[#687267]">{s.body}</p>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  );
}
