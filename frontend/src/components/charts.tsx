"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { num, short } from "@/lib/format";

// validated categorical pair; assigned in this order
const COLOURS = ["#2a78d6", "#eb6834"];

export type Series = { key: string; label: string; dashed?: boolean; colour?: number };

const axis = { tick: { fontSize: 12, fill: "#57574f" }, tickLine: false } as const;

export function Bars({ data, x, series }: { data: object[]; x: string; series: Series[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} barGap={2}>
        <CartesianGrid vertical={false} stroke="#ececea" />
        <XAxis dataKey={x} {...axis} />
        <YAxis {...axis} axisLine={false} tickFormatter={short} width={48} />
        <Tooltip formatter={(v) => num(Number(v))} />
        {series.length > 1 && <Legend />}
        {series.map((s, i) => (
          <Bar key={s.key} dataKey={s.key} name={s.label} fill={COLOURS[s.colour ?? i]} radius={[4, 4, 0, 0]} maxBarSize={36} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

export function Lines({ data, x, series }: { data: object[]; x: string; series: Series[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data}>
        <CartesianGrid vertical={false} stroke="#ececea" />
        <XAxis dataKey={x} {...axis} />
        <YAxis {...axis} axisLine={false} tickFormatter={short} width={48} />
        <Tooltip formatter={(v) => num(Number(v))} />
        {series.length > 1 && <Legend />}
        {series.map((s, i) => (
          <Line key={s.key} dataKey={s.key} name={s.label} stroke={COLOURS[s.colour ?? i]} strokeWidth={2} strokeDasharray={s.dashed ? "6 4" : undefined} dot={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
