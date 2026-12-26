"use client";

import { useState } from "react";

import { Bars } from "@/components/charts";
import { Proposals } from "@/components/proposals";
import { useFilters, useUser } from "@/components/shell";
import { Card, type Column, Kpi, Kpis, Status, Table } from "@/components/ui";
import { inr, num, pct, words } from "@/lib/format";
import type { Metric } from "@/lib/types";
import { useApi } from "@/lib/use-api";

type Team = { team_id: number; name: string; people: number; calls: number; calls_per_person: number; won: number; conversion_rate: number | null; revenue: number; follow_ups_missed: number };
type Person = { employee_id: number; name: string; job_title: string; calls: number; contacts: number; qualified: number; won: number; conversion_rate: number | null; revenue: number; follow_ups_missed: number; wins_target: number | null };
type Summary = {
  kpis: Record<string, Metric>;
  funnel: { stage: string; count: number }[];
  teams: Team[];
  loss_reasons: { reason: string; count: number }[];
};
type Stalled = { lead_id: number; created_on: string; last_follow_up: string | null; owner: string; team: string; region: string };

const REGIONS = [["", "All regions"], ["NORTH", "North India"], ["SOUTH", "South India"], ["EAST", "East India"], ["WEST", "West India"], ["AE", "UAE"], ["SG", "Singapore"], ["GB", "United Kingdom"]];

const personColumns: Column<Person>[] = [
  { label: "Employee", show: (p) => p.name },
  { label: "Calls", numeric: true, show: (p) => num(p.calls) },
  { label: "Contacts", numeric: true, show: (p) => num(p.contacts) },
  { label: "Qualified", numeric: true, show: (p) => num(p.qualified) },
  { label: "Won", numeric: true, show: (p) => num(p.won) },
  { label: "Wins target", numeric: true, show: (p) => num(p.wins_target) },
  { label: "Conversion", numeric: true, show: (p) => pct(p.conversion_rate) },
  { label: "Revenue", numeric: true, show: (p) => inr(p.revenue) },
  { label: "Missed follow-ups", numeric: true, show: (p) => num(p.follow_ups_missed) },
];

export default function SalesPage() {
  const user = useUser();
  const people = user.areas.includes("sales_people");
  const { query, region, set } = useFilters();
  const [team, setTeam] = useState<Team | null>(null);
  const [person, setPerson] = useState<Person | null>(null);
  const { data, error, loading } = useApi<Summary>(`/api/v1/sales/summary${query}`);
  const members = useApi<{ team: string; items: Person[] }>(team ? `/api/v1/sales/teams/${team.team_id}/employees${query}` : null);
  const detail = useApi<{ employee: Person; stalled: Stalled[] }>(person ? `/api/v1/sales/employees/${person.employee_id}${query}` : null);
  const stalled = useApi<{ total: number; items: Stalled[] }>(people ? `/api/v1/sales/stalled?limit=100${region ? `&region=${region}` : ""}` : null);

  const stalledColumns: Column<Stalled>[] = [
    { label: "Lead", show: (s) => `#${s.lead_id}` },
    { label: "Owner", show: (s) => s.owner },
    { label: "Team", show: (s) => s.team },
    { label: "Region", show: (s) => s.region },
    { label: "Created", show: (s) => s.created_on },
    { label: "Last follow-up", show: (s) => s.last_follow_up ?? "never" },
  ];

  return (
    <>
      <h1 className="text-xl font-semibold">Sales and calling</h1>
      <label className="text-sm">
        Region{" "}
        <select className="input" value={region} onChange={(e) => { set({ region: e.target.value }); setTeam(null); setPerson(null); }}>
          {REGIONS.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
        </select>
      </label>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Kpis>
            <Kpi label="Cold-calling employees" metric={data.kpis.cold_callers} />
            <Kpi label="Calls made" metric={data.kpis.calls_made} />
            <Kpi label="Calls per person" metric={data.kpis.calls_per_person} />
            <Kpi label="Conversion rate" metric={data.kpis.conversion_rate} />
            <Kpi label="Revenue" metric={data.kpis.revenue} />
          </Kpis>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Funnel: leads created in the period">
              <Bars data={data.funnel} x="stage" series={[{ key: "count", label: "Leads" }]} />
            </Card>
            <Card title="Why leads were lost">
              <Table rows={data.loss_reasons} columns={[{ label: "Reason", show: (r) => words(r.reason) }, { label: "Leads", numeric: true, show: (r) => num(r.count) }]} />
            </Card>
          </div>
          <Card title={people ? "Teams (select one to see its people)" : "Teams"}>
            <Table rows={data.teams} onSelect={people ? (t) => { setTeam(t); setPerson(null); } : undefined} columns={[
              { label: "Team", show: (t) => t.name },
              { label: "People", numeric: true, show: (t) => num(t.people) },
              { label: "Calls", numeric: true, show: (t) => num(t.calls) },
              { label: "Per person", numeric: true, show: (t) => num(t.calls_per_person) },
              { label: "Won", numeric: true, show: (t) => num(t.won) },
              { label: "Conversion", numeric: true, show: (t) => pct(t.conversion_rate) },
              { label: "Revenue", numeric: true, show: (t) => inr(t.revenue) },
              { label: "Missed follow-ups", numeric: true, show: (t) => num(t.follow_ups_missed) },
            ]} />
          </Card>
          {team && (
            <Card title={`${team.name}: people`}>
              <Status loading={members.loading} error={members.error} />
              {members.data && <Table rows={members.data.items} columns={personColumns} onSelect={setPerson} />}
            </Card>
          )}
          {person && (
            <Card title={`${person.name}: detail`}>
              <Status loading={detail.loading} error={detail.error} />
              {detail.data && (
                <>
                  <p className="mb-2 text-sm">
                    {num(detail.data.employee.calls)} calls, {num(detail.data.employee.won)} won, {inr(detail.data.employee.revenue)} revenue. Outcomes and context matter more than call counts.
                  </p>
                  <Table rows={detail.data.stalled} columns={stalledColumns} empty="No stalled leads." />
                </>
              )}
            </Card>
          )}
          <Proposals title="Proposed team and employee reviews" categories={["sales_review"]} />
          {stalled.data && (
            <Card title={`Stalled leads: ${num(stalled.data.total)} with no follow-up for 14 days`}>
              <Table rows={stalled.data.items} columns={stalledColumns} />
            </Card>
          )}
        </>
      )}
    </>
  );
}
