const number = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-IN", { notation: "compact", maximumFractionDigits: 1 });

export const num = (v: number | null | undefined) => (v == null ? "—" : number.format(v));
export const inr = (v: number | null | undefined) => (v == null ? "—" : `₹${number.format(v)}`);
export const short = (v: number) => compact.format(v);
export const pct = (v: number | null | undefined) => (v == null ? "—" : `${number.format(v)}%`);
export const month = (iso: string) =>
  new Date(`${iso.slice(0, 7)}-01T00:00:00`).toLocaleDateString("en-GB", {
    month: "short",
    year: "2-digit",
  });
export const words = (v: string) => v.replaceAll("_", " ");
