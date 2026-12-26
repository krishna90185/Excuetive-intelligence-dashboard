import type { ReactNode } from "react";

import type { ApiError } from "@/lib/api";
import { inr, num, pct } from "@/lib/format";
import type { Metric } from "@/lib/types";

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-neutral-200 bg-white p-4">
      {title && <h2 className="mb-3 text-sm font-semibold">{title}</h2>}
      {children}
    </section>
  );
}

export function Kpi({ label, metric, value }: { label: string; metric?: Metric; value?: string }) {
  const shown =
    value ??
    (metric?.unit === "INR"
      ? inr(metric.value)
      : metric?.unit === "percent"
        ? pct(metric.value)
        : num(metric?.value));
  const change = metric?.change_percent;
  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4" title={metric?.definition}>
      <p className="text-xs text-neutral-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{shown}</p>
      {change != null && (
        <p className="text-xs text-neutral-600">
          {change >= 0 ? "▲" : "▼"} {Math.abs(change)}% on the previous period
        </p>
      )}
      {metric?.evidence?.[0] && (
        <p className="text-xs text-neutral-400">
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
};

export function Table<T>({
  rows,
  columns,
  onSelect,
  empty = "Nothing to show for this selection.",
}: {
  rows: T[];
  columns: Column<T>[];
  onSelect?: (row: T) => void;
  empty?: string;
}) {
  if (!rows.length) return <p className="text-sm text-neutral-500">{empty}</p>;
  return (
    <div className="max-h-96 overflow-auto">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-white">
          <tr>
            {columns.map((c) => (
              <th
                key={c.label}
                className={`border-b border-neutral-200 px-2 py-1 font-medium ${c.numeric ? "text-right" : "text-left"}`}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-neutral-100">
              {columns.map((c, j) => (
                <td key={c.label} className={`px-2 py-1 ${c.numeric ? "text-right tabular-nums" : ""}`}>
                  {j === 0 && onSelect ? (
                    <button className="text-blue-700 underline" onClick={() => onSelect(row)}>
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
    </div>
  );
}

export function Status({ loading, error }: { loading: boolean; error?: ApiError }) {
  if (error)
    return (
      <p role="alert" className="rounded-md border border-red-300 bg-red-50 p-3 text-sm">
        {error.status === 403 ? "You do not have access to this." : error.message}
      </p>
    );
  return loading ? <p className="text-sm text-neutral-500">Loading…</p> : null;
}
