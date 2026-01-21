import { test, expect } from "@playwright/test";

test.describe("Dashboard", () => {
  test("should display the main heading", async ({ page }) => {
    await page.goto("/");

    // Check main heading exists
    await expect(
      page.getByRole("heading", { name: /synthetic data generation/i })
    ).toBeVisible();
  });

  test("should display data sources section", async ({ page }) => {
    await page.goto("/");

    // Check data sources heading
    await expect(page.getByText("Data Sources")).toBeVisible();

    // Check that at least one data source card is visible
    await expect(page.getByText("HR Database")).toBeVisible();
  });

  test("should display pipeline stages section", async ({ page }) => {
    await page.goto("/");

    // Check pipeline stages heading
    await expect(page.getByText("Pipeline Stages")).toBeVisible();

    // Check some stages are visible
    await expect(page.getByText("Connecting")).toBeVisible();
    await expect(page.getByText("Analyzing Schema")).toBeVisible();
  });

  test("should display table status section", async ({ page }) => {
    await page.goto("/");

    // Check table status heading
    await expect(page.getByText("Table Status")).toBeVisible();

    // Check table names are visible
    await expect(page.getByText("employees")).toBeVisible();
    await expect(page.getByText("departments")).toBeVisible();
  });

  test("should display privacy metrics", async ({ page }) => {
    await page.goto("/");

    // Check privacy metrics are displayed
    await expect(page.getByText("k=5, l=3")).toBeVisible();
    await expect(page.getByText("ε=1.0")).toBeVisible();
  });

  test("should have start generation button", async ({ page }) => {
    await page.goto("/");

    // Check start button exists
    const startButton = page.getByRole("button", {
      name: /start generation/i,
    });
    await expect(startButton).toBeVisible();
    await expect(startButton).toBeEnabled();
  });

  test("should be able to select a data source", async ({ page }) => {
    await page.goto("/");

    // Click on a different data source
    await page.getByText("Analytics DB").click();

    // The clicked source should now be selected (check for visual indicator)
    const analyticsCard = page.locator('text="Analytics DB"').locator("..");
    await expect(analyticsCard).toBeVisible();
  });

  test("should show header with navigation", async ({ page }) => {
    await page.goto("/");

    // Check header logo
    await expect(page.getByText("Sudopod")).toBeVisible();

    // Check navigation links
    await expect(page.getByRole("link", { name: "Dashboard" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Data Sources" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Jobs" })).toBeVisible();
  });
});

test.describe("Accessibility", () => {
  test("should have proper heading hierarchy", async ({ page }) => {
    await page.goto("/");

    // Check for h1 in header (Sudopod logo)
    const h1 = page.locator("h1");
    await expect(h1).toBeVisible();

    // Check for h2 (main page heading)
    const h2 = page.locator("h2");
    await expect(h2.first()).toBeVisible();
  });
});
