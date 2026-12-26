import { BackendStatus } from "@/components/backend-status";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-6 py-24">
      <h1 className="text-3xl font-semibold">Executive Intelligence Dashboard</h1>
      <BackendStatus />
    </main>
  );
}
