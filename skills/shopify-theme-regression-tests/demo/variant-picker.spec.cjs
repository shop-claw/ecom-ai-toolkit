const { test, expect } = require("@playwright/test");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

for (const width of [375, 1280]) {
  test(`cart uses the selected variant at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto(pathToFileURL(path.join(__dirname, "variant-picker.html")).href);
    await page.getByLabel("Size").selectOption({ label: "Medium" });
    await page.getByRole("button", { name: "Add to cart" }).click();
    await expect(page.getByLabel("Added variant")).toHaveText("M-102");
  });
}
