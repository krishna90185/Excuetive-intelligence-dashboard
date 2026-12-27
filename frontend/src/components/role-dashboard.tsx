"use client";

import Link from "next/link";
import type { ReactNode } from "react";

import { inr, month, num, pct, words } from "@/lib/format";
import type { Metric } from "@/lib/types";
import { useApi } from "@/lib/use-api";

import { Briefing } from "./briefing";
import { Bars, Lines } from "./charts";
import { Greeting } from "./greeting";
import { Icon } from "./icons";
import { Proposals } from "./proposals";
import { useFilters, useUser } from "./shell";
import { Card, Kpi, Kpis, Status, Table } from "./ui";

export const LABELS: Record<string, string> = {
  revenue: "Revenue",
  total_spend: "Total spend",
  active_employees: "Active employees",
  calls_made: "Calls made",
  conversion_rate: "Conversion rate",
};

const short = (region: string) => region.replace(" India", "").replace("United ", "U. ");

/** Loading, refusal, or the figures. */
function Load<T>({ path, children }: { path: string; children: (data: T) => ReactNode }) {
  const { data, error, loading } = useApi<T>(path);
  return (
    <>
      <Status loading={loading} error={error} />
      {data && children(data)}
    </>
  );
}

const Pair = ({ children }: { children: ReactNode }) => <div className="grid gap-4 lg:grid-cols-2">{children}</div>;

type Finance = {
  kpis: { income: number; total_spend: Metric; cash_position: Metric; outstanding_payments: { count: number; amount: number } };
  budget_variance: { department: string; category: string; budget: number; actual: number; variance: number }[];
};
type Cash = { actual: { month: string; value: number }[]; forecast: { month: string; value: number }[] };

function CashFlow() {
  return (
    <Load<Cash> path="/api/v1/forecasts/cash">
      {(cash) => (
        <Card title="Net cash flow: actual and six-month estimate (INR)">
          <Lines
            data={[...cash.actual.slice(-12).map((p) => ({ month: month(p.month), actual: p.value })), ...cash.forecast.map((p) => ({ month: month(p.month), estimate: p.value }))]}
            x="month"
            series={[{ key: "actual", label: "Actual" }, { key: "estimate", label: "Estimate", dashed: true, colour: 0 }]}
          />
        </Card>
      )}
    </Load>
  );
}

function FinanceView({ query }: { query: string }) {
  return (
    <Load<Finance> path={`/api/v1/finance/summary${query}`}>
      {(d) => {
        const over = d.budget_variance.filter((v) => v.variance > 0);
        return (
          <>
            <Kpis>
              <Kpi label="Income" value={inr(d.kpis.income)} />
              <Kpi label="Total spend" metric={d.kpis.total_spend} />
              <Kpi label="Cash position" metric={d.kpis.cash_position} />
              <Kpi label="Unpaid bills" value={`${num(d.kpis.outstanding_payments.count)} · ${inr(d.kpis.outstanding_payments.amount)}`} />
            </Kpis>
            <Pair>
              <CashFlow />
              <Card title="Lines over budget">
                <Table name="over-budget" rows={over} empty="Nothing is over budget in this period." columns={[
                  { label: "Department", show: (v) => v.department },
                  { label: "Category", show: (v) => words(v.category) },
                  { label: "Over by", numeric: true, show: (v) => inr(v.variance) },
                ]} />
              </Card>
            </Pair>
            <Proposals title="Affordability checks on costed proposals" categories={["hiring", "marketing_budget", "publicity_funding"]} />
          </>
        );
      }}
    </Load>
  );
}

type Sales = {
  kpis: Record<string, Metric>;
  funnel: { stage: string; count: number }[];
  teams: { name: string; people: number; calls: number; won: number; conversion_rate: number | null; revenue: number }[];
  loss_reasons: { reason: string; count: number }[];
};

