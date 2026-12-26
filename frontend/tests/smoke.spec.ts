import { expect, test } from "@playwright/test";

const health = "**/health/live";

test("shows the title and says when the backend is unreachable", async ({ page }) => {
  await page.route(health, (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Executive Intelligence Dashboard" })).toBeVisible();
  await expect(page.getByText("Backend unavailable")).toBeVisible();
});

test("says when the backend is connected", async ({ page }) => {
  await page.route(health, (route) =>
    route.fulfill({ json: { status: "ok" }, headers: { "access-control-allow-origin": "*" } }),
  );
  await page.goto("/");
  await expect(page.getByText("Backend connected")).toBeVisible();
});
