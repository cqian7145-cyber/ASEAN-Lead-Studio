import { test, expect } from "@playwright/test";
test("login, inspect evidence, switch spaces and visit modules", async ({
  page,
}, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await page.locator('[name="email"]').fill("owner@studio.local");
  await page.locator("[name=password]").fill("Local-Studio-2026");
  await page.getByRole("button", { name: "登录" }).click();
  await expect(page.getByRole("heading", { name: "概览" })).toBeVisible();
  await page.locator("nav").getByText("商机雷达").click();
  await expect(page.getByRole("heading", { name: "商机雷达" })).toBeVisible();
  await expect(page.locator(".stats strong").first()).toHaveText("8");
  await page.screenshot({ path: info.outputPath("radar.png") });
  await page.locator("table .link").first().click();
  await expect(page.locator(".drawer")).toContainText("证据快照");
  await page.locator(".drawer .between button").first().click();
  await page.getByLabel("工作空间").selectOption({ label: "演示空间" });
  await expect(page.locator(".stats strong").first()).toHaveText("36");
  for (const name of [
    "客户发现",
    "企业档案",
    "选品池",
    "组套报价",
    "触达队列",
    "销售看板",
    "监测中心",
    "团队设置",
  ]) {
    await page.locator("nav").getByText(name).click();
    await expect(page.locator("h1")).toHaveText(name);
    await expect(page.locator("section").first()).toBeVisible();
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator("nav").getByText("商机雷达").click();
  await expect(page.locator(".map")).toBeVisible();
  await page.screenshot({ path: info.outputPath("mobile.png") });
  expect(errors).toEqual([]);
});
