import { test, expect, chromium } from "@playwright/test";
import path from "node:path";
test("MV3 registers a service worker and popup", async ({}, info) => {
  const ext = path.resolve("../extension");
  const context = await chromium.launchPersistentContext(
    info.outputPath("profile"),
    {
      channel: "chromium",
      headless: true,
      args: ["--disable-extensions-except=" + ext, "--load-extension=" + ext],
    },
  );
  try {
    const sw =
      context.serviceWorkers()[0] ||
      (await context.waitForEvent("serviceworker", { timeout: 10000 }));
    const tab = await context.newPage();
    await tab.goto(
      "chrome-extension://" + new URL(sw.url()).host + "/panel.html",
    );
    await expect(tab.getByText("读取当前页面")).toBeVisible();
    await expect(tab.getByLabel("工作台地址")).toHaveValue(
      "http://127.0.0.1:8000",
    );
  } finally {
    await context.close();
  }
});
