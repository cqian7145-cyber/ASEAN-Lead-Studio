/* Run against a disposable server DB only. No live provider calls. */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const url = process.argv[2];
if (!url || !/^http:\/\/127\.0\.0\.1:(?!8765\b)\d+\/$/.test(url))
  throw Error("Use a disposable local test port other than 8765");
(async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.EDGE_PATH ||
      "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    headless: true,
  });
  const page = await browser.newPage({
    viewport: { width: 1400, height: 940 },
    locale: "zh-CN",
  });
  let errors = [],
    step = "";
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("dialog", (d) => d.accept());
  page.setDefaultTimeout(4500);
  let $ = (s) => page.locator(s).first(),
    click = async (s) => {
      await $(s).click();
      await page.locator("#progress").waitFor({ state: "hidden" });
    },
    act = (a, id) =>
      click('[data-act="' + a + '"]' + (id ? '[data-id="' + id + '"]' : "")),
    go = (k) => act("go", k),
    fill = (s, t) => $(s).fill(String(t)),
    txt = (s) => $(s).innerText(),
    sub = (f) => click("#" + f + " button[type=submit]"),
    close = () => act("close"),
    sel = (s, v) => $(s).selectOption(v);
  function mark(s) {
    step = s;
    console.log("Test:", s);
  }
  try {
    await page.goto(url);
    await $("h1").waitFor();
    mark("desktop navigation and mobile overflow");
    for (let width of [1400, 390]) {
      await page.setViewportSize({ width, height: 940 });
      for (let p of [
        "search",
        "building",
        "map",
        "box",
        "msg",
        "trade",
        "crm",
        "chart",
        "auto",
        "settings",
        "radar",
      ]) {
        if (width < 800) await click("button.mobile");
        await go(p);
        let overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - innerWidth,
        );
        assert(overflow < 3, p + " overflow " + overflow);
        assert.equal(errors.length, 0, errors.join("\n"));
      }
    }
    await page.setViewportSize({ width: 1400, height: 940 });
    mark("filters, map, sourcing and margin");
    await act("tab", "2");
    await act("profile");
    await close();
    await act("city", "新加坡");
    assert.match(await txt("main"), /区域分布/);
    await go("box");
    await act("supplier");
    await fill("#supForm [name=name]", "Sample mill");
    await fill("#supForm [name=market]", "39");
    await sub("supForm");
    await act("useSupplier");
    assert.match(await txt("main"), /利润试算/);
    await act("clearDeal");
    assert.match(await txt("#calculation"), /1,700.00/);
    assert.match(await txt("#calculation"), /35.4%/);
    await fill("[name=moq]", 200);
    assert.match(await txt("#calculation"), /低于 MOQ/);
    mark("workspace isolation and local search");
    await act("space");
    await act("chooseSpace", "live");
    await $("h1").waitFor();
    assert.equal(await txt(".metric strong"), "8");
    await go("search");
    await act("example", "新加坡咖啡馆");
    assert.match(await txt("main"), /Luckin Coffee/);
    await go("building");
    await act("add");
    let name = "Audit " + Date.now();
    await fill("#leadForm [name=name]", name);
    await sel("#leadForm [name=city]", "新加坡");
    await sel("#leadForm [name=industry]", "美业用品");
    await sel("#leadForm [name=type]", "批发商");
    await fill("#leadForm [name=website]", "https://audit.example");
    await sub("leadForm");
    mark("contact extraction, evidence verification and dedup");
    await act("enrich");
    await fill(
      "#enrichForm textarea",
      "Our new branch opens in Singapore. Sales@audit.example | +65 6123 4567",
    );
    await sub("enrichForm");
    assert.equal(
      await $("#leadForm [name=email]").inputValue(),
      "Sales@audit.example",
    );
    await sub("leadForm");
    await act("verify");
    assert.match(await txt("dialog"), /人工已核验/);
    await act("talk");
    await fill(
      "#neg textarea",
      "Please quote 500 pcs of 12 oz cups with custom logo by 15 May 2027 to Singapore.",
    );
    await act("parse");
    assert.equal(await $("[name=qty]").inputValue(), "500");
    await act("draft");
    assert.match(await $("[name=output]").inputValue(), /500/);
    await page
      .context()
      .grantPermissions(["clipboard-read", "clipboard-write"]);
    await act("copyDraft");
    let copied = await page.evaluate(() => navigator.clipboard.readText());
    assert.match(copied, /Hello Audit/);
    assert.doesNotMatch(copied, /供应商询价单/);
    await act("logDraft");
    mark("follow-up, order, settlement and analytics");
    await act("draftTrade");
    assert.equal(await $("[name=qty]").inputValue(), "500");
    await sub("quote");
    assert.match(await txt("#quoteText"), /24,000.00/);
    assert.doesNotMatch(await txt("#quoteText"), /成本/);
    await act("markQuote");
    await fill("[name=received]", 24000);
    await fill("[name=paid]", 15678);
    await sub("settle");
    await go("chart");
    await act("weights");
    await fill("[name=w0]", 30);
    await fill("[name=w1]", 30);
    await sub("weightForm");
    assert.match(await txt("main"), /8,322.00/);
    assert.match(await txt("main"), /100.0%/);
    await page.reload();
    await $("h1").waitFor();
    await go("chart");
    assert.match(await txt("main"), /8,322.00/);
    await go("building");
    await act("follow");
    await sel("#followForm [name=stage]", "已拒绝");
    await sel("#followForm [name=reason]", "暂无需求");
    await fill("#followForm textarea", "no");
    await sub("followForm");
    await go("chart");
    assert.match(await txt("main"), /暂无需求/);
    mark("CSV duplicate suppression, export, offline-safe checks");
    await go("building");
    await act("import");
    await $("#fileForm [name=file]").setInputFiles({
      name: "leads.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(
        '企业名称,国家,官网\nFirst,新加坡,https://audit.example\n"Test, Shop",马来西亚,https://shop.example\nBad,马来西亚,javascript:test',
      ),
    });
    await sub("fileForm");
    assert.match(await txt("dialog"), /可导入 1 家，跳过重复 1 家，无效 1 行/);
    await act("csvConfirm");
    let d = page.waitForEvent("download");
    await act("export");
    assert.match((await d).suggestedFilename(), /csv$/);
    await act("quick");
    await fill("#quick", "Test, Shop");
    assert.match(await txt("#quickList"), /Test, Shop/);
    await close();
    assert.deepEqual(errors, []);
    console.log("PASS");
  } catch (e) {
    console.log(
      step,
      errors,
      await txt("#toast"),
      (await txt("body")).slice(-440),
    );
    throw e;
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
