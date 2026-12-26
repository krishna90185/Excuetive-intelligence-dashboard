"use client";

import { Bars, Lines } from "@/components/charts";
import { Proposals } from "@/components/proposals";
import { useFilters } from "@/components/shell";
import { Card, Kpi, Kpis, Status, Table } from "@/components/ui";
import { inr, month, num, words } from "@/lib/format";
import type { Metric } from "@/lib/types";
import { useApi } from "@/lib/use-api";

type Amount = { category: string; amount: number };
type Summary = {
  kpis: { income: number; total_spend: Metric; cash_position: Metric; outstanding_payments: { count: number; amount: number } };
  income: Amount[];
  expenses: Amount[];
  budget_variance: { department: string; category: string; budget: number; actual: number; variance: number; variance_percent: number | null }[];
  unusual_spending: { month: string; category: string; amount: number; baseline: number; explanation: string }[];
};
type Forecast = { actual: { month: string; value: number }[]; forecast: { month: string; value: number }[]; backtest: { mean_absolute_percent_error: number }; limitations: string[] };

export default function FinancePage() {
  const { query } = useFilters();
  const { data, error, loading } = useApi<Summary>(`/api/v1/finance/summary${query}`);
  const cash = useApi<Forecast>("/api/v1/forecasts/cash");
  const series = cash.data && [
    ...cash.data.actual.slice(-12).map((p) => ({ month: month(p.month), actual: p.value })),
    ...cash.data.forecast.map((p) => ({ month: month(p.month), estimate: p.value })),
  ];

  return (
    <>
      <h1 className="text-xl font-semibold">Finance</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Kpis>
            <Kpi label="Income" value={inr(data.kpis.income)} />
            <Kpi label="Total spend" metric={data.kpis.total_spend} />
            <Kpi label="Cash position" metric={data.kpis.cash_position} />
            <Kpi label="Unpaid bills" value={`${num(data.kpis.outstanding_payments.count)} · ${inr(data.kpis.outstanding_payments.amount)}`} />
          </Kpis>
          <Card title="Unusual spending">
            <ul className="space-y-1 text-sm">
              {data.unusual_spending.map((u) => (
                <li key={u.category + u.month}>
                  <b>{month(u.month)}, {u.category}:</b> {inr(u.amount)} against a usual {inr(u.baseline)}. {u.explanation}.
                </li>
              ))}
              {!data.unusual_spending.length && <li className="text-neutral-500">None in this period.</li>}
            </ul>
          </Card>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Expenses by category (INR)">
              <Bars data={data.expenses} x="category" series={[{ key: "amount", label: "Spend" }]} />
            </Card>
            <Card title="Income by category">
              <Table rows={data.income} columns={[{ label: "Category", show: (i) => words(i.category) }, { label: "Amount", numeric: true, show: (i) => inr(i.amount) }]} />
            </Card>
          </div>
          {series && cash.data && (
            <Card title="Net cash flow: actual and six-month estimate (INR)">
              <Lines data={series} x="month" series={[{ key: "actual", label: "Actual" }, { key: "estimate", label: "Estimate", dashed: true, colour: 0 }]} />
              <p className="text-xs text-neutral-500">Estimate. Average error on held-back months: {cash.data.backtest.mean_absolute_percent_error}%. {cash.data.limitations[0]}.</p>
            </Card>
          )}
          <Proposals title="Affordability checks on costed proposals" categories={["hiring", "marketing_budget", "publicity_funding"]} />
          <Card title="Budget against actual (whole months)">
            <Table rows={data.budget_variance} columns={[
              { label: "Department", show: (v) => v.department },
              { label: "Category", show: (v) => v.category },
              { label: "Budget", numeric: true, show: (v) => inr(v.budget) },
              { label: "Actual", numeric: true, show: (v) => inr(v.actual) },
              { label: "Variance", numeric: true, show: (v) => `${inr(v.variance)}${v.variance > 0 ? " over" : ""}` },
            ]} />
          </Card>
        </>
      )}
    </>
  );
}
