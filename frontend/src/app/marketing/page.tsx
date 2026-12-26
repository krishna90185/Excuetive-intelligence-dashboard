"use client";

import { Bars } from "@/components/charts";
import { Proposals } from "@/components/proposals";
import { useFilters } from "@/components/shell";
import { Card, type Column, Kpi, Kpis, Status, Table } from "@/components/ui";
import { inr, num, pct } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Result = { channel_name: string; name?: string; budget?: number; spend?: number; spend_share?: number | null; leads: number; won: number; conversion_rate: number | null; revenue: number; roi?: number | null };
type Summary = { money?: { budget: number; spent: number; paid: number; unpaid: number }; attribution: string; channels: Result[]; campaigns: Result[]; unattributed: { leads: number; revenue: number } };

export default function MarketingPage() {
  const { query } = useFilters();
  const { data, error, loading } = useApi<Summary>(`/api/v1/marketing/summary${query}`);
  const spend = data?.channels.some((c) => c.spend != null);

  const columns = (first: Column<Result>): Column<Result>[] => [
    first,
    ...(spend
      ? [
          { label: "Spend", numeric: true, show: (r: Result) => inr(r.spend) },
          { label: "Return on spend", numeric: true, show: (r: Result) => (r.roi == null ? "—" : `${r.roi > 0 ? "+" : ""}${r.roi}`) },
        ]
      : []),
    { label: "Leads", numeric: true, show: (r) => num(r.leads) },
    { label: "Won", numeric: true, show: (r) => num(r.won) },
    { label: "Conversion", numeric: true, show: (r) => pct(r.conversion_rate) },
    { label: "Revenue", numeric: true, show: (r) => inr(r.revenue) },
  ];

  return (
    <>
      <h1 className="text-xl font-semibold">Marketing</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <p className="text-xs text-neutral-500">{data.attribution} Unattributed: {num(data.unattributed.leads)} leads, {inr(data.unattributed.revenue)}.</p>
          {data.money && (
            <Card title="Marketing budget and payments (whole months)">
              <Kpis>
                <Kpi label="Budget" value={inr(data.money.budget)} />
                <Kpi label="Spent" value={inr(data.money.spent)} />
                <Kpi label="Paid" value={inr(data.money.paid)} />
                <Kpi label="Not yet paid" value={inr(data.money.unpaid)} />
              </Kpis>
            </Card>
          )}
          <Proposals title="Suggested strategy and budget changes" categories={["campaign_strategy", "marketing_budget"]} />
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Revenue by channel (INR)">
              <Bars data={data.channels} x="channel_name" series={[{ key: "revenue", label: "Revenue" }]} />
            </Card>
            {spend && (
              <Card title="Spend share by channel (%)">
                <Bars data={data.channels} x="channel_name" series={[{ key: "spend_share", label: "Share of spend" }]} />
              </Card>
            )}
          </div>
          <Card title="Channel performance">
            <Table rows={data.channels} columns={columns({ label: "Channel", show: (r) => r.channel_name })} />
          </Card>
          <Card title="Campaigns">
            <Table rows={data.campaigns} columns={columns({ label: "Campaign", show: (r) => r.name })} />
          </Card>
        </>
      )}
    </>
  );
}
