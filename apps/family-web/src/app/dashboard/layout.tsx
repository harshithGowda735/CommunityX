"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  Activity,
  Bell,
  ContactRound,
  LogOut,
  Menu,
  MessageCircle,
  Radio,
  Settings,
  ShieldCheck,
  Sparkles,
  UserRound,
  X,
} from "lucide-react";
import { AuthGate } from "@/components/AuthGate";
import { FamilyProvider, useFamily } from "@/components/FamilyProvider";

const links = [
  ["Overview", "/dashboard", Activity],
  ["Reminders", "/dashboard/reminders", Bell],
  ["Memories", "/dashboard/memories", Sparkles],
  ["Activity", "/dashboard/activity", Activity],
  ["Conversations", "/dashboard/chats", MessageCircle],
  ["Safety centre", "/dashboard/safety", ShieldCheck],
  ["Connection", "/dashboard/connection", ContactRound],
  ["Consent & settings", "/dashboard/settings", Settings],
] as const;

function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, loading, activeMotherName, liveStatus, lastUpdated, logout } = useFamily();
  const [mobileOpen, setMobileOpen] = useState(false);

  if (loading || !user) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#F7F6F0] px-4 py-10">
        <div className="w-full max-w-lg">
          <AuthGate>{children}</AuthGate>
        </div>
      </main>
    );
  }

  const statusColor =
    liveStatus === "live"
      ? "bg-[#2F6B22]"
      : liveStatus === "polling"
      ? "bg-[#D9A441]"
      : "bg-[#9ca3af]";

  const statusLabel =
    liveStatus === "live"
      ? "Live updates"
      : liveStatus === "polling"
      ? "Auto-refresh"
      : liveStatus === "connecting"
      ? "Connecting..."
      : "Offline";

  return (
    <main className="min-h-screen bg-[#F7F6F0] text-[#19231B]">
      <div className="mx-auto flex max-w-7xl flex-col gap-5 px-4 py-5 md:flex-row">
        {/* Mobile header */}
        <div className="flex items-center justify-between rounded-2xl bg-[#2F6B22] px-4 py-3 text-white md:hidden">
          <div className="flex items-center gap-2.5">
            <div className="grid size-8 place-items-center rounded-full bg-[#e9bb73] text-[#315746]">
              <UserRound size={16} />
            </div>
            <span className="font-semibold">Sakhie Family</span>
          </div>
          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            aria-label="Toggle navigation"
            className="rounded-lg p-1.5 hover:bg-white/10"
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        {/* Sidebar */}
        <aside
          className={`${
            mobileOpen ? "block" : "hidden"
          } w-full shrink-0 rounded-3xl bg-[#2F6B22] p-5 text-white md:sticky md:top-5 md:block md:w-64 md:self-start`}
        >
          <div className="mb-7 hidden items-center gap-3 px-2 md:flex">
            <div className="grid size-10 place-items-center rounded-full bg-[#D9A441] text-[#19231B]">
              <UserRound size={20} />
            </div>
            <div>
              <Link href="/" className="font-display text-lg font-semibold leading-tight hover:underline">
                Sakhie Family
              </Link>
              <p className="text-xs text-white/75">
                {activeMotherName ? `Care for ${activeMotherName}` : "Connected care"}
              </p>
            </div>
          </div>

          <nav className="space-y-1">
            {links.map(([label, href, Icon]) => {
              const active = pathname === href;
              return (
                <Link
                  key={href}
                  href={href}
                  onClick={() => setMobileOpen(false)}
                  className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${
                    active
                      ? "bg-white/15 font-semibold text-white"
                      : "text-white/80 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <Icon size={18} />
                  {label}
                </Link>
              );
            })}
          </nav>

          {user && (
            <div className="mt-8 space-y-3 border-t border-white/15 pt-4 text-xs text-white/80">
              <div className="flex items-center gap-2 px-2">
                <Radio size={14} />
                <span className={`inline-block size-2 rounded-full ${statusColor}`} />
                <span>{statusLabel}</span>
              </div>
              {lastUpdated && (
                <p className="px-2 text-[11px] text-white/60">
                  Updated {new Date(lastUpdated).toLocaleTimeString()}
                </p>
              )}
              <div className="px-2 pt-1">
                <p className="font-medium text-white">{user.display_name}</p>
                <p className="capitalize text-white/65">{user.role} account</p>
              </div>
              <button
                type="button"
                onClick={logout}
                className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm text-white/85 hover:bg-white/10"
              >
                <LogOut size={16} />
                Sign out
              </button>
            </div>
          )}
        </aside>

        <section className="min-w-0 flex-1">
          <AuthGate>{children}</AuthGate>
        </section>
      </div>
    </main>
  );
}

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <FamilyProvider>
      <DashboardShell>{children}</DashboardShell>
    </FamilyProvider>
  );
}
