import Link from "next/link";
export default function RecordPage() {
  return <section className="rounded-3xl bg-white p-8"><h1 className="text-3xl font-semibold">Record a voice note</h1><p className="mt-3 text-[#738076]">Recording requires an established and authorized connection.</p><Link className="mt-6 inline-block text-[#315746] underline" href="/dashboard/connection">Review connection</Link></section>;
}
