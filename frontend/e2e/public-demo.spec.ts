import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("switches demo stages without external requests", async ({ page }) => {
  const unexpectedRequests: string[] = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    const isStaticDemoOrigin = url.origin === "http://127.0.0.1:4173";
    if (!isStaticDemoOrigin || url.pathname.startsWith("/api/")) {
      unexpectedRequests.push(request.url());
    }
  });

  await page.goto("/");

  await expect(
    page.getByText("This scripted example uses fictional data"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Discussion" }).click();
  await expect(
    page.getByRole("heading", { name: "Agent discussion" }),
  ).toBeVisible();
  await expect(page.getByText("Critic is working")).toBeVisible();

  await page.getByRole("button", { name: "Decision" }).click();
  await expect(
    page.getByRole("heading", { name: "Decide how to proceed" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Final record" }).click();
  await expect(
    page.getByRole("heading", {
      name: "Should we offer evening consultations online?",
    }),
  ).toBeVisible();
  await expect(
    page
      .getByText(
        "Run an eight-week pilot of evening online consultations with a stopping rule.",
      )
      .first(),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: "Markdown" })).toHaveCount(0);

  // Check actual requests to ensure the demo uses only its bundled data.
  expect(unexpectedRequests).toEqual([]);
});

test("checks the final record for horizontal overflow and axe A/AA violations", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Final record" }).click();

  const hasHorizontalOverflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth >
      document.documentElement.clientWidth,
  );
  expect(hasHorizontalOverflow).toBe(false);

  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(results.violations).toEqual([]);
});

test("changing the display language keeps the draft and selected stage", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const first = page.locator(".brief-editor textarea").first();
  await first.fill("Keep my edits");
  await page.getByRole("button", { name: "日本語" }).press("Enter");
  await expect(page.locator("html")).toHaveAttribute("lang", "ja");
  await expect(first).toHaveValue("Keep my edits");
  await page.getByRole("button", { name: "議論", exact: true }).click();
  await expect(page.getByText("批評担当が作業中です")).toBeVisible();
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.locator("[data-demo-stage]")).toHaveAttribute(
    "data-demo-stage",
    "deliberation",
  );
  await expect(page.getByText("Critic is working")).toBeVisible();
});
