import Link from "next/link";
import {
  Activity,
  Bell,
  ContactRound,
  MessageCircle,
  Mic,
  Settings,
  ShieldCheck,
  UserRound,
} from "lucide-react";

const links = [
  ["Overview", "/dashboard", Activity],
  ["Connection", "/dashboard/connection", ContactRound],
  ["Record", "/dashboard/record", Mic],
  ["Voice notes", "/dashboard/voice-notes", MessageCircle],
  ["Reminders", "/dashboard/reminders", Bell],
  ["Chats", "/dashboard/chats", MessageCircle],
  ["Activity", "/dashboard/activity", Activity],
  ["Safety", "/dashboard/safety", ShieldCheck],
  ["Settings", "/dashboard/settings", Settings],
] as const;

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="min-h-screen bg-[#f7f4eb]">
      <div className="mx-auto flex max-w-7xl gap-6 px-4 py-6">
        <aside className="hidden w-64 shrink-0 rounded-3xl bg-[#315746] p-5 text-white md:block">
          <div className="mb-8 flex items-center gap-3 px-2">
            <div className="grid size-10 place-items-center rounded-full bg-[#e9bb73] text-[#315746]">
              <UserRound size={20} />
            </div>
            <div>
              <p className="font-semibold">Sakhie Family</p>
              <p className="text-xs text-white/70">Connected care</p>
            </div>
          </div>
          <nav className="space-y-1">
            {links.map(([label, href, Icon]) => (
              <Link
                key={href}
                href={href}
                className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm text-white/80 hover:bg-white/10 hover:text-white"
              >
                <Icon size={18} />
                {label}
              </Link>
            ))}
          </nav>
        </aside>
        <section className="min-w-0 flex-1">{children}</section>
      </div>
    </main>
  );
}
