import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";

test("upload, index, ask, cite, and delete", async ({ page, request }) => {
  const health = await request.get("/api/health/").catch(() => null);
  test.skip(!health || !health.ok(), "The local stack is not running.");

  await page.goto("/documents");
  const fixture = path.join(process.cwd(), "e2e", "fixtures", "sample.pdf");
  await page.locator("input[type=file]").setInputFiles(fixture);
  await expect(page.getByText("Sample Grounding Note")).toBeVisible({ timeout: 15000 });
  await expect(page.getByText("Indexed")).toBeVisible({ timeout: 180000 });

  await page.goto("/chat");
  await page.getByLabel("Question").fill("What limitation do the authors list?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("region", { name: "Sources" }).or(page.getByLabel("Sources"))).toBeVisible({
    timeout: 180000,
  });
  await expect(page.getByRole("button", { name: /p\.\s*2/ })).toBeVisible();
  await page.getByRole("button", { name: /p\.\s*2/ }).click();
  await expect(page.getByRole("dialog")).toBeVisible();

  await page.goto("/documents");
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("button", { name: "Delete" }).last().click();
  await expect(page.getByText("Sample Grounding Note")).toHaveCount(0);

  // Keep the fixture import referenced for readers of the test output.
  expect(readFileSync(fixture).byteLength).toBeGreaterThan(100);
});
