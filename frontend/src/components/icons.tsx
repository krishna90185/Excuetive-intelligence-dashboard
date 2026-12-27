const PATHS = {
  overview: "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z",
  sales: "M3 17l6-6 4 4 8-8M15 7h6v6",
  workforce: "M9 11a4 4 0 100-8 4 4 0 000 8zM2 21a7 7 0 0114 0M16 3a4 4 0 010 8M22 21a7 7 0 00-5-6.7",
  finance: "M6 4h12M6 9h12M15 4c0 6-4 8-9 8l8 8",
  marketing: "M3 11v3l12 5V5L3 11zM19 9a4 4 0 010 6",
  publicity: "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.500l-5.300 2.900 1.200-6L3.400 9.300l6-.700z",
  regions: "M12 21a9 9 0 100-18 9 9 0 000 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
  simulator: "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0M14 4v4M8 10v4M16 16v4",
  recommendations: "M9 12l2 2 4-4M5 3h14v18l-7-4-7 4z",
  agents: "M7 8h10a3 3 0 013 3v5a3 3 0 01-3 3H7a3 3 0 01-3-3v-5a3 3 0 013-3zM12 8V4M9 13h0M15 13h0",
  reports: "M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 16h7",
  "audit log": "M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6z",
  search: "M11 18a7 7 0 100-14 7 7 0 000 14zM16 16l5 5",
  bell: "M6 16V10a6 6 0 0112 0v6l2 2H4zM10 21h4",
  sun: "M12 16a4 4 0 100-8 4 4 0 000 8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.500 1.500M17.500 17.500L19 19M19 5l-1.500 1.500M6.500 17.500L5 19",
  moon: "M20 14.500A8.500 8.500 0 019.500 4a8.500 8.500 0 1010.500 10.500z",
  bot: "M5 8h14a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2v-8a2 2 0 012-2zM12 8V5M12 5a1.500 1.500 0 100-3 1.500 1.500 0 000 3M8.500 13h.010M15.500 13h.010M9 16.500c1.800 1.200 4.200 1.200 6 0M1 13v3M23 13v3",
  logo: "M4 20V10M10 20V4M16 20v-7M22 20H2",
};

export function Icon({ name, className = "size-4" }: { name: string; className?: string }) {
  return (
    <svg aria-hidden="true" data-icon={name.toLowerCase()} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" className={`shrink-0 ${className}`}>
      <path d={PATHS[name.toLowerCase() as keyof typeof PATHS]} />
    </svg>
  );
}
