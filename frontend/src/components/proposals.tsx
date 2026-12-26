"use client";

import Link from "next/link";

import { inr } from "@/lib/format";
import type { Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

import { Card } from "./ui";

export function Proposals({ title, categories }: { title: string; categories: string[] }) {
  const { data } = useApi<{ items: Recommendation[] }>("/api/v1/recommendations?status=pending");
  const items = data?.items.filter((r) => categories.includes(r.category)) ?? [];
  return (
    <Card title={title}>
      {items.length ? (
        <ul className="space-y-1 text-sm">
          {items.map((r) => (
            <li key={r.id}>
              <Link className="text-blue-700 underline" href="/recommendations">{r.title}</Link>. {r.description}
              {r.monthly_cost != null && ` Monthly cost ${inr(r.monthly_cost)}`}
              {r.finance_challenge && ` (${r.finance_challenge.affordable ? "affordable" : "not affordable"})`}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-neutral-500">None waiting for a decision.</p>
      )}
    </Card>
  );
}
