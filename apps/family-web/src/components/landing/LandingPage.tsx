"use client";

import Link from "next/link";
import { motion, MotionConfig } from "motion/react";
import { ArrowRight, ExternalLink, Lock, ShieldCheck } from "lucide-react";
import { CountUp } from "./CountUp";
import { HeroThread } from "./HeroThread";
import { PinnedConversation } from "./PinnedConversation";
import { ThreadEngine } from "./ThreadEngine";
import { TwoScreensLinked } from "./TwoScreensLinked";

const EASE = [0.22, 1, 0.36, 1] as const;

const PROBLEM_FIGURES = [
  {
    target: 149,
    decimals: 0,
    suffix: "M",
    align: "left" as const,
    color: "#2F6B22",
    label: "Indians aged 60 and older in 2022.",
    source: "UNFPA India Ageing Report 2023",
    href: "https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf",
  },
  {
    target: 347,
    decimals: 0,
    suffix: "M",
    align: "right" as const,
    color: "#2F6B22",
    label: "Projected Indians aged 60+ by 2050.",
    source: "UNFPA India Ageing Report 2023",
    href: "https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf",
  },
  {
    target: 20.5,
    decimals: 1,
    suffix: "%",
    align: "left" as const,
    color: "#D9A441",
    label: "Adults aged 45+ experiencing moderate loneliness.",
    source: "LASI published analysis (PMC8511338)",
    href: "https://pmc.ncbi.nlm.nih.gov/articles/PMC8511338/",
  },
  {
    target: 13.3,
    decimals: 1,
    suffix: "%",
    align: "right" as const,
    color: "#D9A441",
    label: "Adults aged 45+ experiencing severe loneliness.",
    source: "LASI published analysis (PMC8511338)",
    href: "https://pmc.ncbi.nlm.nih.gov/articles/PMC8511338/",
  },
];

const SAFETY_CARDS = [
  {
    title: "Says it is AI",
    body: "Sakhie introduces itself honestly and never pretends to be her son or daughter.",
  },
  {
    title: "Mother owns consent",
    body: "Every sharing preference is enforced on the backend before family views data.",
  },
  {
    title: "OTP redaction on device",
    body: "Opt-in NotificationListenerService strips numeric codes before leaving the phone.",
  },
  {
    title: "Zero SMS permissions",
    body: "No READ_SMS or RECEIVE_SMS shortcuts. No silent background microphone.",
  },
  {
    title: "Explicit “yes” first",
    body: "Saving memories, opening Uber, or consequential actions wait for confirmation.",
  },
  {
    title: "No medical advice",
    body: "Repeats only prescription-confirmed instructions. Never guesses tablet counts.",
  },
] as const;

