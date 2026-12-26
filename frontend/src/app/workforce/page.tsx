"use client";

import { Bars } from "@/components/charts";
import { Proposals } from "@/components/proposals";
import { useFilters } from "@/components/shell";
import { Card, Kpi, Kpis, Status, Table } from "@/components/ui";
import { num, pct } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Summary = {
  kpis: { headcount: number; attendance_rate: number | null; on_time_rate: number | null; open_tasks: number };
  departments: { department: string; headcount: number }[];
  groups: { name: string; people: number; open_tasks_per_person: number; workload_ratio: number | null; on_time_rate: number | null }[];
};
type Person = { name: string; department: string; team: string | null; attendance_rate: number | null; hours_per_day: number | null; tasks_due: number; on_time_rate: number | null; open_tasks: number };

export default function WorkforcePage() {
  const { query } = useFilters();
  const { data, error, loading } = useApi<Summary>(`/api/v1/workforce/summary${query}`);
  const people = useApi<{ items: Person[] }>(`/api/v1/workforce/employees${query}`);

  return (
    <>
      <h1 className="text-xl font-semibold">Workforce</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Kpis>
            <Kpi label="Headcount" value={num(data.kpis.headcount)} />
            <Kpi label="Attendance rate" value={pct(data.kpis.attendance_rate)} />
            <Kpi label="Tasks finished on time" value={pct(data.kpis.on_time_rate)} />
            <Kpi label="Open tasks" value={num(data.kpis.open_tasks)} />
          </Kpis>
          <div className="grid gap-4 lg:grid-cols-2">
            <Card title="Open tasks per person by team">
              <Bars data={data.groups.map((g) => ({ ...g, name: g.name.replace(" Sales", "") }))} x="name" series={[{ key: "open_tasks_per_person", label: "Open tasks per person" }]} />
            </Card>
            <Card title="Workload and targets">
              <Table rows={data.groups} columns={[
                { label: "Team", show: (g) => g.name },
                { label: "People", numeric: true, show: (g) => num(g.people) },
                { label: "Open per person", numeric: true, show: (g) => num(g.open_tasks_per_person) },
                { label: "Against average", numeric: true, show: (g) => (g.workload_ratio == null ? "—" : `${g.workload_ratio}×`) },
                { label: "On time", numeric: true, show: (g) => pct(g.on_time_rate) },
              ]} />
            </Card>
          </div>
          <Proposals title="Capacity, training and hiring proposals" categories={["hiring", "workforce_review", "training"]} />
          {people.data && (
            <Card title="People (read attendance and task counts alongside workload)">
              <Table rows={people.data.items} columns={[
                { label: "Employee", show: (p) => p.name },
                { label: "Department", show: (p) => p.team ?? p.department },
                { label: "Attendance", numeric: true, show: (p) => pct(p.attendance_rate) },
                { label: "Hours a day", numeric: true, show: (p) => num(p.hours_per_day) },
                { label: "Tasks due", numeric: true, show: (p) => num(p.tasks_due) },
                { label: "On time", numeric: true, show: (p) => pct(p.on_time_rate) },
                { label: "Open", numeric: true, show: (p) => num(p.open_tasks) },
              ]} />
            </Card>
          )}
        </>
      )}
    </>
  );
}
