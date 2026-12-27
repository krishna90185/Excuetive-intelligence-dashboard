"use client";

import { useEffect, useState } from "react";

import { useUser } from "@/components/shell";
import { Card, Status, Table } from "@/components/ui";
import { apiPost, BASE_URL, tokens } from "@/lib/api";
import { words } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Finding = { title: string; detail: string; confidence: number | null; evidence: { source: string; record_count: number }[]; limitations: string[] };
type Agent = { agent: string; status: string; started_at?: string; finished_at?: string | null; error?: string | null; confidence?: number | null; llm_cost?: number | null; findings: Finding[] | null };
type Run = { run_id: number; agent: string; status: string; started_at: string; error: string | null };

export default function AgentsPage() {
  const user = useUser();
  const { data, error, loading, reload } = useApi<{ items: Agent[]; llm_available: boolean }>("/api/v1/agents");
  const runs = useApi<{ items: Run[] }>("/api/v1/agents/runs?limit=30");
  const [live, setLive] = useState("connecting");
  const [problem, setProblem] = useState("");
  const reloadRuns = runs.reload;

  useEffect(() => {
    const socket = new WebSocket(`${BASE_URL.replace(/^http/, "ws")}/api/v1/ws`);
    socket.onopen = () => socket.send(tokens.access ?? "");
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);
      if (message.type === "ready") setLive("on");
      else {
        reload();
        reloadRuns();
      }
    };
    socket.onclose = () => setLive("off");
    return () => socket.close();
  }, [reload, reloadRuns]);

  async function run() {
    setProblem("");
    try {
      await apiPost("/api/v1/agents/run");
    } catch (failure) {
      setProblem((failure as Error).message);
    }
    setTimeout(reload, 1000);
  }

  return (
    <>
      <h1 className="text-xl font-semibold">Agent monitor</h1>
      <p className="text-sm text-muted">
        Live updates: {live}. Gemini: {data?.llm_available ? "configured" : "not configured, so explanations are rule-based"}.
      </p>
      {user.role === "md" && <button className="btn" onClick={run}>Run all agents</button>}
      {problem && <p role="alert" className="text-sm text-danger">{problem}</p>}
      <Status loading={loading} error={error} />
      {data?.items.map((a) => (
        <Card key={a.agent} title={`${a.agent[0].toUpperCase()}${a.agent.slice(1)} agent`}>
          <p className="text-sm">
            Status: <b>{a.status}</b>
            {a.started_at && ` · started ${new Date(a.started_at).toLocaleString("en-GB")}`}
            {a.finished_at && ` · finished ${new Date(a.finished_at).toLocaleString("en-GB")}`}
            {` · confidence ${a.confidence == null ? "not rated" : `${Math.round(a.confidence * 100)}%`}`}
            {` · LLM cost ${a.llm_cost == null ? "not available" : a.llm_cost}`}
          </p>
          {a.error && <p role="alert" className="text-sm text-danger">{a.error}</p>}
          {a.findings ? (
            <details className="mt-2 text-sm">
              <summary className="cursor-pointer">{a.findings.length} findings</summary>
              <ul className="mt-2 space-y-2">
                {a.findings.map((f) => (
                  <li key={f.title}>
                    <b>{f.title}.</b> <span className="whitespace-pre-line">{f.detail}</span>
                    <span className="block text-xs text-muted">
                      {f.evidence.map((e) => `${e.record_count} ${words(e.source)}`).join(", ")} {f.limitations.join("; ")}
                    </span>
                  </li>
                ))}
              </ul>
            </details>
          ) : (
            a.status !== "never run" && <p className="text-sm text-muted">Your role cannot read this agent’s output.</p>
          )}
        </Card>
      ))}
      {runs.data && (
        <Card title="Run history">
          <Table rows={runs.data.items} empty="No runs yet." columns={[
            { label: "Run", show: (r) => r.run_id },
            { label: "Agent", show: (r) => r.agent },
            { label: "Status", show: (r) => r.status },
            { label: "Started", show: (r) => new Date(r.started_at).toLocaleString("en-GB"), value: (r) => r.started_at },
            { label: "Error", show: (r) => r.error ?? "" },
          ]} />
        </Card>
      )}
    </>
  );
}