function SalesView({ query, lead }: { query: string; lead: boolean }) {
  return (
    <Load<Sales> path={`/api/v1/sales/summary${query}`}>
      {(d) => (
        <>
          <Kpis>
            <Kpi label="Calls made" metric={d.kpis.calls_made} />
            <Kpi label="Calls per person" metric={d.kpis.calls_per_person} />
            <Kpi label="Conversion rate" metric={d.kpis.conversion_rate} />
            <Kpi label="Revenue" metric={d.kpis.revenue} />
          </Kpis>
          <Pair>
            <Card title="Funnel: leads created in the period">
              <Bars data={d.funnel} x="stage" series={[{ key: "count", label: "Leads" }]} />
            </Card>
            <Card title="Why leads were lost">
              <Table name="loss-reasons" rows={d.loss_reasons} columns={[{ label: "Reason", show: (r) => words(r.reason) }, { label: "Leads", numeric: true, show: (r) => num(r.count) }]} />
            </Card>
          </Pair>
          {lead && (
            <>
              <Card title="Team leaderboard">
                <Table name="teams" rows={[...d.teams].sort((a, b) => b.revenue - a.revenue)} columns={[
                  { label: "Team", show: (t) => t.name },
                  { label: "People", numeric: true, show: (t) => num(t.people) },
                  { label: "Calls", numeric: true, show: (t) => num(t.calls) },
                  { label: "Won", numeric: true, show: (t) => num(t.won) },
                  { label: "Conversion", numeric: true, show: (t) => pct(t.conversion_rate) },
                  { label: "Revenue", numeric: true, show: (t) => inr(t.revenue) },
                ]} />
              </Card>
              <Proposals title="Reviews and training waiting for you" categories={["sales_review", "training"]} />
            </>
          )}
        </>
      )}
    </Load>
  );
}

type Marketing = {
  money?: { budget: number; spent: number; paid: number; unpaid: number };
  channels: { channel_name: string; revenue: number; leads: number }[];
};

function MarketingView({ query }: { query: string }) {
  return (
    <Load<Marketing> path={`/api/v1/marketing/summary${query}`}>
      {(d) => (
        <>
          {d.money && (
            <Kpis>
              <Kpi label="Budget (whole months)" value={inr(d.money.budget)} />
              <Kpi label="Spent" value={inr(d.money.spent)} />
              <Kpi label="Not yet paid" value={inr(d.money.unpaid)} />
            </Kpis>
          )}
          <Card title="Revenue by channel (INR)">
            <Bars data={d.channels} x="channel_name" series={[{ key: "revenue", label: "Revenue" }]} />
          </Card>
        </>
      )}
    </Load>
  );
}

function Reach() {
  return (
    <Load<{ reach: { region_name: string; reach: number; target_reach: number }[] }> path="/api/v1/publicity/summary">
      {(d) => (
        <Card title="Brand reach against target">
          <Bars data={d.reach.map((r) => ({ ...r, region_name: short(r.region_name) }))} x="region_name" series={[{ key: "reach", label: "Reach" }, { key: "target_reach", label: "Target" }]} />
        </Card>
      )}
    </Load>
  );
}

type Workforce = {
  kpis: { headcount: number; attendance_rate: number | null; on_time_rate: number | null; open_tasks: number };
  groups: { name: string; open_tasks_per_person: number }[];
};
type Person = { name: string; attendance_rate: number | null; on_time_rate: number | null; open_tasks: number };

function WorkforceView({ query }: { query: string }) {
  return (
    <Load<Workforce> path={`/api/v1/workforce/summary${query}`}>
      {(d) => (
        <>
          <Kpis>
            <Kpi label="Headcount" value={num(d.kpis.headcount)} />
            <Kpi label="Attendance rate" value={pct(d.kpis.attendance_rate)} />
            <Kpi label="Tasks finished on time" value={pct(d.kpis.on_time_rate)} />
            <Kpi label="Open tasks" value={num(d.kpis.open_tasks)} />
          </Kpis>
          <Card title="Open tasks per person by team">
            <Bars data={d.groups.map((g) => ({ ...g, name: g.name.replace(" Sales", "") }))} x="name" series={[{ key: "open_tasks_per_person", label: "Open tasks per person" }]} />
          </Card>
        </>
      )}
    </Load>
  );
}

