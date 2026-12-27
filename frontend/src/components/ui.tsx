"use client";

import { type ReactNode, useState } from "react";

import type { ApiError } from "@/lib/api";
import { inr, num, pct } from "@/lib/format";
import { saveCsv, sortRows } from "@/lib/table";
import type { Metric } from "@/lib/types";

export function Card({ title, label, children }: { title?: string; label?: string; children: ReactNode }) {
  return (
    <section aria-label={label} className="min-w-0 animate-rise rounded-xl border border-line bg-panel p-4 shadow-sm">
      {title && <h2 className="mb-3 text-sm font-semibold">{title}</h2>}
      {children}
    </section>
  );
}

export function Kpi({ label, metric, value, compare }: { label: string; metric?: Metric; value?: string; compare?: boolean }) {
  const format = (v: number | null | undefined) =>
    metric?.unit === "INR" ? inr(v) : metric?.unit === "percent" ? pct(v) : num(v);
  const shown = value ?? format(metric?.value);
  const change = metric?.change_percent;
  return (
    <div className="animate-rise rounded-xl border border-line bg-panel p-4 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md" title={metric?.definition}>
      <p className="text-xs text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{shown}</p>
      {change != null && (
        <p className="text-xs text-muted">
          {change >= 0 ? "▲" : "▼"} {Math.abs(change)}% on the previous period
        </p>
      )}
      {compare && <p className="text-xs text-muted">Previous: {format(metric?.previous)}</p>}
      {metric?.evidence?.[0] && (
        <p className="text-xs text-muted">
          {num(metric.evidence[0].record_count)} {metric.evidence[0].source} records
        </p>
      )}
    </div>
  );
}

export function Kpis({ children }: { children: ReactNode }) {
  return <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">{children}</div>;
}

export type Column<T> = {
  label: string;
  show: (row: T) => ReactNode;
  numeric?: boolean;
  /** text used to sort, search and export when `show` renders more than text */
  value?: (row: T) => string | number | null;
};

export function Table<T>({
  rows,
  columns,
  onSelect,
  name = "table",
  empty = "Nothing to show for this selection.",
}: {
  rows: T[];
  columns: Column<T>[];
  onSelect?: (row: T) => void;
  /** file name for the export */
  name?: string;
  empty?: string;
}) {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<{ label: string; direction: 1 | -1 } | null>(null);
  if (!rows.length) return <p className="text-sm text-muted">{empty}</p>;

  const text = (column: Column<T>, row: T) => {
    const shown = column.value ? column.value(row) : column.show(row);
    return typeof shown === "string" || typeof shown === "number" ? String(shown) : "";
  };
  const wanted = search.trim().toLowerCase();
  let visible = wanted
    ? rows.filter((row) => columns.some((c) => text(c, row).toLowerCase().includes(wanted)))
    : rows;
  const sorted = sort && columns.find((c) => c.label === sort.label);
  if (sorted) visible = sortRows(visible, (row) => text(sorted, row), sort.direction);
  const download = () =>
    saveCsv(name, [columns.map((c) => c.label), ...visible.map((row) => columns.map((c) => text(c, row)))]);

  return (
    <div className="space-y-2">
      {rows.length > 5 && (
        <div className="flex flex-wrap justify-between gap-2">
          <input type="search" aria-label="Search this table" placeholder="Search" className="input w-48" value={search} onChange={(e) => setSearch(e.target.value)} />
          <button className="chip" onClick={download}>Export CSV</button>
        </div>
      )}
      <div className="max-h-96 overflow-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-panel">
            <tr>
              {columns.map((c) => (
                <th
                  key={c.label}
                  aria-sort={sort?.label === c.label ? (sort.direction === 1 ? "ascending" : "descending") : undefined}
                  className={`border-b border-line px-2 py-1 font-medium ${c.numeric ? "text-right" : "text-left"}`}
                >
                  <button className="cursor-pointer hover:text-link" onClick={() => setSort({ label: c.label, direction: sort?.label === c.label && sort.direction === 1 ? -1 : 1 })}>
                    {c.label}
                    <span aria-hidden="true">{sort?.label === c.label ? (sort.direction === 1 ? " ↑" : " ↓") : ""}</span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((row, i) => (
              <tr key={i} className="border-b border-line transition hover:bg-soft">
                {columns.map((c, j) => (
                  <td key={c.label} className={`px-2 py-1 ${c.numeric ? "text-right tabular-nums" : ""}`}>
                    {j === 0 && onSelect ? (
                      <button className="cursor-pointer text-link underline" onClick={() => onSelect(row)}>
                        {c.show(row)}
                      </button>
                    ) : (
                      c.show(row)
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {!visible.length && <p className="p-2 text-sm text-muted">No rows match “{search}”.</p>}
      </div>
    </div>
  );
}

export function Status({ loading, error }: { loading: boolean; error?: ApiError }) {
  if (error)
    return (
      <p role="alert" className="rounded-md border border-danger bg-danger-soft p-3 text-sm">
        {error.status === 403 ? "You do not have access to this." : error.message}
      </p>
    );
  return loading ? <p className="text-sm text-muted">Loading…</p> : null;
}
