/** Sorting and export for the figures as they appear on screen. */
const BLANK = new Set(["", "—"]);

const asNumber = (text: string) => {
  const cleaned = text.replace(/ over$|[₹,%×#\s]/g, "");
  return cleaned !== "" && Number.isFinite(Number(cleaned)) ? Number(cleaned) : null;
};

export function sortRows<T>(rows: T[], text: (row: T) => string, direction: 1 | -1): T[] {
  return [...rows].sort((a, b) => {
    const [x, y] = [text(a), text(b)];
    if (BLANK.has(x) || BLANK.has(y)) return Number(BLANK.has(x)) - Number(BLANK.has(y));
    const [m, n] = [asNumber(x), asNumber(y)];
    return direction * (m != null && n != null ? m - n : x.localeCompare(y));
  });
}

export function toCsv(rows: string[][]): string {
  const cell = (value: string) => {
    // a spreadsheet runs cells that start like a formula
    const safe = /^[=+\-@\t\r]/.test(value) && asNumber(value) == null ? `'${value}` : value;
    return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
  };
  return rows.map((row) => row.map(cell).join(",")).join("\r\n");
}

export function saveCsv(name: string, rows: string[][]) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob(["﻿", toCsv(rows)], { type: "text/csv" }));
  link.download = `${name}.csv`;
  link.click();
  URL.revokeObjectURL(link.href);
}
