"use client";

import { useState } from "react";

import { useFilters, useUser } from "@/components/shell";
import { Card } from "@/components/ui";
import { apiDownload } from "@/lib/api";

const REPORTS: [string, string, string][] = [
  ["overview", "Executive overview", "overview"],
  ["sales", "Sales", "sales"],
  ["workforce", "Workforce", "workforce"],
  ["finance", "Finance", "finance"],
  ["marketing", "Marketing", "marketing"],
  ["publicity", "Publicity", "publicity"],
  ["recommendations", "Recommendations", "overview"],
];

export default function ReportsPage() {
  const user = useUser();
  const { from, to } = useFilters();
  const [problem, setProblem] = useState("");

  async function download(kind: string, format: string) {
    const query = new URLSearchParams({ format, ...(from && { from }), ...(to && { to }) });
    setProblem("");
    try {
      await apiDownload(`/api/v1/reports/${kind}?${query}`);
    } catch (failure) {
      setProblem((failure as Error).message);
    }
  }

  return (
    <>
      <h1 className="text-xl font-semibold">Reports</h1>
      <p className="text-sm text-neutral-600">Each file records its period, filters, generation time and source.</p>
      {problem && <p role="alert" className="text-sm text-red-700">{problem}</p>}
      <Card>
        <ul className="space-y-2">
          {REPORTS.filter(([, , area]) => user.areas.includes(area)).map(([kind, label]) => (
            <li key={kind} className="flex items-center gap-2 text-sm">
              <span className="w-48">{label}</span>
              <button className="btn-light" aria-label={`${label} CSV`} onClick={() => download(kind, "csv")}>CSV</button>
              <button className="btn-light" aria-label={`${label} PDF`} onClick={() => download(kind, "pdf")}>PDF</button>
            </li>
          ))}
        </ul>
      </Card>
    </>
  );
}
