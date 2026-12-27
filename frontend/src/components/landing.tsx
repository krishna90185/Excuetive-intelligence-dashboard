"use client";

import Link from "next/link";
import { useState, useSyncExternalStore } from "react";

import { tokens } from "@/lib/api";
import { screensFor } from "@/lib/nav";

import { Icon } from "./icons";
import { ThemeToggle } from "./theme";

const PREVIEWS = {
  Sales: { stats: [["Revenue", "₹4.2 Cr"], ["Calls made", "18,400"], ["Conversion", "6.8%"]], chart: "Leads through the funnel", bars: [["New", 100], ["Contacted", 72], ["Qualified", 41], ["Won", 14]] },
  Finance: { stats: [["Cash position", "₹31 Cr"], ["Spend", "₹2.9 Cr"], ["Over budget", "2 lines"]], chart: "Spend by category", bars: [["Salaries", 100], ["Marketing", 46], ["Technology", 28], ["Office", 17]] },
  Regions: { stats: [["Markets", "7"], ["Best region", "West"], ["Needs attention", "1"]], chart: "Conversion rate by market", bars: [["West", 92], ["North", 81], ["East", 77], ["South", 38]] },
} as const;

const AGENTS = [
  ["Sales", "Finds teams and people whose results have slipped, with the records behind each finding."],
  ["Workforce", "Spots overloaded teams and proposes training or hiring, using work records only."],
  ["Finance", "Flags unusual spending and checks whether each proposal is affordable."],
  ["Marketing", "Compares channels and markets by return and proposes budget changes."],
  ["Publicity", "Tracks brand reach against target and proposes funding where it falls short."],
  ["Executive", "Gathers the other five into one summary for the managing director."],
] as const;

// mirrors the backend's permission table; the backend is what enforces it
const ROLES: [string, string[]][] = [
  ["MD", ["overview", "sales", "workforce", "finance", "marketing", "marketing_spend", "publicity", "audit", "agents"]],
  ["Finance manager", ["overview", "finance", "marketing", "marketing_spend", "publicity", "agents"]],
  ["Sales manager", ["overview", "sales", "agents"]],
  ["Marketing manager", ["overview", "marketing", "marketing_spend", "publicity", "agents"]],
  ["HR manager", ["overview", "workforce", "agents"]],
  ["Department manager", ["overview", "workforce"]],
  ["Analyst", ["overview", "sales", "marketing"]],
];

const DASHBOARDS = [
  "Executive overview: every department, alerts and decisions.",
  "Finance dashboard: cash, lines over budget and affordability checks.",
  "Sales dashboard: funnel, team leaderboard and reviews.",
  "Marketing dashboard: channel revenue, spend and brand reach.",
  "People dashboard: attendance, workload and hiring proposals.",
  "Department dashboard: your own department and its people.",
  "Analyst dashboard: company-wide figures without individual records.",
];

const FEATURES = [
  ["overview", "Daily briefing", "What changed, what needs attention and what is waiting for you."],
  ["search", "Ask or jump", "Press Ctrl K to open any screen or ask a question in plain words."],
  ["simulator", "What-if simulator", "Move a budget slider and compare two scenarios, labelled as estimates."],
  ["recommendations", "People decide", "Agents propose with evidence. Nothing happens until a person approves."],
  ["regions", "Regional map", "Seven markets on one map, each opening into its channels."],
  ["audit log", "Accountable", "Role-based access, with sign-ins and decisions written to an audit log."],
] as const;

const panel = "rounded-2xl border border-line bg-panel shadow-sm";

