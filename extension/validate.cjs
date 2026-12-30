const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert/strict"),
  vm = require("node:vm");
const read = (f) => fs.readFileSync(path.join(__dirname, f), "utf8");
const m = JSON.parse(read("manifest.json"));
assert.equal(m.manifest_version, 3);
assert(m.name && /^\d+(\.\d+){0,3}$/.test(m.version));
for (const k of ["storage", "scripting", "sidePanel", "activeTab"])
  assert(m.permissions.includes(k));
const files = new Set([
  m.action.default_popup,
  m.side_panel.default_path,
  m.background.service_worker,
  "extract.js",
  ...Object.values(m.icons || {}),
  ...Object.values(m.action.default_icon || {}),
]);
for (const c of m.content_scripts) {
  assert(c.matches.length);
  for (const f of [...c.js, ...c.css]) files.add(f);
}
for (const f of files) {
  const s = read(f);
  assert(s.length, f);
  if (f.endsWith(".js")) new vm.Script(s, { filename: f });
  if (f.endsWith(".html"))
    for (const [, p] of s.matchAll(/(?:src|href)="([^"]+)"/g)) files.add(p);
  if (f.endsWith(".css")) {
    assert.equal(s.split("{").length, s.split("}").length);
    assert(!s.includes("<script"));
    const css = require(
      require.resolve("lightningcss", {
        paths: [path.join(__dirname, "../frontend")],
      }),
    );
    css.transform({ filename: f, code: Buffer.from(s), errorRecovery: false });
  }
}
const extract = (hostname, text) =>
  vm.runInNewContext(read("extract.js"), {
    location: { hostname, href: "https://" + hostname },
    getSelection: () => "",
    document: {
      links: [],
      title: "Offer",
      body: { innerText: text },
      querySelector: () => null,
      querySelectorAll: () => [{ innerText: "￥14 50件起批" }],
    },
  });
const item = extract("detail.1688.com", "毛重 90g 外箱尺寸 52×42×38cm 每箱50");
assert.equal(item.data.weight_kg, 0.09);
assert.equal(item.data.carton, 50);
assert.equal(item.data.height, 38);
assert.equal(item.data.unit_cost, 14);
assert.match(
  extract("sample.org", "procurement@example.com").data.fact,
  /procurement/,
);
console.log("MV3 OK · " + files.size + " assets · 2 extractor fixtures");
