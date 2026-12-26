import { existsSync } from "node:fs";

import { defineConfig } from "@playwright/test";

const python = existsSync("../backend/.venv/Scripts/python.exe") ? "..\\backend\\.venv\\Scripts\\python.exe" : "python";

export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 20_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: "http://localhost:3100" },
  webServer: [
    {
      command: `${python} ../backend/scripts/e2e_server.py`,
      url: "http://localhost:8100/health/live",
      reuseExistingServer: false,
      timeout: 300_000,
    },
    {
      command: "npm run dev -- --port 3100",
      url: "http://localhost:3100",
      reuseExistingServer: false,
      timeout: 120_000,
      env: { NEXT_PUBLIC_API_URL: "http://localhost:8100" },
    },
  ],
});
