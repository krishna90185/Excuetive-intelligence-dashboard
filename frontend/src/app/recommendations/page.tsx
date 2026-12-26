"use client";

import { useState } from "react";

import { Card, Status } from "@/components/ui";
import { apiPost } from "@/lib/api";
import { inr, num, words } from "@/lib/format";
import type { Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

function List({ title, items }: { title: string; items?: string[] }) {
  if (!items?.length) return null;
  return (
    <div>
      <p className="font-medium">{title}</p>
      <ul className="list-disc pl-5">{items.map((i) => <li key={i}>{i}</li>)}</ul>
    </div>
  );
}

export default function RecommendationsPage() {
  const [status, setStatus] = useState("pending");
  const [problem, setProblem] = useState("");
  const { data, error, loading, reload } = useApi<{ items: Recommendation[] }>(
    `/api/v1/recommendations${status ? `?status=${status}` : ""}`,
  );

  async function decide(id: number, decision: string) {
    const note = (document.getElementById(`note-${id}`) as HTMLInputElement | null)?.value || null;
    setProblem("");
    try {
      await apiPost(`/api/v1/recommendations/${id}/decision`, { decision, note });
    } catch (failure) {
      setProblem((failure as Error).message);
    }
    reload();
  }

  return (
    <>
      <h1 className="text-xl font-semibold">Recommendations and approvals</h1>
      <label className="text-sm">
        Status{" "}
        <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="pending">Pending</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="deferred">Deferred</option>
          <option value="">All</option>
        </select>
      </label>
      <Status loading={loading} error={error} />
      {problem && <p role="alert" className="text-sm text-red-700">{problem}</p>}
      {data && !data.items.length && <p className="text-sm text-neutral-500">Nothing here.</p>}
      {data?.items.map((r) => (
        <Card key={r.id}>
          <article className="space-y-2 text-sm">
            <h2 className="text-base font-semibold">{r.title}</h2>
            <p className="text-xs text-neutral-500">
              {words(r.category)} · priority {r.priority} · status <b>{r.status}</b> · confidence {r.confidence == null ? "not rated" : `${Math.round(r.confidence * 100)}% (data coverage)`}
            </p>
            <p>{r.description}</p>
            {r.expected_impact && <p><b>Expected impact:</b> {r.expected_impact}</p>}
            {r.monthly_cost != null && (
              <p>
                <b>Monthly cost:</b> {inr(r.monthly_cost)}
                {r.finance_challenge && ` · Finance check: ${r.finance_challenge.affordable ? "affordable" : "NOT affordable"}`}
              </p>
            )}
            <ul className="flex flex-wrap gap-2">
              {r.supporting_metrics.map((m) => (
                <li key={m.name} className="rounded border border-neutral-200 px-2 py-0.5">{m.name}: <b>{num(m.value)}</b> {m.unit}</li>
              ))}
            </ul>
            <List title="Strengths" items={r.review?.strengths} />
            <List title="Gaps" items={r.review?.gaps} />
            <List title="Next actions" items={r.review?.next_actions} />
            <details>
              <summary className="cursor-pointer">Evidence, assumptions and limitations</summary>
              <p>{r.evidence.map((e) => `${e.record_count} ${words(e.source)} records (IDs ${e.record_ids.slice(0, 10).join(", ")}${e.record_count > 10 ? "…" : ""})`).join("; ") || "No records attached."}</p>
              <List title="Assumptions" items={r.assumptions} />
              <List title="Limitations" items={r.limitations} />
            </details>
            {r.outcome && (
              <p className="rounded bg-neutral-50 p-2">
                <b>Predicted against actual</b> ({r.outcome.metric}): before {num(r.outcome.baseline)}, predicted {num(r.outcome.predicted)}, actual {num(r.outcome.actual)}.
              </p>
            )}
            {r.status === "approved" && !r.outcome && (
              <p className="text-neutral-500">
                {r.tracked ? "Outcome: awaiting a full month of data after approval." : "Outcome: this proposal has no measure to compare."}
              </p>
            )}
            {r.decisions.map((d) => (
              <p key={d.at} className="text-xs text-neutral-500">{d.decision} by {d.by} on {d.at.slice(0, 10)}{d.note ? `: ${d.note}` : ""}</p>
            ))}
            {r.can_decide && (
              <div className="flex flex-wrap gap-2">
                <input id={`note-${r.id}`} aria-label={`Note for ${r.title}`} placeholder="Note (optional)" className="input flex-1" maxLength={1000} />
                <button className="btn" onClick={() => decide(r.id, "approved")}>Approve</button>
                <button className="btn-light" onClick={() => decide(r.id, "rejected")}>Reject</button>
                <button className="btn-light" onClick={() => decide(r.id, "deferred")}>Defer</button>
              </div>
            )}
          </article>
        </Card>
      ))}
    </>
  );
}
