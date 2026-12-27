import { expect, type Page, test } from "@playwright/test";

import { toCsv, sortRows } from "../src/lib/table";

async function signIn(page: Page, name = "md") {
  await page.goto("/login");
  await page.getByLabel("Email").fill(`${name}@example.test`);
  await page.getByLabel("Password").fill("e2e-password-1");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/overview/);
  await expect(page.getByRole("heading", { level: 1, name: /Executive overview|dashboard$/ })).toBeVisible();
}


test("CSV cells are quoted and cannot start a spreadsheet formula", () => {
  expect(toCsv([["Name", "Note"], ['=HYPERLINK("x")', "a,b"], ["-12", "@x"]])).toBe(
    'Name,Note\r\n"\'=HYPERLINK(""x"")","a,b"\r\n-12,\'@x',
  );
});

test("figures sort by value, with blanks last in both directions", () => {
  const rows = ["₹1,20,000", "—", "₹9,000", "45%"];
  expect(sortRows(rows, (r) => r, 1)).toEqual(["45%", "₹9,000", "₹1,20,000", "—"]);
  expect(sortRows(rows, (r) => r, -1)).toEqual(["₹1,20,000", "₹9,000", "45%", "—"]);
});

test("an amount marked as over budget still sorts as a number", () => {
  const rows = ["₹900 over", "₹-5,000", "₹12,000 over", "₹-300"];
  expect(sortRows(rows, (r) => r, 1)).toEqual(["₹-5,000", "₹-300", "₹900 over", "₹12,000 over"]);
});

test("the home page is public and interactive", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (r) => r.url().includes("/api/v1/") && calls.push(r.url()));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "Every department, one decision screen" })).toBeVisible();
  await expect(page.getByText("Sample figures").first()).toBeVisible();
  await page.getByRole("tab", { name: "Finance" }).click();
  await expect(page.getByRole("tabpanel")).toContainText("Cash position");
  await page.getByRole("button", { name: "Publicity agent" }).click();
  await expect(page.getByText("brand reach against target")).toBeVisible();
  await page.getByRole("button", { name: "HR manager" }).click();
  await expect(page.getByRole("list", { name: "Screens for this role" })).toContainText("Workforce");
  await expect(page.getByRole("list", { name: "Screens for this role" })).not.toContainText("Finance");
  expect(calls).toEqual([]);
  await page.getByRole("link", { name: "Sign in" }).first().click();
  await expect(page).toHaveURL(/\/login/);
});

test("a signed-in visitor is offered the dashboard", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  await page.getByRole("link", { name: "Open dashboard" }).first().click();
  await expect(page).toHaveURL(/\/overview/);
});

test("the dark theme is remembered", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: "Switch to dark theme" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);
  await page.reload();
  await expect(page.locator("html")).toHaveClass(/dark/);
});

test("the command bar jumps to a screen and asks a question", async ({ page }) => {
  await signIn(page);
  await page.keyboard.press("Control+k");
  const box = page.getByRole("combobox", { name: "Search screens or ask a question" });
  await box.fill("fin");
  await box.press("Enter");
  await expect(page).toHaveURL(/\/finance/);
  await page.keyboard.press("Control+k");
  await box.fill("Why did conversions fall last month?");
  await box.press("Enter");
  await expect(page.getByRole("complementary", { name: "Navigator chat" })).toContainText("South India");
});

test("the command bar only offers screens the role may open", async ({ page }) => {
  await signIn(page, "sales");
  await page.getByRole("button", { name: "Search", exact: false }).first().click();
  await expect(page.getByRole("option", { name: "Sales" })).toBeVisible();
  await expect(page.getByRole("option", { name: "Finance" })).toHaveCount(0);
});

test("asking for the overview opens it", async ({ page }) => {
  await signIn(page);
  await page.goto("/finance");
  await page.getByRole("button", { name: "Ask the dashboard" }).click();
  await page.getByLabel("Your question").fill("show the overview");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page).toHaveURL(/\/overview/);
});

test("the daily briefing says what needs attention", async ({ page }) => {
  await signIn(page);
  const briefing = page.getByRole("region", { name: "Daily briefing" });
  await expect(briefing).toContainText("Needs attention");
  await expect(briefing).toContainText("Conversions fell in South India");
  await briefing.getByRole("link", { name: /waiting for a decision/ }).click();
  await expect(page).toHaveURL(/\/recommendations/);
});

test("period presets and comparison change what is shown", async ({ page }) => {
  await signIn(page);
  const calls = page.locator("div[title]", { hasText: "Calls made" });
  const before = await calls.textContent();
  await page.getByRole("button", { name: "Last month" }).click();
  await expect(page).toHaveURL(/from=2026-11-01&to=2026-11-30/);
  await expect(calls).not.toHaveText(before!);
  await page.getByLabel("Compare with previous period").check();
  await expect(calls).toContainText("Previous:");
});