function People({ query }: { query: string }) {
  return (
    <Load<{ items: Person[] }> path={`/api/v1/workforce/employees${query}`}>
      {(d) => (
        <Card title="Your people">
          <Table name="people" rows={d.items} columns={[
            { label: "Employee", show: (p) => p.name },
            { label: "Attendance", numeric: true, show: (p) => pct(p.attendance_rate) },
            { label: "On time", numeric: true, show: (p) => pct(p.on_time_rate) },
            { label: "Open", numeric: true, show: (p) => num(p.open_tasks) },
          ]} />
        </Card>
      )}
    </Load>
  );
}

type View = { title: string; intro: string; actions: [href: string, label: string][]; body: (query: string) => ReactNode };

const VIEWS: Record<string, View> = {
  finance_manager: {
    title: "Finance dashboard",
    intro: "Cash, spending against budget, and what proposals would cost.",
    actions: [["/finance", "Finance"], ["/simulator", "Simulator"], ["/reports", "Reports"]],
    body: (query) => <FinanceView query={query} />,
  },
  sales_manager: {
    title: "Sales dashboard",
    intro: "Calling, the funnel and how your teams compare.",
    actions: [["/sales", "Sales"], ["/recommendations", "Recommendations"], ["/reports", "Reports"]],
    body: (query) => <SalesView query={query} lead />,
  },
  marketing_manager: {
    title: "Marketing dashboard",
    intro: "Channel revenue, spend and brand reach.",
    actions: [["/marketing", "Marketing"], ["/publicity", "Publicity"], ["/simulator", "Simulator"], ["/regions", "Regions"]],
    body: (query) => (
      <>
        <MarketingView query={query} />
        <Reach />
        <Proposals title="Strategy, budget and publicity proposals" categories={["campaign_strategy", "marketing_budget", "publicity_funding"]} />
      </>
    ),
  },
  hr_manager: {
    title: "People dashboard",
    intro: "Headcount, attendance and workload. Work records only.",
    actions: [["/workforce", "Workforce"], ["/recommendations", "Recommendations"], ["/reports", "Reports"]],
    body: (query) => (
      <>
        <WorkforceView query={query} />
        <Proposals title="Hiring, capacity and training proposals" categories={["hiring", "workforce_review", "training"]} />
      </>
    ),
  },
  department_manager: {
    title: "Department dashboard",
    intro: "Your own department's workload and people.",
    actions: [["/workforce", "Workforce"], ["/recommendations", "Recommendations"]],
    body: (query) => (
      <>
        <WorkforceView query={query} />
        <People query={query} />
        <Proposals title="Proposals for your department" categories={["workforce_review", "training", "sales_review"]} />
      </>
    ),
  },
  analyst: {
    title: "Analyst dashboard",
    intro: "Company-wide sales and channel figures, without individual records.",
    actions: [["/sales", "Sales"], ["/marketing", "Marketing"], ["/reports", "Reports"]],
    body: (query) => (
      <>
        <SalesView query={query} lead={false} />
        <MarketingView query={query} />
      </>
    ),
  },
};

export function RoleDashboard() {
  const user = useUser();
  const { query } = useFilters();
  const overview = useApi<{ kpis: Record<string, Metric>; alerts: { title: string; detail: string; severity: string }[] }>(`/api/v1/overview${query}`);
  const view = VIEWS[user.role];
  if (!view) return <p role="alert">No dashboard for this role.</p>;

  return (
    <>
      <Greeting />
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">{view.title}</h1>
          <p className="text-sm text-muted">{view.intro}</p>
        </div>
        <ul aria-label="Quick links" className="flex flex-wrap gap-2">
          {view.actions.map(([href, label]) => (
            <li key={href}>
              <Link className="btn-light flex items-center gap-2" href={`${href}${query}`}>
                <Icon name={label} /> {label}
              </Link>
            </li>
          ))}
        </ul>
      </div>
      <Status loading={overview.loading} error={overview.error} />
      {overview.data && <Briefing kpis={overview.data.kpis} labels={LABELS} alerts={overview.data.alerts} />}
      {view.body(query)}
    </>
  );
}
