"use client";

import Link from "next/link";

import { Bars, Lines } from "@/components/charts";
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
  regions: { name: string; closed: number; won: number; conversion_rate: number | null }[];
  recommendations: { id: number; title: string; category: string; priority: string }[];
};

const LABELS: Record<string, string> = {
  revenue: "Revenue",
  total_spend: "Total spend",
  active_employees: "Active employees",
  calls_made: "Calls made",
  conversion_rate: "Conversion rate",
};

export default function OverviewPage() {
  const user = useUser();
  const { query } = useFilters();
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
  const trend = data?.trend.map((t) => ({ ...t, month: month(t.month) }));

  return (
    <>
      <h1 className="text-xl font-semibold">Executive overview</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Kpis>
            {Object.entries(data.kpis).map(([key, metric]) => (
              <Kpi key={key} label={LABELS[key]} metric={metric} />
            ))}
            <Kpi label="Open alerts" value={num(data.open_alerts)} />
          </Kpis>
          <div className="grid gap-4 lg:grid-cols-2">
            {trend?.some((t) => t.revenue != null) && (
              <Card title="Monthly revenue and spend (INR, actual; the latest month is part-complete)">
                <Lines data={trend} x="month" series={[{ key: "revenue", label: "Revenue" }, ...(trend.some((t) => t.spend != null) ? [{ key: "spend", label: "Spend" }] : [])]} />
              </Card>
            )}
            {series && forecast.data && (
              <Card title="Sales revenue: actual and six-month estimate (INR)">
                <Lines data={series} x="month" series={[{ key: "actual", label: "Actual" }, { key: "estimate", label: "Estimate", dashed: true, colour: 0 }]} />
                <p className="text-xs text-neutral-500">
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
                    <span className="mr-2 rounded border border-neutral-300 px-1 text-xs uppercase">{a.severity}</span>
                    <b>{a.title}.</b> {a.detail}
                  </li>
                ))}
                {!data.alerts.length && <li className="text-neutral-500">No open alerts.</li>}
              </ul>
            </Card>
            <Card title="Recommendations waiting for a decision">
              <ul className="space-y-1 text-sm">
                {data.recommendations.map((r) => (
                  <li key={r.id}>
                    <Link className="text-blue-700 underline" href="/recommendations">{r.title}</Link>{" "}
                    <span className="text-neutral-500">({r.priority})</span>
                  </li>
                ))}
                {!data.recommendations.length && <li className="text-neutral-500">None. The MD can run the agents from the Agents screen.</li>}
              </ul>
            </Card>
            {data.regions.length > 0 && (
              <>
                <Card title="Conversion rate by region (%)">
                  <Bars data={data.regions.map((r) => ({ ...r, name: r.name.replace(" India", "").replace("United ", "U. ") }))} x="name" series={[{ key: "conversion_rate", label: "Conversion rate" }]} />
                </Card>
                <Card title="Leads closed by region">
                  <Table rows={data.regions} columns={[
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