test("a chart bar drills into that region", async ({ page }) => {
  await signIn(page);
  const card = page.locator("section", { hasText: "Conversion rate by region" });
  await card.locator(".recharts-bar-rectangle").first().click();
  await expect(page).toHaveURL(/\/sales\?region=/);
});

test("notifications list alerts", async ({ page }) => {
  await signIn(page);
  await page.getByRole("button", { name: /Notifications/ }).click();
  await expect(page.getByRole("dialog", { name: "Notifications" })).toContainText("Conversions fell in South India");
});

test("tables can be searched, sorted and exported", async ({ page }) => {
  await signIn(page);
  await page.goto("/workforce");
  const card = page.locator("section", { hasText: "People (read attendance" });
  const rows = card.locator("tbody tr");
  await expect(rows.nth(5)).toBeVisible();
  const header = card.getByRole("columnheader", { name: "Attendance" });
  await header.getByRole("button").click();
  await expect(header).toHaveAttribute("aria-sort", "ascending");
  const download = page.waitForEvent("download");
  await card.getByRole("button", { name: "Export CSV" }).click();
  expect((await download).suggestedFilename()).toMatch(/\.csv$/);
  await card.getByRole("searchbox").fill("no-such-person");
  await expect(card).toContainText("No rows match");
});

test("a pinned scenario is compared with the next one", async ({ page }) => {
  await signIn(page);
  await page.goto("/simulator");
  const budget = page.getByLabel("Proposed monthly budget (INR)");
  await budget.fill("3000000");
  await page.getByRole("button", { name: "Estimate" }).click();
  await page.getByRole("button", { name: "Pin for comparison" }).click();
  await page.getByRole("slider", { name: "Budget slider" }).fill("6000000");
  await expect(budget).toHaveValue("6000000");
  await page.getByRole("button", { name: "Estimate" }).click();
  await expect(page.getByRole("heading", { name: "Scenario comparison" })).toBeVisible();
});

test("the phone layout has no sideways scrolling", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  const overflow = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  expect(await overflow()).toBeLessThanOrEqual(0);
  await signIn(page);
  await expect(page.getByRole("region", { name: "Daily briefing" })).toBeVisible();
  expect(await overflow()).toBeLessThanOrEqual(0);
});

const DASHBOARDS: [account: string, heading: string, has: string[], lacks: string][] = [
  ["md", "Executive overview", ["Departments", "Monthly revenue and spend"], "Team leaderboard"],
  ["finance", "Finance dashboard", ["Cash position", "Lines over budget"], "Team leaderboard"],
  ["sales", "Sales dashboard", ["Team leaderboard", "Funnel"], "Cash position"],
  ["marketing", "Marketing dashboard", ["Revenue by channel", "Brand reach against target"], "Team leaderboard"],
  ["hr", "People dashboard", ["Open tasks per person by team", "Attendance rate"], "Revenue by channel"],
  ["publicity.manager", "Department dashboard", ["Your people", "Attendance rate"], "Cash position"],
  ["analyst", "Analyst dashboard", ["Funnel", "Revenue by channel"], "Team leaderboard"],
];

for (const [account, heading, has, lacks] of DASHBOARDS) {
  test(`${account} gets their own dashboard`, async ({ page }) => {
    await signIn(page, account);
    await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
    const main = page.getByRole("main");
    for (const text of has) await expect(main.getByText(text).first()).toBeVisible();
    await expect(main.getByText(lacks)).toHaveCount(0);
    await expect(main.getByRole("alert")).toHaveCount(0);
  });
}

test("navigation runs across the top and the MD is greeted", async ({ page }) => {
  await signIn(page);
  const bar = (await page.getByRole("navigation", { name: "Main" }).boundingBox())!;
  const content = (await page.getByRole("main").boundingBox())!;
  expect(bar.width).toBeGreaterThan(bar.height * 4);
  expect(content.y).toBeGreaterThanOrEqual(bar.y + bar.height);
  await expect(page.getByText(/^Good (morning|afternoon|evening)$/)).toBeVisible();
  await expect(page.getByText(/decisions? (is|are) waiting for you/)).toBeVisible();
});

test("the navigator shows a bot symbol on its button and panel", async ({ page }) => {
  await signIn(page);
  const open = page.getByRole("button", { name: "Ask the dashboard" });
  await expect(open.locator("svg[data-icon=bot]")).toBeVisible();
  await open.click();
  await expect(page.getByRole("complementary", { name: "Navigator chat" }).locator("svg[data-icon=bot]").first()).toBeVisible();
});
