"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { createContext, type ReactNode, Suspense, useContext, useEffect, useState } from "react";

import { apiGet, tokens } from "@/lib/api";
import type { User } from "@/lib/types";

import { screensFor } from "@/lib/nav";

import { Chat } from "./chat";
import { CommandBar } from "./command-bar";
import { Icon } from "./icons";
import { Notifications } from "./notifications";
import { ThemeToggle } from "./theme";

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

const PRESETS: [label: string, from: string, to: string][] = [
  ["This month", "", ""],
  ["Last month", "2026-11-01", "2026-11-30"],
  ["Quarter", "2026-10-01", "2026-12-26"],
  ["Year to date", "2026-01-01", "2026-12-26"],
];

function Filters() {
  const { from, to, region, set } = useFilters();
  // while a year is being typed the input reports dates such as 0002-01-01
  const usable = (value: string) => value === "" || (value >= "2025-01-01" && value <= "2026-12-26");
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {PRESETS.map(([label, start, end]) => (
        <button key={label} className="chip" aria-pressed={from === start && to === end} onClick={() => set({ from: start, to: end })}>
          {label}
        </button>
      ))}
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
      {!from && !to && <span className="text-muted">Showing 1–26 December 2026</span>}
    </div>
  );
}

function Frame({ children }: { children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [problem, setProblem] = useState("");
  const public_ = path === "/login" || path === "/";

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
  if (!user) return <p className="p-6 text-sm text-muted">Loading…</p>;

  const signOut = () => {
    tokens.clear();
    setUser(null);
    router.replace("/login");
  };

  return (
    <UserContext.Provider value={user}>
      <div className="flex min-h-screen flex-col md:flex-row">
        <nav aria-label="Main" className="flex min-w-0 flex-wrap items-center gap-1 border-b border-line bg-panel p-3 md:sticky md:top-0 md:h-screen md:w-56 md:shrink-0 md:flex-col md:flex-nowrap md:items-stretch md:overflow-y-auto md:border-r md:border-b-0">
          <Link href="/" className="mr-2 flex items-center gap-2 text-sm font-semibold whitespace-nowrap md:mr-0 md:mb-4">
            <span className="rounded-lg bg-accent p-1.5 text-white"><Icon name="logo" /></span>
            <span className="hidden md:inline">Executive Intelligence</span>
          </Link>
          {screensFor(user.areas).map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined} className={`flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm whitespace-nowrap transition ${path === href ? "bg-accent text-white" : "text-muted hover:bg-soft hover:text-ink"}`}>
              <Icon name={label} />
              {label}
            </Link>
          ))}
          <div className="ml-2 flex items-center gap-2 md:mt-auto md:ml-0 md:flex-col md:items-stretch md:border-t md:border-line md:pt-3">
            <p className="hidden text-xs break-all text-muted md:block">{user.email}</p>
            <button className="btn-light whitespace-nowrap" onClick={signOut}>Sign out</button>
          </div>
        </nav>
        <main className="min-w-0 flex-1 space-y-4 p-4 pb-24 md:p-6 md:pb-24">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Filters />
            <div className="ml-auto flex items-center gap-2">
              <CommandBar areas={user.areas} />
              <Notifications key={path} areas={user.areas} />
              <ThemeToggle />
            </div>
          </div>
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
