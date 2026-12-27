"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Greeting } from "@/components/greeting";
import { Briefing } from "@/components/briefing";
import { Bars, Lines } from "@/components/charts";
import { LABELS, RoleDashboard } from "@/components/role-dashboard";
import { useFilters, useUser } from "@/components/shell";
import { Card, Kpi, Kpis, Status, Table } from "@/components/ui";
import { inr, month, num, pct } from "@/lib/format";
import type { Metric } from "@/lib/types";
import { useApi } from "@/lib/use-api";

type Overview = {
  departments: { department: string; headcount: number; on_time_rate: number | null; spend?: number }[];
  kpis: Record<string, Metric>;
  open_alerts: number;
  alerts: { title: string; detail: string; severity: string }[];
  trend: { month: string; revenue?: number; spend?: number }[];
  regions: { code: string; name: string; closed: number; won: number; conversion_rate: number | null }[];
  recommendations: { id: number; title: string; category: string; priority: string }[];
};

export default function OverviewPage() {
  return useUser().role === "md" ? <ExecutiveOverview /> : <RoleDashboard />;
}

function ExecutiveOverview() {
  const user = useUser();
  const { query, from, to, set } = useFilters();
  const router = useRouter();
  const [compare, setCompare] = useState(false);
  const [months, setMonths] = useState(12);
  const regionScreen = user.areas.includes("sales") ? "/sales" : "/regions";
  const openRegion = (code: string) => {
    const next = new URLSearchParams({ region: code, ...(from && { from }), ...(to && { to }) });
    router.push(`${regionScreen}?${next}`);
  };
  const { data, error, loading } = useApi<Overview>(`/api/v1/overview${query}`);
  const forecast = useApi<{
    actual: { month: string; value: number }[];
    forecast: { month: string; value: number; low: number; high: number }[];
    backtest: { mean_absolute_percent_error: number };
    limitations: string[];
  }>(user.areas.some((a) => a === "finance" || a === "sales") ? "/api/v1/forecasts/sales" : null);

  const series = forecast.data && [
    ...forecast.data.actual.slice(-12).map((p) => ({ month: month(p.month), actual: p.value })),
    ...forecast.data.forecast.map((p) => ({ month: month(p.month), estimate: p.value })),
  ];
  const shown = data?.trend.slice(-months) ?? [];
  const trend = data && shown.map((t) => ({ ...t, month: month(t.month) }));
  const openMonth = (index: number) => {
    const start = shown[index].month.slice(0, 7);
    const [year, m] = start.split("-").map(Number);
    const end = `${start}-${new Date(year, m, 0).getDate()}`;
    set({ from: `${start}-01`, to: end > "2026-12-26" ? "2026-12-26" : end });
  };

  return (
    <>
      <Greeting />
      <h1 className="text-xl font-semibold">Executive overview</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Briefing kpis={data.kpis} labels={LABELS} alerts={data.alerts} />
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
            Compare with previous period
          </label>
          <Kpis>
            {Object.entries(data.kpis).map(([key, metric]) => (
              <Kpi key={key} label={LABELS[key]} metric={metric} compare={compare} />
            ))}
            <Kpi label="Open alerts" value={num(data.open_alerts)} />
          </Kpis>
          <div className="grid gap-4 lg:grid-cols-2">
            {trend?.some((t) => t.revenue != null) && (
              <Card title="Monthly revenue and spend (INR, actual; the latest month is part-complete)">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  {[3, 6, 12].map((n) => (
                    <button key={n} className="chip" aria-pressed={months === n} onClick={() => setMonths(n)}>{n} months</button>
                  ))}
                  <span className="text-xs text-muted">Select a month in the chart to view it.</span>
                </div>
                <Lines data={trend} x="month" onSelect={openMonth} series={[{ key: "revenue", label: "Revenue" }, ...(trend.some((t) => t.spend != null) ? [{ key: "spend", label: "Spend" }] : [])]} />
              </Card>
            )}
            {series && forecast.data && (
              <Card title="Sales revenue: actual and six-month estimate (INR)">
                <Lines data={series} x="month" series={[{ key: "actual", label: "Actual" }, { key: "estimate", label: "Estimate", dashed: true, colour: 0 }]} />
                <p className="text-xs text-muted">
                  Estimate. Average error on held-back months: {forecast.data.backtest.mean_absolute_percent_error}%. {forecast.data.limitations[0]}.
                </p>
              </Card>
            )}
            <Card title="Departments">
              <Table rows={data.departments} columns={[
                { label: "Department", show: (d) => d.department },
                { label: "People", numeric: true, show: (d) => num(d.headcount) },
                { label: "Tasks on time", numeric: true, show: (d) => pct(d.on_time_rate) },
                ...(data.departments.some((d) => d.spend != null) ? [{ label: "Spend (whole months)", numeric: true, show: (d: Overview["departments"][number]) => inr(d.spend) }] : []),
              ]} />
            </Card>
            <Card title="Alerts">
              <ul className="space-y-2 text-sm">
                {data.alerts.map((a, i) => (
                  <li key={i}>
                    <span className="mr-2 rounded border border-line px-1 text-xs uppercase">{a.severity}</span>
                    <b>{a.title}.</b> {a.detail}
                  </li>
                ))}
                {!data.alerts.length && <li className="text-muted">No open alerts.</li>}
              </ul>
            </Card>
            <Card title="Recommendations waiting for a decision">
              <ul className="space-y-1 text-sm">
                {data.recommendations.map((r) => (
                  <li key={r.id}>
                    <Link className="text-link underline" href="/recommendations">{r.title}</Link>{" "}
                    <span className="text-muted">({r.priority})</span>
                  </li>
                ))}
                {!data.recommendations.length && <li className="text-muted">None. The MD can run the agents from the Agents screen.</li>}
              </ul>
            </Card>
            {data.regions.length > 0 && (
              <>
                <Card title="Conversion rate by region (%)">
                  <p className="text-xs text-muted">Select a bar to open that region.</p>
                  <Bars data={data.regions.map((r) => ({ ...r, name: r.name.replace(" India", "").replace("United ", "U. ") }))} x="name" series={[{ key: "conversion_rate", label: "Conversion rate" }]} onSelect={(i) => openRegion(data.regions[i].code)} />
                </Card>
                <Card title="Leads closed by region">
                  <Table rows={data.regions} onSelect={(r) => openRegion(r.code)} columns={[
                    { label: "Region", show: (r) => r.name },
                    { label: "Closed", numeric: true, show: (r) => num(r.closed) },
                    { label: "Won", numeric: true, show: (r) => num(r.won) },
                    { label: "Rate", numeric: true, show: (r) => pct(r.conversion_rate) },
                  ]} />
                </Card>
              </>
            )}
          </div>
        </>
      )}
    </>
  );
}