export function Landing() {
  const [tab, setTab] = useState<keyof typeof PREVIEWS>("Sales");
  const [agent, setAgent] = useState(0);
  const [role, setRole] = useState(0);
  const signedIn = useSyncExternalStore(() => () => {}, () => !!tokens.access, () => false);
  const enter = signedIn ? { href: "/overview", label: "Open dashboard" } : { href: "/login", label: "Sign in" };
  const preview = PREVIEWS[tab];

  return (
    <div className="scroll-smooth">
      <header className="bar sticky top-0 z-20">
        <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3 text-sm">
          <span className="flex items-center gap-2 font-semibold">
            <span className="rounded-lg bg-white/15 p-1.5"><Icon name="logo" /></span>
            <span className="hidden sm:inline">Executive Intelligence</span>
          </span>
          <nav aria-label="Sections" className="ml-auto hidden gap-5 text-white/80 md:flex">
            <a className="hover:text-white" href="#features">Features</a>
            <a className="hover:text-white" href="#agents">Agents</a>
            <a className="hover:text-white" href="#access">Access</a>
          </nav>
          <div className="ml-auto flex gap-2 md:ml-0">
            <ThemeToggle />
            <Link className="rounded-full bg-white px-4 py-1.5 text-sm font-medium text-(--bar) transition hover:brightness-95" href={enter.href}>{enter.label}</Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-24 px-4 py-12 md:py-20">
        <section className="grid items-center gap-10 lg:grid-cols-2">
          <div className="animate-rise space-y-5">
            <p className="text-xs font-semibold tracking-widest text-link uppercase">For finance company leadership</p>
            <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">Every department, one decision screen</h1>
            <p className="text-lg text-muted">Sales, workforce, finance, marketing and publicity in one view, with AI agents that explain what changed and propose what to do next.</p>
            <div className="flex flex-wrap gap-3">
              <Link className="btn !px-5 !py-2.5" href={enter.href}>{enter.label}</Link>
              <a className="btn-light !px-5 !py-2.5" href="#features">See how it works</a>
            </div>
          </div>
          <div className={`${panel} min-w-0 animate-rise p-4`}>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <div role="tablist" aria-label="Preview" className="flex gap-2">
                {(Object.keys(PREVIEWS) as (keyof typeof PREVIEWS)[]).map((name) => (
                  <button key={name} role="tab" aria-selected={tab === name} aria-pressed={undefined} className={`chip ${tab === name ? "!border-accent !bg-accent !text-white" : ""}`} onClick={() => setTab(name)}>{name}</button>
                ))}
              </div>
              <span className="ml-auto text-xs text-muted">Sample figures</span>
            </div>
            <div role="tabpanel" aria-label={tab} key={tab} className="animate-rise space-y-4">
              <dl className="grid grid-cols-3 gap-2">
                {preview.stats.map(([label, value]) => (
                  <div key={label} className="rounded-xl bg-soft p-3">
                    <dt className="text-xs text-muted">{label}</dt>
                    <dd className="text-lg font-semibold">{value}</dd>
                  </div>
                ))}
              </dl>
              <p className="text-sm font-medium">{preview.chart}</p>
              <ul className="space-y-2 text-xs">
                {preview.bars.map(([label, size]) => (
                  <li key={label} className="group flex items-center gap-2">
                    <span className="w-20 shrink-0 text-muted">{label}</span>
                    <span className="h-4 rounded-r bg-(--series-1) transition-all duration-500 group-hover:brightness-125" style={{ width: `${size * 0.6}%` }} />
                    <span className="text-muted opacity-0 group-hover:opacity-100">{size}</span>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-muted">Bars are relative to the largest item (100).</p>
            </div>
          </div>
        </section>

        <section id="features" className="scroll-mt-20 space-y-6">
          <h2 className="text-2xl font-semibold">Built for decisions, not just charts</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map(([icon, title, detail]) => (
              <article key={title} className={`${panel} p-5 transition hover:-translate-y-1 hover:shadow-lg`}>
                <span className="inline-block rounded-lg bg-soft p-2 text-link"><Icon name={icon} className="size-5" /></span>
                <h3 className="mt-3 font-semibold">{title}</h3>
                <p className="mt-1 text-sm text-muted">{detail}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="agents" className="scroll-mt-20 space-y-6">
          <h2 className="text-2xl font-semibold">Six agents, each with one job</h2>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-2">
              {AGENTS.map(([name], i) => (
                <button key={name} className={`${panel} cursor-pointer p-4 text-left text-sm font-medium transition hover:bg-soft ${agent === i ? "!border-accent ring-2 ring-accent" : ""}`} aria-pressed={agent === i} onClick={() => setAgent(i)}>
                  {name} agent
                </button>
              ))}
            </div>
            <div key={agent} aria-live="polite" className={`${panel} animate-rise p-6`}>
              <Icon name="agents" className="size-8 text-link" />
              <h3 className="mt-3 text-lg font-semibold">{AGENTS[agent][0]}</h3>
              <p className="mt-2 text-muted">{AGENTS[agent][1]}</p>
              <p className="mt-4 text-sm text-muted">Every finding lists its evidence, assumptions and limitations.</p>
            </div>
          </div>
        </section>

        <section id="access" className="scroll-mt-20 space-y-6">
          <h2 className="text-2xl font-semibold">A separate dashboard for every role</h2>
          <div className="flex flex-wrap gap-2">
            {ROLES.map(([name], i) => (
              <button key={name} className="chip" aria-pressed={role === i} onClick={() => setRole(i)}>{name}</button>
            ))}
          </div>
          <p key={role} className="animate-rise text-muted">{DASHBOARDS[role]}</p>
          <ul aria-label="Screens for this role" className="flex flex-wrap gap-3">
            {screensFor(ROLES[role][1]).map(([path, label]) => (
              <li key={path} className={`${panel} flex animate-rise items-center gap-2 px-4 py-3 text-sm`}>
                <Icon name={label} className="size-4 text-link" /> {label}
              </li>
            ))}
          </ul>
        </section>
      </main>

      <footer className="border-t border-line py-6 text-center text-xs text-muted">
        A demonstration system running on synthetic data. Only work records are tracked.
      </footer>
    </div>
  );
}
