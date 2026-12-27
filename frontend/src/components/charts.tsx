"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { num, short } from "@/lib/format";

// validated categorical pair; assigned in this order
const COLOURS = ["var(--series-1)", "var(--series-2)"];

export type Series = { key: string; label: string; dashed?: boolean; colour?: number };

const axis = { tick: { fontSize: 12, fill: "var(--muted)" }, tickLine: false, stroke: "var(--line)" } as const;
const tip = {
  contentStyle: { background: "var(--panel)", border: "1px solid var(--line)", borderRadius: 8 },
  labelStyle: { color: "var(--ink)" },
  itemStyle: { color: "var(--ink)" },
  cursor: { fill: "var(--soft)", stroke: "var(--line)" },
} as const;

export function Bars({ data, x, series, onSelect }: { data: object[]; x: string; series: Series[]; onSelect?: (index: number) => void }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} barGap={2}>
        <CartesianGrid vertical={false} stroke="var(--grid)" />
        <XAxis dataKey={x} {...axis} />
        <YAxis {...axis} axisLine={false} tickFormatter={short} width={48} />
        <Tooltip {...tip} formatter={(v) => num(Number(v))} />
        {series.length > 1 && <Legend />}
        {series.map((s, i) => (
          <Bar key={s.key} dataKey={s.key} name={s.label} fill={COLOURS[s.colour ?? i]} radius={[4, 4, 0, 0]} maxBarSize={36} className={onSelect ? "cursor-pointer" : ""} onClick={onSelect && ((_, index) => onSelect(index))} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

export function Lines({ data, x, series, onSelect }: { data: object[]; x: string; series: Series[]; onSelect?: (index: number) => void }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} className={onSelect ? "cursor-pointer" : ""} onClick={onSelect && ((state) => state.activeTooltipIndex != null && onSelect(Number(state.activeTooltipIndex)))}>
        <CartesianGrid vertical={false} stroke="var(--grid)" />
        <XAxis dataKey={x} {...axis} />
        <YAxis {...axis} axisLine={false} tickFormatter={short} width={48} />
        <Tooltip {...tip} formatter={(v) => num(Number(v))} />
        {series.length > 1 && <Legend />}
        {series.map((s, i) => (
          <Area key={s.key} dataKey={s.key} name={s.label} stroke={COLOURS[s.colour ?? i]} strokeWidth={2} strokeDasharray={s.dashed ? "6 4" : undefined} fill={COLOURS[s.colour ?? i]} fillOpacity={s.dashed ? 0 : 0.12} dot={false} />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}
