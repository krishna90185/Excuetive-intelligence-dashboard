"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { createContext, type ReactNode, Suspense, useContext, useEffect, useState } from "react";

import { apiGet, tokens } from "@/lib/api";
import type { User } from "@/lib/types";

import { Chat } from "./chat";

const NAV: [string, string, string | null][] = [
  ["/", "Overview", "overview"],
  ["/sales", "Sales", "sales"],
  ["/workforce", "Workforce", "workforce"],
  ["/finance", "Finance", "finance"],
  ["/marketing", "Marketing", "marketing"],
  ["/publicity", "Publicity", "publicity"],
  ["/regions", "Regions", "marketing"],
  ["/simulator", "Simulator", "marketing_spend"],
  ["/recommendations", "Recommendations", "overview"],
  ["/agents", "Agents", "agents"],
  ["/reports", "Reports", "overview"],
  ["/audit", "Audit log", "audit"],
];

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext)!;

/** Date and region filters live in the address, so the chatbot and links can set them. */
export function useFilters() {
  const params = useSearchParams();
  const router = useRouter();
  const path = usePathname();
  const query = params.toString();
  return {
    from: params.get("from") ?? "",
    to: params.get("to") ?? "",
    region: params.get("region") ?? "",
    query: query ? `?${query}` : "",
    set(next: Record<string, string>) {
      const updated = new URLSearchParams(params.toString());
      for (const [key, value] of Object.entries(next)) {
        if (value) updated.set(key, value);
        else updated.delete(key);
      }
      router.replace(`${path}?${updated}`);
    },
  };
}

function Filters() {
  const { from, to, region, set } = useFilters();
  // while a year is being typed the input reports dates such as 0002-01-01
  const usable = (value: string) => value === "" || (value >= "2025-01-01" && value <= "2026-12-26");
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <label>
        From <input type="date" className="input" min="2025-01-01" max="2026-12-26" value={from} onChange={(e) => usable(e.target.value) && set({ from: e.target.value })} />
      </label>
      <label>
        To <input type="date" className="input" min="2025-01-01" max="2026-12-26" value={to} onChange={(e) => usable(e.target.value) && set({ to: e.target.value })} />
      </label>
      {region && (
        <button className="btn-light" onClick={() => set({ region: "" })}>
          Region: {region} ✕
        </button>
      )}
      {!from && !to && <span className="text-neutral-500">Showing 1–26 December 2026</span>}
    </div>
  );
}

function Frame({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [problem, setProblem] = useState("");
  const public_ = path === "/login";

  useEffect(() => {
    if (public_) return;
    if (!tokens.access) {
      router.replace("/login");
      return;
    }
    apiGet<User>("/api/v1/auth/me")
      .then(setUser)
      .catch((error) => {
        if (error.status === 401) router.replace("/login");
        else setProblem("Backend unavailable");
      });
  }, [public_, router]);

  if (public_) return <>{children}</>;
  if (problem) return <p role="alert" className="p-6">{problem}</p>;
  if (!user) return <p className="p-6 text-sm text-neutral-500">Loading…</p>;

  const signOut = () => {
    tokens.clear();
    setUser(null);
    router.replace("/login");
  };

  return (
    <UserContext.Provider value={user}>
      <div className="flex min-h-screen flex-col md:flex-row">
        <nav aria-label="Main" className="flex flex-wrap gap-1 border-b border-neutral-200 bg-white p-3 md:w-48 md:flex-col md:border-r md:border-b-0">
          <p className="mb-2 w-full text-sm font-semibold">Executive Intelligence</p>
          {NAV.filter(([, , area]) => !area || user.areas.includes(area)).map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined} className={`rounded px-2 py-1 text-sm ${path === href ? "bg-neutral-900 text-white" : "hover:bg-neutral-100"}`}>
              {label}
            </Link>
          ))}
          <p className="mt-4 w-full text-xs break-all text-neutral-500">{user.email}</p>
          <button className="btn-light" onClick={signOut}>Sign out</button>
        </nav>
        <main className="min-w-0 flex-1 space-y-4 p-4 pb-24">
          <Filters />
          {children}
        </main>
        <Chat />
      </div>
    </UserContext.Provider>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<p className="p-6 text-sm">Loading…</p>}>
      <Frame>{children}</Frame>
    </Suspense>
  );
}
