import { InfrastructureStatus } from "@/components/infrastructure-status";

export default function Home() {
  return (
    <main className="mx-auto grid min-h-screen max-w-xl content-center gap-8 px-5 py-12">
      <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">NeuroGraph-RAG</h1>
      <InfrastructureStatus />
    </main>
  );
}
