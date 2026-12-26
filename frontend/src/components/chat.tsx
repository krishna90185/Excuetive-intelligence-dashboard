"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, useState } from "react";

import { apiDownload, apiPost } from "@/lib/api";

type Reply = {
  view: string | null;
  filters: Record<string, string>;
  answer: string;
  evidence: { source: string; record_count: number }[];
  used_llm: boolean;
  download: { kind: string; format: string } | null;
};
type Turn = { question: string; reply?: Reply; error?: string };

export function Chat() {
  const router = useRouter();
  const path = usePathname();
  const params = useSearchParams();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);

  async function ask(event: FormEvent) {
    event.preventDefault();
    const question = text.trim();
    if (!question) return;
    setText("");
    setBusy(true);
    try {
      const reply = await apiPost<Reply>("/api/v1/chat", {
        message: question,
        context: { view: path, filters: Object.fromEntries(params.entries()) },
      });
      setTurns((t) => [...t, { question, reply }]);
      if (reply.view) {
        const query = new URLSearchParams(reply.filters).toString();
        router.push(query ? `${reply.view}?${query}` : reply.view);
      }
    } catch (error) {
      setTurns((t) => [...t, { question, error: (error as Error).message }]);
    } finally {
      setBusy(false);
    }
  }

  function downloadReport(reply: Reply) {
    const { kind, format } = reply.download!;
    const query = new URLSearchParams({ ...reply.filters, format });
    apiDownload(`/api/v1/reports/${kind}?${query}`).catch((error) =>
      setTurns((t) => [...t, { question: "Download", error: (error as Error).message }]),
    );
  }

  if (!open)
    return (
      <button className="btn fixed right-4 bottom-4 z-20" onClick={() => setOpen(true)}>
        Ask the dashboard
      </button>
    );
  return (
    <aside aria-label="Navigator chat" className="fixed right-4 bottom-4 z-20 flex max-h-[70vh] w-80 flex-col rounded-lg border border-neutral-300 bg-white shadow-lg">
      <div className="flex justify-between border-b border-neutral-200 p-2 text-sm font-semibold">
        Navigator
        <button aria-label="Close chat" onClick={() => setOpen(false)}>✕</button>
      </div>
      <div className="flex-1 space-y-3 overflow-auto p-3 text-sm" aria-live="polite">
        {!turns.length && <p className="text-neutral-500">Try “Why did conversions fall last month?”</p>}
        {turns.map((turn, i) => (
          <div key={i}>
            <p className="font-medium">{turn.question}</p>
            <p>{turn.reply?.answer ?? turn.error}</p>
            {turn.reply?.download && (
              <button className="btn-light mt-1" onClick={() => downloadReport(turn.reply!)}>
                Download {turn.reply.download.kind} {turn.reply.download.format.toUpperCase()}
              </button>
            )}
            {turn.reply && turn.reply.evidence.length > 0 && (
              <p className="text-xs text-neutral-500">
                Evidence: {turn.reply.evidence.map((e) => `${e.record_count} ${e.source}`).join(", ")}
                {turn.reply.used_llm ? " · worded by Gemini" : ""}
              </p>
            )}
          </div>
        ))}
      </div>
      <form onSubmit={ask} className="flex gap-2 border-t border-neutral-200 p-2">
        <input aria-label="Your question" className="input min-w-0 flex-1" maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn" disabled={busy}>Send</button>
      </form>
    </aside>
  );
}
