"use client";

import { useSyncExternalStore } from "react";

import type { Recommendation } from "@/lib/types";
import { useApi } from "@/lib/use-api";

const hello = () => {
  const hour = new Date().getHours();
  return `Good ${hour < 12 ? "morning" : hour < 17 ? "afternoon" : "evening"}`;
};

export function Greeting() {
  // the server does not know the visitor's clock
  const greeting = useSyncExternalStore(() => () => {}, hello, () => "Welcome");
  const pending = useApi<{ items: Recommendation[] }>("/api/v1/recommendations?status=pending");
  const count = pending.data?.items.length;
  return (
    <div className="animate-rise">
      <p className="text-2xl font-semibold tracking-tight">{greeting}</p>
      {count != null && (
        <p className="text-sm text-muted">
          {count} {count === 1 ? "decision is" : "decisions are"} waiting for you
        </p>
      )}
    </div>
  );
}
