"use client";

import { motion } from "motion/react";
import { Gauge } from "lucide-react";

const EASE = [0.22, 1, 0.36, 1] as const;

const liveMetrics = [
  { value: "70 ms", label: "WebRTC RTT", note: "cellular, udp" },
  { value: "0.0%", label: "Packet loss", note: "live session f0bde65f" },
  { value: "2 ms", label: "Audio jitter", note: "concealed 0.4%" },
  { value: "1.14 s", label: "Session connect", note: "835 ms answer + 307 ms ICE" },
  { value: "1.21 s", label: "Agent ready", note: "from call start" },
] as const;

function AnimatedEdge({
  d,
  color = "#2F6B22",
  delay = 0,
  dashed = false,
}: {
  d: string;
  color?: string;
  delay?: number;
  dashed?: boolean;
}) {
  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke="#E5E6DC"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray={dashed ? "6 6" : undefined}
      />
      <motion.path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray="10 18"
        initial={{ strokeDashoffset: 0 }}
        animate={{ strokeDashoffset: -56 }}
        transition={{
          duration: 2.2,
          repeat: Infinity,
          ease: "linear",
          delay,
        }}
      />
    </g>
  );
}

function DiagramBlock({
  x,
  y,
  w,
  h,
  title,
  sub,
  badge,
  tone = "sakhie",
  delay = 0,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  sub: string;
  badge?: string;
  tone?: "voqalize" | "sakhie" | "data" | "user";
  delay?: number;
}) {
  const palette =
    tone === "voqalize"
      ? { fill: "#EAF2E4", stroke: "#2F6B22", badgeBg: "#2F6B22", badgeText: "#FFFFFF" }
      : tone === "sakhie"
      ? { fill: "#FDF8EC", stroke: "#D9A441", badgeBg: "#D9A441", badgeText: "#19231B" }
      : tone === "data"
      ? { fill: "#F7F6F0", stroke: "#687267", badgeBg: "#E5E6DC", badgeText: "#19231B" }
      : { fill: "#FFFFFF", stroke: "#19231B", badgeBg: "#19231B", badgeText: "#FFFFFF" };

  return (
    <motion.g
      initial={{ opacity: 0, y: 12 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.25 }}
      transition={{ duration: 0.55, delay, ease: EASE }}
      className="cursor-default"
    >
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx="14"
        fill={palette.fill}
        stroke={palette.stroke}
        strokeWidth="2"
      />
      {badge && (
        <>
          <rect
            x={x + 14}
            y={y - 10}
            width={badge.length * 6.4 + 18}
            height="20"
            rx="10"
            fill={palette.badgeBg}
          />
          <text
            x={x + 23}
            y={y + 3.5}
            fontSize="9.5"
            fontWeight="700"
            letterSpacing="0.06em"
            fill={palette.badgeText}
            fontFamily="var(--font-inter), sans-serif"
          >
            {badge.toUpperCase()}
          </text>
        </>
      )}
      <text
        x={x + w / 2}
        y={y + h / 2 - 4}
        textAnchor="middle"
        fontSize="13.5"
        fontWeight="700"
        fill="#19231B"
        fontFamily="var(--font-inter), sans-serif"
      >
        {title}
      </text>
      <text
        x={x + w / 2}
        y={y + h / 2 + 15}
        textAnchor="middle"
        fontSize="10.5"
        fill="#687267"
        fontFamily="var(--font-inter), sans-serif"
      >
        {sub}
      </text>
    </motion.g>
  );
}

