import { test, expect } from "@playwright/test";
test("acrylic SKU, DDP preview, share and download", async ({
  page,
  request,
}) => {
  test.skip(
    process.env.STUDIO_WRITE_TEST !== "1",
    "Requires an isolated test database",
  );
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await page.locator('[name="email"]').fill("owner@studio.local");
  await page.locator("[name=password]").fill("Local-Studio-2026");
  await page.getByRole("button", { name: "登录" }).click();
  await page.locator("nav").getByText("选品池").click();
  const name = "Acrylic " + Date.now();
  const values = {
    name,
    moq: "50",
    unit_cost: "14",
    weight_kg: "0.09",
    carton: "50",
    length: "52",
    width: "42",
    height: "38",
    custom: "2",
    inbound: "320",
    market: "45",
  };
  for (const [k, v] of Object.entries(values))
    await page.locator("#editor input[name=" + k + "]").fill(v);
  await page.getByText("保存 SKU").click();
  await expect(page.locator("tbody")).toContainText(name);
  await page.locator("nav").getByText("组套报价").click();
  await page.locator("section select").first().selectOption({ index: 1 });
  await page.locator(".line select").selectOption({ label: name });
  await page.locator(".line input").nth(1).fill("6.8");
  await page.getByPlaceholder("请填写实际买入价").fill("5.38");
  await expect(page.getByText(/净毛利/)).toContainText("4,446.96");
  await page.getByText("生成形式发票").click();
  const url = await page
    .getByText("在线 PI", { exact: true })
    .first()
    .getAttribute("href");
  expect(url).toMatch(/^\/q\//);
  const pdf = await request.get(url + "/pdf");
  expect((await pdf.body()).subarray(0, 4).toString()).toBe("%PDF");
  await page.goto(url!);
  await expect(page.locator("table")).toContainText(name);
  await expect(page.locator("h2")).toContainText("3,400.00");
  expect(errors).toEqual([]);
});
