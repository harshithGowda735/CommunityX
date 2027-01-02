"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion, MotionConfig, useScroll, useSpring } from "motion/react";
import {
  ArrowRight,
  Bell,
  Check,
  ExternalLink,
  HeartHandshake,
  Laptop,
  Leaf,
  Lock,
  Mic,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Volume2,
} from "lucide-react";
import { CountUp } from "./CountUp";
import { HeroScene } from "./HeroScene";
import { HowItWorksSequence } from "./HowItWorksSequence";
import { VoqalizeSection } from "./VoqalizeSection";

const safetyPrinciples = [
  "Sakhie identifies itself as AI and never impersonates family members.",
  "Mother owns consent preferences — enforced on every backend API.",
  "Sensitive numeric codes (OTPs, PINs, accounts) are redacted before persistence.",
  "Opt-in NotificationListenerService only — zero READ_SMS or RECEIVE_SMS.",
  "Never deletes messages, opens suspicious links, or installs APKs.",
  "Explicit confirmation required for consequential actions and memory saves.",
  "Hard block on automated UPI payments, transfers, PIN entry, and banking screens.",
  "No medical diagnosis, prescriptions, or dosage changes.",
] as const;

const everywhereLevels = [
  ["01", "Open an app", "PhonePe, Google Pay, WhatsApp, YouTube, Camera, Settings, Clock"],
  ["02", "Navigate safely", "Direct YouTube playback & official Uber prefilled deep links"],
  ["03", "User-confirmed action", "Manual Uber fare report, cancel, reopen, or save a memory"],
  ["04", "Financial automation", "Deliberately prohibited — never enters PINs, OTPs, or sends money"],
] as const;

const HERO_HEADLINES = [
  {
    whisper: "“Beta, yeh phone mujhse nahi chalta.”",
    title: "So they call each other.",
    sub: "Company for your elder, in a familiar voice, with consent.",
  },
  {
    whisper: "“Every evening she sits by the window.”",
    title: "She has stories. We help you listen.",
    sub: "Sakhie is for the hours between those two-minute phone calls.",
  },
  {
    whisper: "“She once taught me every word I know.”",
    title: "The least I can do is help her be heard.",
    sub: "A warm voice in her own language — so she is never left in silence.",
  },
  {
    whisper: "“Khana khaya?” — two minutes, and it is over.",
    title: "Give the next call a real story.",
    sub: "So your next call starts with “Maa, tell me about the tulsi.”",
  },
] as const;