export function VoqalizeSection() {
  return (
    <div className="space-y-8">
      {/* ANIMATED MERMAID-STYLE BLOCK ARCHITECTURE DIAGRAM */}
      <motion.div
        initial={{ opacity: 0, y: 22 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.2 }}
        transition={{ duration: 0.75, ease: EASE }}
        className="relative overflow-hidden rounded-[26px] border border-[#E5E6DC] bg-white p-5 shadow-[0_14px_40px_rgba(25,35,27,0.04)] md:p-8"
      >
        {/* Subtle dot/line blueprint grid */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 opacity-[0.22]"
          style={{
            backgroundImage:
              "linear-gradient(to right, #D8DACD 1px, transparent 1px), linear-gradient(to bottom, #D8DACD 1px, transparent 1px)",
            backgroundSize: "28px 28px",
          }}
        />

        <div className="relative">
          {/* Header & Legend */}
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#E5E6DC] bg-[#F7F6F0] px-3.5 py-1.5 text-xs font-semibold text-[#2F6B22]">
              <span className="relative flex size-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#7AC142] opacity-75" />
                <span className="relative inline-flex size-2 rounded-full bg-[#2F6B22]" />
              </span>
              System Architecture Flow
            </div>

            <div className="flex flex-wrap items-center gap-4 text-[11px] font-medium text-[#687267]">
              <span className="inline-flex items-center gap-1.5">
                <span className="size-2.5 rounded-sm border border-[#2F6B22] bg-[#EAF2E4]" />
                Voqalize Runtime
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="size-2.5 rounded-sm border border-[#D9A441] bg-[#FDF8EC]" />
                Sakhie Brain & Logic
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="size-2.5 rounded-sm border border-[#687267] bg-[#F7F6F0]" />
                Storage
              </span>
            </div>
          </div>

          {/* Responsive SVG Block Diagram */}
          <div className="overflow-x-auto">
            <svg
              viewBox="0 0 980 430"
              className="mx-auto min-w-[740px] w-full"
              role="img"
              aria-label="Sakhie system architecture diagram powered by Voqalize"
            >
              {/* Arrow markers */}
              <defs>
                <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#2F6B22" />
                </marker>
                <marker id="arr-honey" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 0 L 10 5 L 0 10 z" fill="#D9A441" />
                </marker>
              </defs>

              {/* Animated Connectors */}
              {/* Android -> Voqalize */}
              <AnimatedEdge d="M 230 82 L 320 82" color="#2F6B22" delay={0} />
              {/* Voqalize -> Brain */}
              <AnimatedEdge d="M 590 82 L 680 82" color="#2F6B22" delay={0.3} />
              {/* Brain <-> Groq */}
              <AnimatedEdge d="M 815 124 L 815 178" color="#D9A441" delay={0.5} />
              {/* Brain -> FastAPI */}
              <AnimatedEdge d="M 680 108 C 610 140, 560 155, 515 186" color="#D9A441" delay={0.6} />
              {/* FastAPI <-> Postgres */}
              <AnimatedEdge d="M 380 264 L 250 326" color="#687267" delay={0.8} dashed />
              {/* FastAPI <-> Redis */}
              <AnimatedEdge d="M 455 264 L 455 326" color="#687267" delay={0.9} dashed />
              {/* FastAPI -> Dashboard (SSE) */}
              <AnimatedEdge d="M 540 264 L 710 326" color="#2F6B22" delay={1.0} />
              {/* FastAPI -> Android Action Gateway */}
              <AnimatedEdge d="M 320 226 L 230 226" color="#D9A441" delay={1.1} />
              {/* Android Action Gateway -> Android App */}
              <AnimatedEdge d="M 125 186 L 125 124" color="#2F6B22" delay={1.2} />

              {/* Subtle edge labels */}
              <text x="275" y="70" textAnchor="middle" fontSize="9.5" fill="#2F6B22" fontWeight="600">
                WebRTC
              </text>
              <text x="635" y="70" textAnchor="middle" fontSize="9.5" fill="#2F6B22" fontWeight="600">
                wss://
              </text>
              <text x="275" y="214" textAnchor="middle" fontSize="9.5" fill="#8C6115" fontWeight="600">
                Actions
              </text>
              <text x="665" y="294" textAnchor="middle" fontSize="9.5" fill="#2F6B22" fontWeight="600">
                Live SSE
              </text>

              {/* Row 1 */}
              <DiagramBlock
                x={20}
                y={40}
                w={210}
                h={84}
                badge="Android App"
                title="Maa's Phone"
                sub="Kotlin · Compose · EN / KN / HI"
                tone="user"
                delay={0}
              />
              <DiagramBlock
                x={320}
                y={40}
                w={270}
                h={84}
                badge="Voqalize"
                title="Voqalize Runtime"
                sub="audira-multi STT · aurivox-1/rohan TTS"
                tone="voqalize"
                delay={0.12}
              />
              <DiagramBlock
                x={680}
                y={40}
                w={270}
                h={84}
                badge="Render Docker"
                title="Sakhie Agent Brain"
                sub="voqalize-agent-sdk 0.18.0 · Safety first"
                tone="sakhie"
                delay={0.24}
              />

              {/* Row 2 */}
              <DiagramBlock
                x={20}
                y={186}
                w={210}
                h={78}
                badge="Device Layer"
                title="Action Gateway"
                sub="YouTube · Uber · Bubble · Alarms"
                tone="sakhie"
                delay={0.32}
              />
              <DiagramBlock
                x={320}
                y={186}
                w={270}
                h={78}
                badge="Render Docker"
                title="FastAPI Backend"
                sub="Auth · Consent · Reminders · Redaction"
                tone="sakhie"
                delay={0.4}
              />
              <DiagramBlock
                x={680}
                y={186}
                w={270}
                h={78}
                badge="LLM Router"
                title="Groq Intent Engine"
                sub="openai/gpt-oss-20b · Structured JSON"
                tone="sakhie"
                delay={0.48}
              />

              {/* Row 3 */}
              <DiagramBlock
                x={120}
                y={326}
                w={210}
                h={72}
                badge="Database"
                title="PostgreSQL 16"
                sub="Alembic 0001–0010 · Audit & Memory"
                tone="data"
                delay={0.56}
              />
              <DiagramBlock
                x={365}
                y={326}
                w={180}
                h={72}
                badge="Cache"
                title="Redis 7"
                sub="Optional shared state"
                tone="data"
                delay={0.62}
              />
              <DiagramBlock
                x={605}
                y={326}
                w={265}
                h={72}
                badge="Vercel"
                title="Family Dashboard"
                sub="Next.js 16 · Reminders · Activity · Safety"
                tone="voqalize"
                delay={0.68}
              />
            </svg>
          </div>
        </div>
      </motion.div>

      {/* REAL MEASURED LATENCY & QUALITY STRIP */}
      <motion.div
        initial={{ opacity: 0, y: 18 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, amount: 0.2 }}
        transition={{ duration: 0.72, ease: EASE }}
        className="rounded-[24px] border border-[#E5E6DC] bg-[#FFFFFF] p-6 md:p-7"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Gauge size={18} className="text-[#2F6B22]" />
            <h3 className="font-display text-xl font-medium text-[#19231B]">
              Measured real-device Voqalize WebRTC telemetry
            </h3>
          </div>
          <span className="rounded-full bg-[#EAF2E4] px-3 py-1 text-[11px] font-semibold text-[#2F6B22]">
            iQOO I2302 · session f0bde65f · cellular UDP
          </span>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {liveMetrics.map((m, idx) => (
            <motion.div
              key={m.label}
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.55, delay: idx * 0.06, ease: EASE }}
              className="rounded-2xl border border-[#E5E6DC] bg-[#F7F6F0] p-4"
            >
              <p className="font-display text-2xl font-semibold text-[#2F6B22]">{m.value}</p>
              <p className="mt-1 text-xs font-semibold text-[#19231B]">{m.label}</p>
              <p className="mt-0.5 text-[11px] text-[#687267]">{m.note}</p>
            </motion.div>
          ))}
        </div>
        <p className="mt-3 text-[11px] text-[#687267]">
          Values captured directly from live Android logcat on physical device <code className="text-[#19231B]">10BE7C2JB4000E3</code>. Configured speech languages: <strong className="text-[#19231B]">English (en-IN), Kannada (kn), and Hindi (hi)</strong> via <code className="text-[#19231B]">audira-multi</code>.
        </p>
      </motion.div>
    </div>
  );
}
