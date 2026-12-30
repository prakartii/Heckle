import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

for (const theme of ["light", "dark"]) {
  test(`has no detectable accessibility violations, ${theme} theme`, async ({ page }) => {
    // Reduced motion shows every section in its final state.
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript((t) => localStorage.setItem("heckle-theme", t), theme);
    await page.goto("/");
    await expect(page.locator(".bug-card")).toHaveCount(4);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(
      violations.map((v) => `${v.id}: ${v.nodes.slice(0, 4).map((n) => n.target.join(" ") + " " + n.any[0]?.message).join(" | ")}`),
    ).toEqual([]);
  });
}
