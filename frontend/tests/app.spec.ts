import { expect, type Page, test } from "@playwright/test";

async function signIn(page: Page, name: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(`${name}@example.test`);
  await page.getByLabel("Password").fill("e2e-password-1");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /Executive overview|dashboard$/ })).toBeVisible();
}

const nav = (page: Page) => page.getByRole("navigation", { name: "Main" });

async function open(page: Page, label: string, heading: string) {
  await nav(page).getByRole("link", { name: label, exact: true }).click();
  await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
}

test("signed-out visitors are sent to the sign-in page", async ({ page }) => {
  await page.goto("/finance");
  await expect(page).toHaveURL(/\/login/);
});

test("a wrong password is reported", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill("md@example.test");
  await page.getByLabel("Password").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Wrong email or password")).toBeVisible();
});

test("the MD sees every screen with real data and no errors", async ({ page }) => {
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  await signIn(page, "md");
  await expect(page.getByText("Conversions fell in South India.")).toBeVisible();
  const screens: [string, string, string][] = [
    ["Sales", "Sales and calling", "Cold-calling employees"],
    ["Workforce", "Workforce", "Headcount"],
    ["Finance", "Finance", "Cash position"],
    ["Marketing", "Marketing", "Channel performance"],
    ["Publicity", "Publicity and funding", "Publicity requirements"],
    ["Regions", "Regional intelligence", "All markets"],
    ["Simulator", "What-if simulator", "Proposed monthly budget"],
    ["Recommendations", "Recommendations and approvals", "Evidence, assumptions and limitations"],
    ["Agents", "Agent monitor", "Run history"],
    ["Reports", "Reports", "Executive overview"],
    ["Audit log", "Audit log", "When"],
  ];
  for (const [label, heading, content] of screens) {
    await open(page, label, heading);
    await expect(page.getByRole("main").getByText(content).first()).toBeVisible();
    await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
  }
  expect(problems).toEqual([]);
});

test("sales drills down from company to team to employee", async ({ page }) => {
  await signIn(page, "md");
  await open(page, "Sales", "Sales and calling");
  await page.getByRole("button", { name: "East Sales" }).click();
  const team = page.locator("section", { hasText: "East Sales: people" });
  await team.locator("tbody button").first().click();
  await expect(page.getByText("Outcomes and context matter more than call counts.")).toBeVisible();
});

test("date filters change the figures", async ({ page }) => {
  await signIn(page, "md");
  const calls = page.locator("div[title]", { hasText: "Calls made" });
  const before = await calls.textContent();
  await page.getByLabel("From", { exact: true }).fill("2026-11-01");
  await page.getByLabel("To", { exact: true }).fill("2026-11-30");
  await expect(calls).not.toHaveText(before!);
});

test("choosing a market on the map opens its detail", async ({ page }) => {
  await signIn(page, "md");
  await open(page, "Regions", "Regional intelligence");
  await page.getByRole("button", { name: "South India", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "South India: detail" })).toBeVisible();
});

test("the simulator shows an estimate with assumptions", async ({ page }) => {
  await signIn(page, "md");
  await open(page, "Simulator", "What-if simulator");
  await page.getByLabel("Proposed monthly budget (INR)").fill("5000000");
  await page.getByRole("button", { name: "Estimate" }).click();
  await expect(page.getByText("All figures below are")).toBeVisible();
  await expect(page.getByText("Assumptions and limitations")).toBeVisible();
});

test("the chatbot opens the view with filters and answers", async ({ page }) => {
  await signIn(page, "md");
  await page.getByRole("button", { name: "Ask the dashboard" }).click();
  await page.getByLabel("Your question").fill("Show South region cold callers this month");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page).toHaveURL(/\/sales\?region=SOUTH&from=2026-12-01/);
  await page.getByLabel("Your question").fill("Why did conversions fall last month?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("complementary", { name: "Navigator chat" })).toContainText("South India");
});

test("the MD approves a recommendation", async ({ page }) => {
  await signIn(page, "md");
  await open(page, "Recommendations", "Recommendations and approvals");
  const approve = page.getByRole("button", { name: "Approve" });
  await expect(approve.first()).toBeVisible();
  const waiting = await approve.count();
  await approve.first().click();
  await expect(approve).toHaveCount(waiting - 1);
});

test("a report downloads", async ({ page }) => {
  await signIn(page, "md");
  await open(page, "Reports", "Reports");
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Sales PDF" }).click();
  expect((await download).suggestedFilename()).toMatch(/^sales-.*\.pdf$/);
});

test("a sales manager cannot reach finance", async ({ page }) => {
  await signIn(page, "sales");
  await expect(nav(page).getByRole("link", { name: "Finance" })).toHaveCount(0);
  await page.goto("/finance");
  await expect(page.getByRole("main").getByRole("alert")).toContainText("You do not have access");
});

test("an expired session returns to the sign-in page", async ({ page }) => {
  await signIn(page, "md");
  await page.evaluate(() => {
    sessionStorage.setItem("access", "expired");
    sessionStorage.setItem("refresh", "expired");
  });
  await nav(page).getByRole("link", { name: "Finance", exact: true }).click();
  await expect(page).toHaveURL(/\/login/);
});

test("the chatbot offers a report to download", async ({ page }) => {
  await signIn(page, "md");
  await page.getByRole("button", { name: "Ask the dashboard" }).click();
  await page.getByLabel("Your question").fill("download the sales report as csv");
  await page.getByRole("button", { name: "Send" }).click();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download sales CSV" }).click();
  expect((await download).suggestedFilename()).toMatch(/^sales-.*\.csv$/);
});
