"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, useEffect, useEffectEvent, useState } from "react";

import { apiDownload, apiPost } from "@/lib/api";
import { fromView, toView } from "@/lib/nav";

import { Icon } from "./icons";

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

  function submit(event: FormEvent) {
    event.preventDefault();
    const question = text.trim();
    if (!question) return;
    setText("");
    ask(question);
  }

  async function ask(question: string) {
    setBusy(true);
    try {
      const reply = await apiPost<Reply>("/api/v1/chat", {
        message: question,
        context: { view: toView(path), filters: Object.fromEntries(params.entries()) },
      });
      setTurns((t) => [...t, { question, reply }]);
      if (reply.view) {
        const query = new URLSearchParams(reply.filters).toString();
        const view = fromView(reply.view);
        router.push(query ? `${view}?${query}` : view);
      }
    } catch (error) {
      setTurns((t) => [...t, { question, error: (error as Error).message }]);
    } finally {
      setBusy(false);
    }
  }

  // questions typed into the command bar
  const onAsk = useEffectEvent((question: string) => {
    setOpen(true);
    ask(question);
  });
  useEffect(() => {
    const listen = (event: Event) => onAsk((event as CustomEvent<string>).detail);
    window.addEventListener("ask", listen);
    return () => window.removeEventListener("ask", listen);
  }, []);

  function downloadReport(reply: Reply) {
    const { kind, format } = reply.download!;
    const query = new URLSearchParams({ ...reply.filters, format });
    apiDownload(`/api/v1/reports/${kind}?${query}`).catch((error) =>
      setTurns((t) => [...t, { question: "Download", error: (error as Error).message }]),
    );
  }

  if (!open)
    return (
      <button className="btn fixed right-4 bottom-4 z-20 flex items-center gap-2 !rounded-full !py-2 !pr-4 !pl-2 shadow-lg hover:-translate-y-0.5" onClick={() => setOpen(true)}>
        <span className="rounded-full bg-white/20 p-1.5"><Icon name="bot" className="size-5" /></span>
        Ask the dashboard
      </button>
    );
  return (
    <aside aria-label="Navigator chat" className="fixed right-4 bottom-4 z-20 flex max-h-[70vh] w-80 flex-col rounded-lg border border-line bg-panel shadow-lg">
      <div className="flex items-center justify-between border-b border-line p-2 text-sm font-semibold">
        <span className="flex items-center gap-2">
          <span className="rounded-full bg-accent p-1 text-white"><Icon name="bot" /></span>
          Navigator
        </span>
        <button aria-label="Close chat" onClick={() => setOpen(false)}>✕</button>
      </div>
      <div className="flex-1 space-y-3 overflow-auto p-3 text-sm" aria-live="polite">
        {!turns.length && <p className="text-muted">Try “Why did conversions fall last month?”</p>}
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
              <p className="text-xs text-muted">
                Evidence: {turn.reply.evidence.map((e) => `${e.record_count} ${e.source}`).join(", ")}
                {turn.reply.used_llm ? " · worded by Gemini" : ""}
              </p>
            )}
          </div>
        ))}
      </div>
      <form onSubmit={submit} className="flex gap-2 border-t border-line p-2">
        <input aria-label="Your question" className="input min-w-0 flex-1" maxLength={500} value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn" disabled={busy}>Send</button>
      </form>
    </aside>
  );
}
