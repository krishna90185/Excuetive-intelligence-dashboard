"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { BASE_URL, tokens } from "@/lib/api";
import type { Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

import { Icon } from "./icons";

type Alert = { title: string; detail: string; severity: string };

/** Agent progress, only while the panel is open. */
function LiveAgents({ onFinished }: { onFinished: () => void }) {
  const [events, setEvents] = useState<string[]>([]);
  useEffect(() => {
    const socket = new WebSocket(`${BASE_URL.replace(/^http/, "ws")}/api/v1/ws`);
    socket.onopen = () => socket.send(tokens.access ?? "");
    socket.onmessage = (message) => {
      const event = JSON.parse(message.data);
      if (event.type === "agents_finished") onFinished();
      if (event.type === "agent") setEvents((all) => [`${event.agent} agent: ${event.status}`, ...all].slice(0, 6));
    };
    return () => socket.close();
  }, [onFinished]);
  return (
    <div>
      <h3 className="text-xs font-semibold text-muted uppercase">Agent progress</h3>
      <ul aria-live="polite">
        {events.map((event, i) => <li key={i}>{event}</li>)}
        {!events.length && <li className="text-muted">No agents running now.</li>}
      </ul>
    </div>
  );
}

export function Notifications({ areas }: { areas: string[] }) {
  const [open, setOpen] = useState(false);
  const overview = useApi<{ alerts: Alert[] }>("/api/v1/overview");
  const pending = useApi<{ items: Recommendation[] }>("/api/v1/recommendations?status=pending");
  const alerts = overview.data?.alerts ?? [];
  const waiting = pending.data?.items.length ?? 0;
  const count = alerts.length + waiting;
  const { reload: reloadAlerts } = overview;
  const { reload: reloadPending } = pending;

  useEffect(() => {
    if (!open) return;
    reloadAlerts();
    reloadPending();
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, reloadAlerts, reloadPending]);

  return (
    <div className="relative">
      <button className="btn-light relative !px-2" aria-expanded={open} aria-label={`Notifications (${count})`} onClick={() => setOpen(!open)}>
        <Icon name="bell" />
        {count > 0 && <span className="absolute -top-1.5 -right-1.5 rounded-full bg-accent px-1.5 text-xs text-white">{count}</span>}
      </button>
      {open && (
        <div role="dialog" aria-label="Notifications" className="fixed inset-x-3 top-16 z-30 max-h-[70vh] animate-rise space-y-3 overflow-auto rounded-xl border border-line bg-panel p-4 text-sm shadow-2xl sm:absolute sm:inset-x-auto sm:top-10 sm:right-0 sm:w-96">
          <div>
            <h3 className="text-xs font-semibold text-muted uppercase">Alerts</h3>
            <ul className="space-y-2">
              {alerts.map((a, i) => (
                <li key={i}>
                  <b>{a.title}</b>
                  <span className="block text-muted">{a.detail}</span>
                </li>
              ))}
              {!alerts.length && <li className="text-muted">No open alerts.</li>}
            </ul>
          </div>
          <Link className="block text-link underline" href="/recommendations" onClick={() => setOpen(false)}>
            {waiting} recommendations waiting for a decision
          </Link>
          {areas.includes("agents") && <LiveAgents onFinished={reloadPending} />}
        </div>
      )}
    </div>
  );
}