export function LandingPage() {
  return (
    <MotionConfig reducedMotion="user">
      <div className="relative min-h-screen overflow-x-clip bg-[#F7F6F0] text-[#19231B]">
        {/* 1. Minimal Sticky Nav */}
        <header className="sticky top-0 z-40 border-b border-[#E5E6DC] bg-[#F7F6F0]/95 backdrop-blur-sm">
          <div className="mx-auto flex max-w-[1200px] items-center justify-between px-5 py-4">
            <Link href="/" className="font-pixel text-2xl font-medium tracking-tight text-[#2F6B22]">
              Sakhie
            </Link>

            <nav className="hidden items-center gap-8 text-sm font-medium text-[#687267] md:flex">
              <a href="#how-it-works" className="transition hover:text-[#2F6B22]">
                How it works
              </a>
              <a href="#engine" className="transition hover:text-[#2F6B22]">
                Engine
              </a>
              <a href="#safety" className="transition hover:text-[#2F6B22]">
                Safety
              </a>
            </nav>

            <Link
              href="/dashboard"
              className="inline-flex items-center rounded-full bg-[#2F6B22] px-5 py-2 text-sm font-semibold text-white transition hover:bg-[#25551B]"
            >
              Try
            </Link>
          </div>
        </header>

        <main>
          {/* 1. HERO */}
          <HeroThread />

          {/* 2. THE PROBLEM — One huge figure per row, alternating left and right, thread between them */}
          <section className="relative mx-auto max-w-[1200px] px-5 py-20 md:py-40">
            <div className="mb-16 max-w-xl">
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#D9A441]">
                The problem
              </p>
              <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                They have stories. Who is listening?
              </h2>
              <p className="mt-4 text-[18px] leading-relaxed text-[#687267]">
                Published research documents how large — and how quiet — this gap is becoming.
              </p>
            </div>

            <div className="relative space-y-16 md:space-y-24">
              {/* Center vertical thread on desktop */}
              <div
                aria-hidden="true"
                className="pointer-events-none absolute bottom-0 left-1/2 top-0 hidden w-[1px] -translate-x-1/2 bg-[#E5E6DC] md:block"
              />

              {PROBLEM_FIGURES.map((item) => {
                const isRight = item.align === "right";
                return (
                  <motion.div
                    key={item.target}
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.4 }}
                    transition={{ duration: 0.5, ease: EASE }}
                    className="relative grid grid-cols-1 items-center gap-6 md:grid-cols-12"
                  >
                    {/* Thread node dot */}
                    <span
                      aria-hidden="true"
                      className="hidden size-3 rounded-full border-2 border-[#F7F6F0] md:absolute md:left-1/2 md:top-1/2 md:block md:-translate-x-1/2 md:-translate-y-1/2"
                      style={{ backgroundColor: item.color }}
                    />

                    <div
                      className={
                        isRight
                          ? "md:col-span-5 md:col-start-8 md:text-left"
                          : "md:col-span-5 md:col-start-1 md:text-right"
                      }
                    >
                      <p
                        className="font-display text-7xl font-medium leading-none tracking-tight md:text-[104px]"
                        style={{ color: item.color }}
                      >
                        <CountUp target={item.target} decimals={item.decimals} suffix={item.suffix} />
                      </p>
                      <p className="mt-4 text-[18px] text-[#19231B]">{item.label}</p>
                      <a
                        href={item.href}
                        target="_blank"
                        rel="noreferrer"
                        className={`mt-2 inline-flex items-center gap-1 text-xs text-[#687267] underline underline-offset-4 transition hover:text-[#2F6B22] ${
                          isRight ? "" : "md:justify-end"
                        }`}
                      >
                        {item.source}
                        <ExternalLink size={11} />
                      </a>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </section>

          {/* 3. ONE CONVERSATION (pinned, 4 scroll steps) */}
          <PinnedConversation />

          {/* 4. THE VOICE ENGINE, backed by Voqalize */}
          <ThreadEngine />

          {/* 5. TWO SCREENS (phone 5 cols, dashboard 7 cols, cross-highlight) */}
          <TwoScreensLinked />

          {/* 6. SAFETY — Six quiet cards + "Send money?" with calm stop stamp */}
          <section id="safety" className="border-y border-[#E5E6DC] bg-[#F0EFE6]/55 py-20 md:py-40">
            <div className="mx-auto max-w-[1200px] px-5">
              <div className="mb-12 max-w-2xl">
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
                  Safety
                </p>
                <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                  Built to say no when it matters.
                </h2>
              </div>

              <div className="grid grid-cols-1 gap-6 md:grid-cols-12">
                {/* Six quiet cards (8 cols) */}
                <div className="grid gap-4 sm:grid-cols-2 md:col-span-8">
                  {SAFETY_CARDS.map((card) => (
                    <article
                      key={card.title}
                      className="rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-5"
                    >
                      <ShieldCheck size={18} className="text-[#2F6B22]" />
                      <h3 className="mt-3 text-base font-semibold text-[#19231B]">{card.title}</h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-[#687267]">{card.body}</p>
                    </article>
                  ))}
                </div>

                {/* "Send money?" request with calm stop stamp (4 cols) */}
                <div className="flex flex-col justify-between rounded-2xl border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:col-span-4">
                  <div>
                    <div className="flex items-center gap-2 text-xs font-semibold text-[#687267]">
                      <Lock size={14} className="text-[#2F6B22]" />
                      Hard architectural boundary
                    </div>
                    <p className="mt-4 font-display text-2xl font-medium text-[#19231B]">
                      “Send money?”
                    </p>
                    <p className="mt-2 text-sm leading-relaxed text-[#687267]">
                      Sakhie can safely open PhonePe or Google Pay — and stops right there.
                    </p>
                  </div>

                  <div className="mt-8 flex items-center justify-center rounded-xl border border-dashed border-[#E5E6DC] bg-[#F7F6F0] py-7">
                    <motion.span
                      initial={{ opacity: 0, scale: 1.08, rotate: -6 }}
                      whileInView={{ opacity: 1, scale: 1, rotate: -4 }}
                      viewport={{ once: true, amount: 0.6 }}
                      transition={{ duration: 0.4, ease: EASE }}
                      className="inline-block rounded-lg border-2 border-[#2F6B22] px-5 py-2 font-pixel text-lg tracking-[0.14em] text-[#2F6B22]"
                    >
                      STOPPED
                    </motion.span>
                  </div>

                  <p className="mt-4 text-xs leading-relaxed text-[#687267]">
                    No automated UPI payments, transfers, PIN entry, OTP entry, or confirmation taps.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* 7. FINALE — Thread draws into two dots that meet */}
          <section className="mx-auto max-w-[1200px] px-5 py-24 text-center md:py-40">
            <div className="mx-auto mb-10 flex max-w-sm items-center justify-center" aria-hidden="true">
              <svg viewBox="0 0 240 24" className="h-6 w-60 overflow-visible">
                <motion.line
                  x1="0"
                  y1="12"
                  x2="112"
                  y2="12"
                  stroke="#2F6B22"
                  strokeWidth="2"
                  initial={{ pathLength: 0 }}
                  whileInView={{ pathLength: 1 }}
                  viewport={{ once: true, amount: 0.6 }}
                  transition={{ duration: 0.55, ease: EASE }}
                />
                <motion.line
                  x1="240"
                  y1="12"
                  x2="128"
                  y2="12"
                  stroke="#D9A441"
                  strokeWidth="2"
                  initial={{ pathLength: 0 }}
                  whileInView={{ pathLength: 1 }}
                  viewport={{ once: true, amount: 0.6 }}
                  transition={{ duration: 0.55, ease: EASE }}
                />
                <motion.circle
                  cx="114"
                  cy="12"
                  r="5"
                  fill="#2F6B22"
                  initial={{ opacity: 0, scale: 0.5 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true, amount: 0.6 }}
                  transition={{ duration: 0.35, delay: 0.45, ease: EASE }}
                />
                <motion.circle
                  cx="126"
                  cy="12"
                  r="5"
                  fill="#D9A441"
                  initial={{ opacity: 0, scale: 0.5 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true, amount: 0.6 }}
                  transition={{ duration: 0.35, delay: 0.45, ease: EASE }}
                />
              </svg>
            </div>

            <motion.h2
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.4 }}
              transition={{ duration: 0.5, ease: EASE }}
              className="mx-auto max-w-3xl font-display text-4xl font-medium leading-[1.08] tracking-tight text-[#19231B] md:text-6xl"
            >
              Make the next call a little more meaningful.
            </motion.h2>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.4 }}
              transition={{ duration: 0.45, delay: 0.12, ease: EASE }}
              className="mt-10"
            >
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-8 py-4 text-base font-semibold text-white transition hover:bg-[#25551B]"
              >
                Set up your family
                <ArrowRight size={17} />
              </Link>
            </motion.div>
          </section>
        </main>

        {/* Quiet Footer */}
        <footer className="border-t border-[#E5E6DC] py-10">
          <div className="mx-auto flex max-w-[1200px] flex-col items-center justify-between gap-4 px-5 text-xs text-[#687267] sm:flex-row">
            <span className="font-pixel text-base text-[#2F6B22]">Sakhie</span>
            <div className="flex flex-wrap items-center gap-6">
              <a
                href="https://github.com/harshithGowda735/CommunityX"
                target="_blank"
                rel="noreferrer"
                className="hover:text-[#2F6B22]"
              >
                GitHub
              </a>
              <a href="#engine" className="hover:text-[#2F6B22]">
                Engine
              </a>
              <a href="#safety" className="hover:text-[#2F6B22]">
                Safety
              </a>
              <span>Not a medical or emergency service.</span>
            </div>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}
