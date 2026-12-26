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

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const budget = String(form.get("budget"));
    setError(undefined);
    try {
      setResult(await apiPost<Scenario>("/api/v1/simulator", {
        channel: form.get("channel"),
        region: form.get("region") || null,
        proposed_monthly_budget: budget === "" ? null : Number(budget),
      }));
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
            <input name="budget" type="number" min="0" step="1000" className="input ml-2 w-40" placeholder="current" />
          </label>
          <button className="btn">Estimate</button>
        </form>
      </Card>
      {result && (
        <>
          <p className="text-sm">
            Current budget <b>{inr(result.current_monthly_budget)}</b> · Proposed <b>{inr(result.proposed_monthly_budget)}</b> a month. All figures below are <b>estimates</b>, not actuals.
          </p>
          {result.warnings.map((w) => <p key={w} role="alert" className="rounded-md border border-amber-400 bg-amber-50 p-2 text-sm">{w}</p>)}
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
              <p className="mt-2 text-xs text-neutral-500">Likely range: {num(result.scenario.leads_range[0])}–{num(result.scenario.leads_range[1])} leads, {inr(result.scenario.revenue_range[0])}–{inr(result.scenario.revenue_range[1])}.</p>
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
