import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("公開デモの主要状態を切り替えられる", async ({ page }) => {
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

  // 固定fixtureだけで成立する公開境界を、表示ではなく実際の通信内容でも保証する
  expect(unexpectedRequests).toEqual([]);
});

test("公開デモに横方向overflowとWCAG A/AA違反がない", async ({ page }) => {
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
