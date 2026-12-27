"use client";

import Link from "next/link";

import type { Metric, Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

import { Card } from "./ui";

const RANK: Record<string, number> = { high: 0, medium: 1, low: 2 };

type Props = {
  kpis: Record<string, Metric>;
  labels: Record<string, string>;
  alerts: { title: string; detail: string; severity: string }[];
};

/** The headlines, built only from figures already on the overview. */
export function Briefing({ kpis, labels, alerts }: Props) {
  const pending = useApi<{ items: Recommendation[] }>("/api/v1/recommendations?status=pending");
  const changes = Object.entries(kpis)
    .filter(([, m]) => m.change_percent != null && m.change_percent !== 0)
    .sort(([, a], [, b]) => Math.abs(b.change_percent!) - Math.abs(a.change_percent!))
    .slice(0, 3);
  const attention = [...alerts].sort((a, b) => RANK[a.severity] - RANK[b.severity]).slice(0, 3);
  const waiting = pending.data?.items.length;

  return (
    <Card title="Daily briefing" label="Daily briefing">
      <div className="grid gap-4 text-sm md:grid-cols-3">
        <div>
          <h3 className="mb-1 text-xs font-semibold text-muted uppercase">What changed</h3>
          <ul className="space-y-1">
            {changes.map(([key, m]) => (
              <li key={key}>
                {labels[key]} {m.change_percent! > 0 ? "up" : "down"} <b>{Math.abs(m.change_percent!)}%</b> on the previous period
              </li>
            ))}
            {!changes.length && <li className="text-muted">No comparison for this period.</li>}
          </ul>
        </div>
        <div>
          <h3 className="mb-1 text-xs font-semibold text-muted uppercase">Needs attention</h3>
          <ul className="space-y-1">
            {attention.map((a, i) => <li key={i}>{a.title}</li>)}
            {!attention.length && <li className="text-muted">No open alerts.</li>}
          </ul>
        </div>
        <div>
          <h3 className="mb-1 text-xs font-semibold text-muted uppercase">Your decisions</h3>
          {waiting != null && (
            <Link className="text-link underline" href="/recommendations">
              {waiting} waiting for a decision
            </Link>
          )}
        </div>
      </div>
    </Card>
  );
}
