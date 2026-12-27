export default function Home() {
  return (
    <main className="min-h-screen bg-[#fbf8f1] px-6 py-16 text-[#27372f]">
      <section className="mx-auto max-w-5xl rounded-[32px] bg-[#fffdf8] p-10 shadow-[0_20px_60px_rgba(80,70,45,0.12)]">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[#a56f32]">Sakhie Family</p>
        <h1 className="mt-4 max-w-2xl text-5xl font-semibold leading-tight">
          Care, connection, and peace of mind.
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-8 text-[#657067]">
          Sakhie helps families stay gently connected with consent, clarity, and warmth.
        </p>
        <a
          href="/dashboard"
          className="mt-8 inline-flex rounded-full bg-[#315746] px-6 py-3 font-semibold text-white"
        >
          Open family overview
        </a>
      </section>
    </main>
  );
}
