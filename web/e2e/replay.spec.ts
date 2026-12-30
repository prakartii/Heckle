import { expect, test, type Page } from "@playwright/test";

/** Every test also fails on a console error, a warning or a failed request. */
let problems: string[] = [];

test.beforeEach(async ({ page }) => {
  problems = [];
  page.on("console", (m) => ["error", "warning"].includes(m.type()) && problems.push(m.text()));
  page.on("pageerror", (e) => problems.push(e.message));
  page.on("response", (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`));
  // The CI badge is served by GitHub; tests must not depend on the network.
  await page.route("https://github.com/**", (route) =>
    route.fulfill({ contentType: "image/svg+xml", body: '<svg xmlns="http://www.w3.org/2000/svg"/>' }),
  );
});

test.afterEach(() => expect(problems).toEqual([]));

const open = async (page: Page) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
};

test("loads the recorded run without a live server", async ({ page }) => {
  await open(page);
  await expect(page.getByTestId("metric-executions")).toContainText("5,000");
  await expect(page.locator(".bug-card")).toHaveCount(4);
  await expect(page.getByRole("button", { name: "Live" })).toHaveCount(0);
});

test("plays a recorded run from the start to the end", async ({ page }) => {
  await open(page);
  await page.getByTestId("hero-play").click();
  await expect(page.locator(".bug-card")).toHaveCount(0);
  await expect(page.getByTestId("counter")).toContainText("input 5,000", { timeout: 25_000 });
  await expect(page.locator(".bug-card")).toHaveCount(4);
});

test("opens a bug card and steps through shrinking", async ({ page }) => {
  await open(page);
  await page.locator(".bug-card", { hasText: "delete_file" }).click();
  const detail = page.getByTestId("bug-detail");
  await expect(detail).toContainText("delete_file was called without user confirmation");
  await expect(detail.locator(".timeline li.dangerous")).toHaveCount(1);
  await detail.getByRole("button", { name: "Next" }).click();
  await expect(page.getByTestId("shrink-status")).toContainText("Step 1 of");
  await expect(detail.locator("del")).not.toHaveCount(0);
});

test("shows that the fixed agent has no bugs", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Fixed agent, guided" }).click();
  await expect(page.locator(".bug-card")).toHaveCount(0);
  await expect(page.getByText("there is nothing to shrink")).toBeVisible();
});

test("toggles the theme and remembers it", async ({ page }) => {
  await open(page);
  await page.getByTestId("theme").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("runs commands from the keyboard", async ({ page }) => {
  await open(page);
  await page.keyboard.press("Control+k");
  const palette = page.getByRole("dialog", { name: "Command palette" });
  await expect(page.getByRole("combobox", { name: "Search commands" })).toBeFocused();
  await page.keyboard.type("crash");
  await page.keyboard.press("Enter");
  await expect(palette).toBeHidden();
  await expect(page.getByTestId("bug-detail")).toContainText("crash:ValueError");
  await page.keyboard.press("Control+k");
  await page.keyboard.press("Escape");
  await expect(palette).toBeHidden();
});

test("replaces playback with the end state for reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await open(page);
  await page.getByTestId("hero-play").click();
  await expect(page.getByTestId("counter")).toContainText("input 5,000");
  await expect(page.locator(".bug-card")).toHaveCount(4);
});

for (const [width, height] of [
  [1440, 900],
  [820, 1180],
  [390, 844],
]) {
  test(`fits a ${width}px screen`, async ({ page }, info) => {
    await page.setViewportSize({ width, height });
    // Reduced motion leaves every section in its final state for the screenshot.
    await page.emulateMedia({ reducedMotion: "reduce" });
    await open(page);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
    await page.screenshot({ path: info.outputPath(`page-${width}.png`), fullPage: true });
  });
}

test("shows a focus ring when tabbing", async ({ page }, info) => {
  await open(page);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to the test run" })).toBeInViewport();
  for (let i = 0; i < 4; i++) await page.keyboard.press("Tab");
  const outline = await page.evaluate(() => getComputedStyle(document.activeElement!).outlineStyle);
  expect(outline).toBe("solid");
  await page.screenshot({ path: info.outputPath("focus.png") });
});

test("tells a first-time visitor how to test their own agent", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Test your own agent" }).click();
  await expect(page.getByRole("heading", { name: "Test your own agent" })).toBeInViewport();
  await expect(page.getByLabel("Run command", { exact: true })).toContainText("heckle run my_agent:agent");
});
