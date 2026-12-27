export default function DashboardPage() {
  return (
    <div className="space-y-6">
      <header>
        <p className="text-sm font-medium text-[#a56f32]">Today</p>
        <h1 className="mt-1 text-3xl font-semibold">Family overview</h1>
      </header>
      <div className="grid gap-4 md:grid-cols-3">
        {[
          ["Mother's status", "Not connected yet"],
          ["Today's reminders", "No reminders yet"],
          ["Consent sharing", "Setup required"],
        ].map(([title, detail]) => (
          <article key={title} className="rounded-2xl bg-white p-5 shadow-sm">
            <p className="text-sm text-[#738076]">{title}</p>
            <p className="mt-3 font-semibold">{detail}</p>
          </article>
        ))}
      </div>
      <article className="rounded-2xl border border-dashed border-[#cfc7b4] bg-[#fffdf8] p-8 text-center">
        <p className="font-semibold">No authorized activity yet</p>
        <p className="mt-2 text-sm text-[#738076]">
          Live activity appears only after mother-approved pairing and consent.
        </p>
      </article>
    </div>
  );
}