export function LandingPage() {
  const [heroIdx, setHeroIdx] = useState(0);
  const { scrollYProgress } = useScroll();
  const smoothProgress = useSpring(scrollYProgress, {
    stiffness: 180,
    damping: 28,
    restDelta: 0.001,
  });

  useEffect(() => {
    const id = setInterval(() => {
      setHeroIdx((i) => (i + 1) % HERO_HEADLINES.length);
    }, 5000);
    return () => clearInterval(id);
  }, []);

  const hero = HERO_HEADLINES[heroIdx];

  return (
    <MotionConfig reducedMotion="user">
      <div className="relative min-h-screen overflow-x-clip bg-[#F7F6F0] text-[#19231B]">
        {/* Sticky Light Navigation + Scroll Progress */}
        <header className="sticky top-0 z-40 border-b border-[#E5E6DC]/80 bg-[#F7F6F0]/90 backdrop-blur-md">
          <motion.div
            style={{ scaleX: smoothProgress, transformOrigin: "0% 50%" }}
            className="absolute inset-x-0 bottom-0 h-[2px] bg-gradient-to-r from-[#2F6B22] via-[#7AC142] to-[#D9A441]"
          />
          <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5">
            <Link href="/" className="flex items-center gap-2">
              <span className="grid size-8 place-items-center rounded-full bg-[#2F6B22] text-white">
                <Leaf size={16} />
              </span>
              <span className="font-display text-xl font-semibold tracking-tight text-[#19231B]">
                Sakhie
              </span>
            </Link>

            <nav className="hidden items-center gap-7 text-sm font-medium text-[#687267] md:flex">
              <a href="#how-it-works" className="transition hover:text-[#2F6B22]">
                How it works
              </a>
              <a href="#voqalize" className="transition hover:text-[#2F6B22]">
                Engineering
              </a>
              <a href="#safety" className="transition hover:text-[#2F6B22]">
                Safety
              </a>
            </nav>

            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#25551B] sm:text-sm"
            >
              Try dashboard
              <ArrowRight size={14} />
            </Link>
          </div>
        </header>

        <main>
          {/* HERO */}
          <section className="mx-auto grid max-w-7xl items-center gap-10 px-5 pb-20 pt-14 lg:grid-cols-[0.85fr_1.15fr] lg:gap-12 md:pb-24 md:pt-16">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55 }}
            >
              <span className="inline-flex items-center gap-2 rounded-full border border-[#E5E6DC] bg-[#EAF2E4] px-3.5 py-1 text-xs font-semibold text-[#2F6B22]">
                <Volume2 size={13} />
                Powered by Voqalize · Voice-first elder care
              </span>

              <div className="mt-5 min-h-[210px] sm:min-h-[235px]">
                <AnimatePresence mode="wait">
                  <motion.div
                    key={heroIdx}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -12 }}
                    transition={{ duration: 0.45 }}
                  >
                    <p className="text-sm font-semibold text-[#B88324] sm:text-base">
                      {hero.whisper}
                    </p>
                    <h1 className="mt-2 font-pixel text-4xl font-semibold leading-[1.08] tracking-tight text-[#19231B] sm:text-5xl">
                      {hero.title}
                    </h1>
                    <p className="mt-4 text-lg font-medium text-[#2F6B22]">
                      {hero.sub}
                    </p>
                  </motion.div>
                </AnimatePresence>
              </div>

              <div className="mt-2 flex items-center gap-1.5">
                {HERO_HEADLINES.map((_, idx) => (
                  <button
                    key={idx}
                    type="button"
                    aria-label={`Show headline ${idx + 1}`}
                    onClick={() => setHeroIdx(idx)}
                    className={`h-1.5 rounded-full transition-all ${
                      heroIdx === idx ? "w-7 bg-[#2F6B22]" : "w-2 bg-[#E5E6DC]"
                    }`}
                  />
                ))}
              </div>

              <p className="mt-4 max-w-xl text-base leading-relaxed text-[#687267]">
                Maa should not have to learn a complicated smartphone just to hear a bhajan,
                check a reminder, stay safe from a suspicious message, or feel connected to her family.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3">
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#25551B]"
                >
                  Experience Sakhie
                  <ArrowRight size={16} />
                </Link>
                <a
                  href="#how-it-works"
                  className="inline-flex items-center gap-2 rounded-full border border-[#E5E6DC] bg-white px-6 py-3.5 text-sm font-semibold text-[#19231B] transition hover:border-[#7AC142]"
                >
                  See how it works
                </a>
              </div>

              <p className="mt-5 text-xs text-[#687267]">
                A little more independence for Maa. A little more peace of mind for the family.
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.65, delay: 0.1 }}
            >
              <HeroScene />
            </motion.div>
          </section>

          {/* EMOTIONAL ANCHOR QUOTE */}
          <section className="py-16 md:py-20">
            <motion.div
              initial={{ opacity: 0, y: 26, scale: 0.985 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={{ once: true, amount: 0.35 }}
              transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
              className="mx-auto max-w-4xl border-y border-[#E5E6DC]/80 px-5 py-14 text-center"
            >
              <p className="font-display text-2xl font-medium leading-snug text-[#19231B] sm:text-3xl">
                &ldquo;She taught me how to speak. The least I can do is make sure she is never left in silence.&rdquo;
              </p>
              <p className="mt-3 text-xs font-semibold uppercase tracking-[0.16em] text-[#2F6B22]">
                Sakhie is for the hours between those two minutes.
              </p>
            </motion.div>
          </section>

          {/* THE PROBLEM */}
          <section className="py-20 md:py-28">
            <div className="mx-auto max-w-6xl px-5">
              <motion.div
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
                className="max-w-2xl"
              >
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
                  The problem
                </p>
                <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                  They have stories. Who is listening?
                </h2>
                <p className="mt-4 text-base leading-relaxed text-[#687267]">
                  India&apos;s older population is growing rapidly, and published research documents
                  significant loneliness among older adults. These figures describe published population
                  research — not Sakhie users.
                </p>
              </motion.div>

              <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <motion.article
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.25 }}
                  transition={{ duration: 0.45, delay: 0 }}
                  whileHover={{ y: -4 }}
                  className="rounded-2xl border border-[#E5E6DC] bg-white p-6 shadow-sm transition hover:border-[#7AC142]"
                >
                  <p className="font-display text-4xl font-semibold text-[#2F6B22]">
                    <CountUp target={149} suffix="M" />
                  </p>
                  <p className="mt-2 text-sm font-medium text-[#19231B]">Indians aged 60+ (2022)</p>
                  <a
                    href="https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf"
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs text-[#687267] underline underline-offset-2 hover:text-[#2F6B22]"
                  >
                    UNFPA India 2023 <ExternalLink size={11} />
                  </a>
                </motion.article>

                <motion.article
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.25 }}
                  transition={{ duration: 0.45, delay: 0.08 }}
                  whileHover={{ y: -4 }}
                  className="rounded-2xl border border-[#E5E6DC] bg-white p-6 shadow-sm transition hover:border-[#7AC142]"
                >
                  <p className="font-display text-4xl font-semibold text-[#2F6B22]">
                    <CountUp target={347} suffix="M" />
                  </p>
                  <p className="mt-2 text-sm font-medium text-[#19231B]">Projected aged 60+ by 2050</p>
                  <a
                    href="https://india.unfpa.org/sites/default/files/pub-pdf/iar_2023_rgb_web.pdf"
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs text-[#687267] underline underline-offset-2 hover:text-[#2F6B22]"
                  >
                    UNFPA India 2023 <ExternalLink size={11} />
                  </a>
                </motion.article>

                <motion.article
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.25 }}
                  transition={{ duration: 0.45, delay: 0.16 }}
                  whileHover={{ y: -4 }}
                  className="rounded-2xl border border-[#E5E6DC] bg-white p-6 shadow-sm transition hover:border-[#D9A441]"
                >
                  <p className="font-display text-4xl font-semibold text-[#D9A441]">
                    <CountUp target={20.5} decimals={1} suffix="%" />
                  </p>
                  <p className="mt-2 text-sm font-medium text-[#19231B]">
                    Moderate loneliness (adults 45+)
                  </p>
                  <a
                    href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8511338/"
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs text-[#687267] underline underline-offset-2 hover:text-[#2F6B22]"
                  >
                    PMC8511338 <ExternalLink size={11} />
                  </a>
                </motion.article>

                <motion.article
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.25 }}
                  transition={{ duration: 0.45, delay: 0.24 }}
                  whileHover={{ y: -4 }}
                  className="rounded-2xl border border-[#E5E6DC] bg-white p-6 shadow-sm transition hover:border-[#D9A441]"
                >
                  <p className="font-display text-4xl font-semibold text-[#D9A441]">
                    <CountUp target={13.3} decimals={1} suffix="%" />
                  </p>
                  <p className="mt-2 text-sm font-medium text-[#19231B]">
                    Severe loneliness (adults 45+)
                  </p>
                  <a
                    href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8511338/"
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-flex items-center gap-1 text-xs text-[#687267] underline underline-offset-2 hover:text-[#2F6B22]"
                  >
                    PMC8511338 <ExternalLink size={11} />
                  </a>
                </motion.article>
              </div>
            </div>
          </section>

          {/* HOW IT WORKS */}
          <section id="how-it-works" className="mx-auto max-w-6xl px-5 py-20 md:py-24">
            <div className="mb-10 max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#2F6B22]">
                How Sakhie works
              </p>
              <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                A conversation can bring two worlds closer.
              </h2>
            </div>
            <HowItWorksSequence />
          </section>

          {/* TWO EXPERIENCES */}
          <section className="py-20 md:py-28">
            <motion.div
              initial={{ opacity: 0, y: 26 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
              className="mx-auto max-w-6xl px-5"
            >
              <div className="mb-10 max-w-2xl">
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
                  Two experiences, one relationship
                </p>
                <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                  Built for Maa&apos;s ease and family clarity.
                </h2>
              </div>

              <div className="grid gap-6 md:grid-cols-2">
                {/* Maa's phone */}
                <article className="rounded-[24px] border border-[#E5E6DC] bg-white p-7">
                  <div className="flex items-center justify-between">
                    <div className="grid size-11 place-items-center rounded-2xl bg-[#EAF2E4] text-[#2F6B22]">
                      <Smartphone size={22} />
                    </div>
                    <span className="rounded-full bg-[#F7F6F0] px-3 py-1 text-[11px] font-semibold text-[#687267]">
                      Native Android · Kotlin & Compose
                    </span>
                  </div>
                  <h3 className="mt-5 font-display text-3xl font-medium text-[#19231B]">
                    Maa&apos;s phone
                  </h3>
                  <ul className="mt-5 space-y-2.5 text-sm text-[#687267]">
                    {[
                      "Single-screen warm ivory interface with one large talk button",
                      "English, Kannada, Hindi, Kanglish, and Hinglish voice support",
                      "Voice reminders & notification buttons — zero scheduling clutter",
                      "Direct devotional music playback on YouTube",
                      "Scam warnings with on-device OTP/number redaction",
                      "Floating bubble for safe cross-app navigation",
                    ].map((item) => (
                      <li key={item} className="flex items-start gap-2.5">
                        <Check size={16} className="mt-0.5 shrink-0 text-[#2F6B22]" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </article>

                {/* Family dashboard */}
                <article className="rounded-[24px] border border-[#E5E6DC] bg-white p-7">
                  <div className="flex items-center justify-between">
                    <div className="grid size-11 place-items-center rounded-2xl bg-[#EAF2E4] text-[#2F6B22]">
                      <Laptop size={22} />
                    </div>
                    <span className="rounded-full bg-[#F7F6F0] px-3 py-1 text-[11px] font-semibold text-[#687267]">
                      Next.js 16 · Live SSE updates
                    </span>
                  </div>
                  <h3 className="mt-5 font-display text-3xl font-medium text-[#19231B]">
                    Family dashboard
                  </h3>
                  <ul className="mt-5 space-y-2.5 text-sm text-[#687267]">
                    {[
                      "Son/daughter-managed reminders with delivery vs. acknowledgement history",
                      "Passwordless QR code pairing for Maa's phone",
                      "Mother-approved memory insights (read-only)",
                      "Consent-gated conversation & activity timelines",
                      "Live Safety Centre with redacted evidence and follow-ups",
                      "Optional call-escalation policy (real PSTN currently disabled)",
                    ].map((item) => (
                      <li key={item} className="flex items-start gap-2.5">
                        <Check size={16} className="mt-0.5 shrink-0 text-[#2F6B22]" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                  <Link
                    href="/dashboard"
                    className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#25551B]"
                  >
                    Open Family Dashboard
                    <ArrowRight size={15} />
                  </Link>
                </article>
              </div>
            </motion.div>
          </section>

          {/* VOQALIZE ARCHITECTURE */}
          <section id="voqalize" className="mx-auto max-w-6xl px-5 py-20 md:py-28">
            <motion.div
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.82, ease: [0.22, 1, 0.36, 1] }}
              className="mb-10 max-w-3xl"
            >
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#2F6B22]">
                Powered by Voqalize
              </p>
              <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                A voice experience is more than recognising words.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-[#687267]">
                Voqalize powers the real-time voice experience. Sakhie&apos;s self-hosted Brain
                understands the context, decides what to do, and connects conversations to validated
                actions across FastAPI and Android.
              </p>
            </motion.div>
            <VoqalizeSection />
          </section>

          {/* SAKHIE EVERYWHERE */}
          <section className="py-20 md:py-28">
            <motion.div
              initial={{ opacity: 0, y: 26 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
              className="mx-auto max-w-6xl px-5"
            >
              <div className="grid items-center gap-10 lg:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#D9A441]">
                    Sakhie Everywhere
                  </p>
                  <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                    She shouldn&apos;t have to search for Sakhie.
                  </h2>
                  <p className="mt-4 text-base leading-relaxed text-[#687267]">
                    With a floating side bubble, Quick Settings tile, allowlisted intents, and
                    restricted opt-in accessibility, Sakhie stays one calm tap away — while drawing
                    a hard line against financial automation.
                  </p>

                  <div className="mt-7 grid gap-3 sm:grid-cols-2">
                    {everywhereLevels.map(([num, title, desc]) => (
                      <div key={num} className="rounded-2xl border border-[#E5E6DC] bg-white p-4">
                        <span className="font-pixel text-xs text-[#2F6B22]">{num}</span>
                        <p className="mt-1 text-sm font-semibold text-[#19231B]">{title}</p>
                        <p className="mt-1 text-xs leading-relaxed text-[#687267]">{desc}</p>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Illustrative phone preview */}
                <div className="mx-auto w-full max-w-[320px] rounded-[36px] border-4 border-[#19231B] bg-[#F7F6F0] p-4 shadow-[0_20px_50px_rgba(25,35,27,0.12)]">
                  <div className="mx-auto mb-3 h-1.5 w-16 rounded-full bg-[#19231B]/20" />
                  <div className="relative flex h-[400px] flex-col justify-between rounded-[24px] border border-[#E5E6DC] bg-white p-5">
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[#687267]">
                        Illustrative mockup
                      </p>
                      <p className="mt-1 font-display text-lg font-medium text-[#19231B]">
                        Good evening, Maa
                      </p>
                    </div>

                    <div className="flex flex-col items-center">
                      <div className="grid size-24 place-items-center rounded-full bg-[#EAF2E4]">
                        <div className="grid size-18 place-items-center rounded-full bg-[#2F6B22] text-white shadow-sm">
                          <Mic size={26} />
                        </div>
                      </div>
                      <p className="mt-3 text-xs font-medium text-[#2F6B22]">Ready to talk</p>
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center gap-2 rounded-xl bg-[#EAF2E4] px-3 py-2 text-xs text-[#2F6B22]">
                        <Bell size={14} />
                        <span>Morning reminder acknowledged</span>
                      </div>
                      <div className="flex items-center gap-2 rounded-xl bg-[#FDF8EC] px-3 py-2 text-xs text-[#8C6115]">
                        <ShieldAlert size={14} />
                        <span>Risky link warning ready</span>
                      </div>
                    </div>

                    {/* Floating bubble */}
                    <motion.div
                      animate={{ y: [-4, 4, -4] }}
                      transition={{ duration: 3.4, repeat: Infinity, ease: "easeInOut" }}
                      className="absolute -right-3 top-28 grid size-12 place-items-center rounded-full border-2 border-[#D9A441] bg-[#2F6B22] text-white shadow-md"
                      title="Floating Sakhie bubble"
                    >
                      <Sparkles size={18} />
                    </motion.div>
                  </div>
                </div>
              </div>
            </motion.div>
          </section>

          {/* SAFETY */}
          <section id="safety" className="mx-auto max-w-6xl px-5 py-20 md:py-28">
            <motion.div
              initial={{ opacity: 0, y: 26 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
              className="grid gap-10 lg:grid-cols-5"
            >
              <div className="lg:col-span-2">
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#2F6B22]">
                  Safety & trust
                </p>
                <h2 className="mt-2 font-display text-4xl font-medium tracking-tight text-[#19231B]">
                  A familiar voice should never become a reason to trust blindly.
                </h2>
                <p className="mt-4 text-sm leading-relaxed text-[#687267]">
                  Trust is enforced in architecture — backend authorization, on-device redaction,
                  deterministic scam rules, and explicit user confirmations.
                </p>
                <div className="mt-6 inline-flex items-center gap-2 rounded-full bg-[#EAF2E4] px-4 py-2 text-xs font-semibold text-[#2F6B22]">
                  <Lock size={14} />
                  Mother owns consent and privacy
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:col-span-3">
                {safetyPrinciples.map((text) => (
                  <div
                    key={text}
                    className="flex items-start gap-3 rounded-2xl border border-[#E5E6DC] bg-white p-4"
                  >
                    <ShieldCheck size={18} className="mt-0.5 shrink-0 text-[#2F6B22]" />
                    <p className="text-sm leading-relaxed text-[#19231B]">{text}</p>
                  </div>
                ))}
              </div>
            </motion.div>
          </section>

          {/* FINAL CTA */}
          <section className="mx-auto max-w-6xl px-5 pb-24">
            <motion.div
              initial={{ opacity: 0, y: 28, scale: 0.98 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.88, ease: [0.22, 1, 0.36, 1] }}
              className="rounded-[28px] border border-[#E5E6DC] bg-gradient-to-br from-[#EAF2E4] via-[#F0EFE6] to-[#FDF8EC] px-6 py-16 text-center shadow-[0_18px_50px_rgba(25,35,27,0.06)] md:px-12"
            >
              <HeartHandshake size={32} className="mx-auto text-[#2F6B22]" />
              <h2 className="mt-4 font-display text-4xl font-medium tracking-tight text-[#19231B] md:text-5xl">
                Make the next call a little more meaningful.
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-base text-[#495749]">
                Give Maa a simpler way to speak. Give yourself a reason to call.
              </p>
              <div className="mt-8 flex flex-wrap justify-center gap-3">
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded-full bg-[#2F6B22] px-7 py-3.5 text-sm font-semibold text-white transition hover:bg-[#25551B]"
                >
                  Set up your family
                  <ArrowRight size={16} />
                </Link>
              </div>
            </motion.div>
          </section>
        </main>

        {/* FOOTER */}
        <footer className="border-t border-[#E5E6DC]/80 bg-[#F7F6F0] py-10">
          <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-5 text-xs text-[#687267] sm:flex-row">
            <div className="flex items-center gap-2 font-medium text-[#19231B]">
              <Leaf size={14} className="text-[#2F6B22]" />
              Sakhie · Built for the hours between calls
            </div>
            <div className="flex flex-wrap items-center gap-5">
              <a
                href="https://github.com/harshithGowda735/CommunityX"
                target="_blank"
                rel="noreferrer"
                className="hover:text-[#2F6B22]"
              >
                GitHub
              </a>
              <a href="#voqalize" className="hover:text-[#2F6B22]">
                Engineering
              </a>
              <a href="#safety" className="hover:text-[#2F6B22]">
                Privacy & safety
              </a>
              <span>Not a medical or emergency service.</span>
            </div>
          </div>
        </footer>
      </div>
    </MotionConfig>
  );
}
