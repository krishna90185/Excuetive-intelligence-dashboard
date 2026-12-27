/** Screens and who sees them. The backend enforces access; this only decides what to offer. */
export const NAV: [path: string, label: string, area: string][] = [
  ["/overview", "Overview", "overview"],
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

export const screensFor = (areas: string[]) => NAV.filter(([, , area]) => areas.includes(area));

// the navigator service calls the overview "/", which is now the public home page
export const toView = (path: string) => (path === "/overview" ? "/" : path);
export const fromView = (view: string) => (view === "/" ? "/overview" : view);
