"use client";

import Link from "next/link";
import { ComposableMap, Geographies, Geography, Marker } from "react-simple-maps";

import { useFilters } from "@/components/shell";
import { Card, Status, Table } from "@/components/ui";
import { inr, num, pct } from "@/lib/format";
import { useApi } from "@/lib/use-api";

type Region = { region: string; region_name: string; country_iso_numeric: string; spend?: number; leads: number; won: number; conversion_rate: number | null; revenue: number; roi?: number | null };
type Detail = { summary: Region; channels: { channel_name: string; leads: number; won: number; revenue: number; spend?: number }[]; brand_reach: { reach: number; target_reach: number; change_percent: number } | null };

const POINTS: Record<string, [number, number]> = { NORTH: [77, 29], SOUTH: [78, 13], EAST: [87, 23], WEST: [72, 20], AE: [54, 24], SG: [103.8, 1.35], GB: [-1.5, 53] };

export default function RegionsPage() {
  const { query, region, set } = useFilters();
  const { data, error, loading } = useApi<{ items: Region[] }>(`/api/v1/marketing/regions${query}`);
  const detail = useApi<Detail>(region ? `/api/v1/marketing/regions/${region}${query}` : null);
  const top = Math.max(1, ...(data?.items.map((r) => r.revenue) ?? [1]));
  const countries = new Set(data?.items.map((r) => r.country_iso_numeric));

  return (
    <>
      <h1 className="text-xl font-semibold">Regional intelligence</h1>
      <Status loading={loading} error={error} />
      {data && (
        <>
          <Card title="Markets (circle area shows attributed revenue; select one for detail)">
            <ComposableMap projection="geoEqualEarth" projectionConfig={{ scale: 370, center: [52, 24] }} width={900} height={430} className="w-full">
              <Geographies geography="/world.json">
                {({ geographies }) =>
                  geographies.map((geo) => (
                    <Geography key={geo.rsmKey} geography={geo} tabIndex={-1} fill={countries.has(String(geo.id)) ? "var(--land-active)" : "var(--land)"} stroke="var(--panel)" strokeWidth={0.5} />
                  ))
                }
              </Geographies>
              {data.items.map((r) => (
                <Marker key={r.region} coordinates={POINTS[r.region]}>
                  <circle
                    role="button"
                    tabIndex={0}
                    aria-label={r.region_name}
                    r={5 + 14 * Math.sqrt(r.revenue / top)}
                    fill="var(--series-1)"
                    fillOpacity={region === r.region ? 1 : 0.65}
                    stroke={region === r.region ? "var(--ink)" : "var(--panel)"}
                    strokeWidth={2}
                    className="cursor-pointer"
                    onClick={() => set({ region: r.region })}
                    onKeyDown={(e) => e.key === "Enter" && set({ region: r.region })}
                  >
                    <title>{`${r.region_name}: ${inr(r.revenue)} revenue, ${r.won} won`}</title>
                  </circle>
                </Marker>
              ))}
            </ComposableMap>
          </Card>
          <Card title="All markets">
            <Table rows={data.items} onSelect={(r) => set({ region: r.region })} columns={[
              { label: "Region", show: (r) => r.region_name },
              { label: "Spend", numeric: true, show: (r) => inr(r.spend) },
              { label: "Leads", numeric: true, show: (r) => num(r.leads) },
              { label: "Won", numeric: true, show: (r) => num(r.won) },
              { label: "Conversion", numeric: true, show: (r) => pct(r.conversion_rate) },
              { label: "Revenue", numeric: true, show: (r) => inr(r.revenue) },
              { label: "Return on spend", numeric: true, show: (r) => num(r.roi) },
            ]} />
          </Card>
          {region && (
            <Card title={detail.data ? `${detail.data.summary.region_name}: detail` : "Detail"}>
              <Status loading={detail.loading} error={detail.error} />
              {detail.data && (
                <>
                  <p className="mb-2 text-sm">
                    {num(detail.data.summary.leads)} leads, {num(detail.data.summary.won)} won, {inr(detail.data.summary.revenue)}.
                    {detail.data.brand_reach && ` Brand reach ${num(detail.data.brand_reach.reach)} of ${num(detail.data.brand_reach.target_reach)} target (${detail.data.brand_reach.change_percent}% over six months).`}
                  </p>
                  <Table rows={detail.data.channels} columns={[
                    { label: "Channel", show: (c) => c.channel_name },
                    { label: "Spend", numeric: true, show: (c) => inr(c.spend) },
                    { label: "Leads", numeric: true, show: (c) => num(c.leads) },
                    { label: "Won", numeric: true, show: (c) => num(c.won) },
                    { label: "Revenue", numeric: true, show: (c) => inr(c.revenue) },
                  ]} />
                  <p className="mt-2 text-sm">
                    <Link className="text-link underline" href="/recommendations">See recommendations</Link>
                  </p>
                </>
              )}
            </Card>
          )}
        </>
      )}
    </>
  );
}
