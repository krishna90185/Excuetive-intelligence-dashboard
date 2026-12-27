"use client";

import { useState } from "react";

import { Card, Status, Table } from "@/components/ui";
import { num, words } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Event = { id: number; at: string; user: string | null; action: string; entity: string; entity_id: number | null };

export default function AuditPage() {
  const [offset, setOffset] = useState(0);
  const { data, error, loading } = useApi<{ total: number; items: Event[] }>(`/api/v1/audit?limit=50&offset=${offset}`);
  return (
    <>
      <h1 className="text-xl font-semibold">Audit log</h1>
      <Status loading={loading} error={error} />
      {data && (
        <Card title={`${num(data.total)} events`}>
          <Table rows={data.items} columns={[
            { label: "When", show: (e) => new Date(e.at).toLocaleString("en-GB"), value: (e) => e.at },
            { label: "Who", show: (e) => e.user ?? "unknown" },
            { label: "Action", show: (e) => words(e.action) },
            { label: "On", show: (e) => `${e.entity}${e.entity_id ? ` #${e.entity_id}` : ""}` },
          ]} />
          <div className="mt-2 flex gap-2">
            <button className="btn-light" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>Newer</button>
            <button className="btn-light" disabled={offset + 50 >= data.total} onClick={() => setOffset(offset + 50)}>Older</button>
          </div>
        </Card>
      )}
    </>
  );
}
