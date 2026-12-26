"use client";

import { Bars } from "@/components/charts";
import { useUser } from "@/components/shell";
import { Card, Kpi, Kpis, Status, Table } from "@/components/ui";
import { inr, num } from "@/lib/format";
import type { Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

type Summary = {
  as_of: string;
  reach: { region_name: string; reach: number; target_reach: number; gap: number; change_percent: number }[];
  budget: { budget: number; spent: number; room: number };
  activities: { id: number; name: string; date: string; region_name: string; amount: number | null }[];
};

export default function PublicityPage() {
  useUser();
  const { data, error, loading } = useApi<Summary>("/api/v1/publicity/summary");
  const proposals = useApi<{ items: Recommendation[] }>("/api/v1/recommendations?category=publicity_funding");

  return (
    <>
      <h1 className="text-xl font-semibold">Publicity and funding</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Kpis>
            <Kpi label="Publicity budget this month" value={inr(data.budget.budget)} />
            <Kpi label="Spent" value={inr(data.budget.spent)} />
            <Kpi label="Available" value={inr(data.budget.room)} />
          </Kpis>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title={`Brand reach against target, as of ${data.as_of}`}>
              <Bars data={data.reach.map((r) => ({ ...r, region_name: r.region_name.replace(" India", "").replace("United ", "U. ") }))} x="region_name" series={[{ key: "reach", label: "Reach" }, { key: "target_reach", label: "Target" }]} />
            </Card>
            <Card title="Publicity requirements">
              <Table rows={data.reach} columns={[
                { label: "Region", show: (r) => r.region_name },
                { label: "Gap to target", numeric: true, show: (r) => num(r.gap) },
                { label: "Six-month change", numeric: true, show: (r) => `${r.change_percent}%` },
              ]} />
            </Card>
          </div>
          <Card title="Proposed funding (estimates; nothing is paid from here)">
            {proposals.data?.items.length ? (
              <ul className="space-y-2 text-sm">
                {proposals.data.items.map((p) => (
                  <li key={p.id}>
                    <b>{p.title}</b> — {p.description} Expected: {p.expected_impact}. Status: {p.status}.
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-neutral-500">No funding proposals. Run the agents to create them.</p>
            )}
          </Card>
          <Card title="Recent activity">
            <Table rows={data.activities} columns={[
              { label: "Activity", show: (a) => a.name },
              { label: "Date", show: (a) => a.date },
              { label: "Cost", numeric: true, show: (a) => inr(a.amount) },
            ]} />
          </Card>
        </>
      )}
    </>
  );
}
