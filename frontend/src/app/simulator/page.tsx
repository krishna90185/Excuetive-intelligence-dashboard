"use client";

import { type FormEvent, useState } from "react";

import { Bars } from "@/components/charts";
import { Card, Status, Table } from "@/components/ui";
import { type ApiError, apiPost } from "@/lib/api";
import { inr, num } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Result = { leads: number; wins: number; revenue: number };
type Scenario = {
  channel_name: string;
  current_monthly_budget: number;
  proposed_monthly_budget: number;
  baseline: Result;
  scenario: Result & { leads_range: [number, number]; revenue_range: [number, number] };
  difference: Result;
  assumptions: string[];
  limitations: string[];
  warnings: string[];
};

export default function SimulatorPage() {
  const channels = useApi<{ items: { code: string; name: string }[] }>("/api/v1/simulator/channels");
  const [result, setResult] = useState<Scenario | null>(null);
  const [error, setError] = useState<ApiError>();
  const [budget, setBudget] = useState("");
  const [asked, setAsked] = useState("");
  const [pinned, setPinned] = useState<{ name: string; result: Scenario } | null>(null);

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const region = String(form.get("region")) || "All regions";
    setError(undefined);
    try {
      const next = await apiPost<Scenario>("/api/v1/simulator", {
        channel: form.get("channel"),
        region: form.get("region") || null,
        proposed_monthly_budget: budget === "" ? null : Number(budget),
      });
      setResult(next);
      setAsked(`${next.channel_name}, ${region}`);
    } catch (failure) {
      setResult(null);
      setError(failure as ApiError);
    }
  }

  return (
    <>
      <h1 className="text-xl font-semibold">What-if simulator</h1>
      <Status loading={channels.loading} error={channels.error ?? error} />
      <Card>
        <form onSubmit={run} className="flex flex-wrap items-end gap-3 text-sm">
          <label>
            Channel
            <select name="channel" className="input ml-2">
              {channels.data?.items.map((c) => <option key={c.code} value={c.code}>{c.name}</option>)}
            </select>
          </label>
          <label>
            Region
            <select name="region" className="input ml-2">
              <option value="">All regions</option>
              {["NORTH", "SOUTH", "EAST", "WEST", "AE", "SG", "GB"].map((r) => <option key={r}>{r}</option>)}
            </select>
          </label>
          <label>
            Proposed monthly budget (INR)
            <input name="budget" type="number" min="0" step="1000" className="input ml-2 w-40" placeholder="current" value={budget} onChange={(e) => setBudget(e.target.value)} />
          </label>
          <button className="btn" disabled={!channels.data}>Estimate</button>
          <input type="range" aria-label="Budget slider" className="w-full accent-accent" min="0" max={Math.max(20_000_000, Number(budget))} step="100000" value={Number(budget)} onChange={(e) => setBudget(e.target.value)} />
        </form>
      </Card>
      {result && (
        <>
          <p className="text-sm">
            Current budget <b>{inr(result.current_monthly_budget)}</b> · Proposed <b>{inr(result.proposed_monthly_budget)}</b> a month. All figures below are <b>estimates</b>, not actuals.
          </p>
          {result.warnings.map((w) => <p key={w} role="alert" className="rounded-md border border-warn bg-warn-soft p-2 text-sm">{w}</p>)}
          <button className="btn-light" onClick={() => setPinned({ name: asked, result })}>Pin for comparison</button>
          {pinned && pinned.result !== result && (
            <Card>
              <h2 className="mb-1 text-sm font-semibold">Scenario comparison</h2>
              <p className="mb-2 text-xs text-muted">Pinned: {pinned.name}. Current: {asked}. Monthly estimates.</p>
              <Table rows={[
                { label: "Budget", a: pinned.result.proposed_monthly_budget, b: result.proposed_monthly_budget, show: inr },
                { label: "Leads", a: pinned.result.scenario.leads, b: result.scenario.leads, show: num },
                { label: "Wins", a: pinned.result.scenario.wins, b: result.scenario.wins, show: num },
                { label: "Revenue", a: pinned.result.scenario.revenue, b: result.scenario.revenue, show: inr },
              ]} columns={[
                { label: "Measure", show: (r) => r.label },
                { label: "Pinned", numeric: true, show: (r) => r.show(r.a) },
                { label: "Current", numeric: true, show: (r) => r.show(r.b) },
                { label: "Difference", numeric: true, show: (r) => r.show(Math.round((r.b - r.a) * 100) / 100) },
              ]} />
            </Card>
          )}
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Monthly leads and wins">
              <Bars data={[{ name: "Leads", baseline: result.baseline.leads, scenario: result.scenario.leads }, { name: "Wins", baseline: result.baseline.wins, scenario: result.scenario.wins }]} x="name" series={[{ key: "baseline", label: "Baseline" }, { key: "scenario", label: "Scenario" }]} />
            </Card>
            <Card title="Baseline, scenario and difference">
              <Table rows={[
                { label: "Leads", a: num(result.baseline.leads), b: num(result.scenario.leads), d: num(result.difference.leads) },
                { label: "Wins", a: num(result.baseline.wins), b: num(result.scenario.wins), d: num(result.difference.wins) },
                { label: "Revenue", a: inr(result.baseline.revenue), b: inr(result.scenario.revenue), d: inr(result.difference.revenue) },
              ]} columns={[
                { label: "Measure", show: (r) => r.label },
                { label: "Baseline", numeric: true, show: (r) => r.a },
                { label: "Scenario", numeric: true, show: (r) => r.b },
                { label: "Difference", numeric: true, show: (r) => r.d },
              ]} />
              <p className="mt-2 text-xs text-muted">Likely range: {num(result.scenario.leads_range[0])}–{num(result.scenario.leads_range[1])} leads, {inr(result.scenario.revenue_range[0])}–{inr(result.scenario.revenue_range[1])}.</p>
            </Card>
          </div>
          <Card title="Assumptions and limitations">
            <ul className="list-disc pl-5 text-sm">
              {[...result.assumptions, ...result.limitations].map((a) => <li key={a}>{a}</li>)}
            </ul>
          </Card>
        </>
      )}
    </>
  );
}
