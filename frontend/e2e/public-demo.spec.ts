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

  await expect(page.getByText("完全に架空の固定データ")).toBeVisible();
  await page.getByRole("button", { name: "議論" }).click();
  await expect(
    page.getByRole("heading", { name: "エージェントの議論" }),
  ).toBeVisible();
  await expect(page.getByText("反証担当が処理中です")).toBeVisible();

  await page.getByRole("button", { name: "判断" }).click();
  await expect(
    page.getByRole("heading", { name: "推奨案の判断が必要です" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "最終記録" }).click();
  await expect(
    page.getByRole("heading", { name: "夜間オンライン相談枠の導入判断" }),
  ).toBeVisible();
  await expect(
    page.getByText("停止条件付きで8週間の夜間オンライン相談を試行する").first(),
  ).toBeVisible();
  await expect(page.getByRole("link", { name: "Markdown" })).toHaveCount(0);

  // 固定fixtureだけで成立する公開境界を、表示ではなく実際の通信内容でも保証する
  expect(unexpectedRequests).toEqual([]);
});

test("公開デモに横方向overflowとWCAG A/AA違反がない", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "最終記録" }).click();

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
