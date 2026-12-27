export default function ConnectionPage() {
  return <EmptySection title="Mother's connection" detail="Pairing is not connected yet." />;
}

function EmptySection({ title, detail }: { title: string; detail: string }) {
  return (
    <section className="rounded-3xl bg-white p-8">
      <h1 className="text-3xl font-semibold">{title}</h1>
      <p className="mt-3 text-[#738076]">{detail}</p>
    </section>
  );
}
