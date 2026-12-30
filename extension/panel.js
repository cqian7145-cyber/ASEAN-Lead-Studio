const $ = (id) => document.getElementById(id);
const tell = (message) => {
  $("info").textContent = message;
};
const labels = {
  name: "名称",
  website: "原页面",
  city: "城市",
  fact: "选中文本与公开联系信息",
  image: "主图",
  factory_source_url: "货源页",
  moq: "起订量",
  unit_cost: "采购单价",
  tiers: "阶梯价格 JSON",
  weight_kg: "单件毛重 kg",
  length: "长 cm",
  width: "宽 cm",
  height: "高 cm",
  carton: "每箱装量",
};
let sku = false;
chrome.storage.local.get(["base", "token"]).then((v) => {
  if (v.base) $("base").value = v.base;
  $("cfg").open = !v.token;
});
$("side").onclick = async () => {
  const w = await chrome.windows.getCurrent();
  await chrome.sidePanel.open({ windowId: w.id });
};
$("save").onclick = async () => {
  try {
    const url = new URL($("base").value);
    if (
      url.protocol !== "https:" &&
      !["127.0.0.1", "localhost"].includes(url.hostname)
    )
      throw Error("远程服务必须使用 HTTPS");
    if (
      !(await chrome.permissions.request({
        origins: [url.protocol + "//" + url.hostname + "/*"],
      }))
    )
      throw Error("未授权");
    const token = $("token").value.trim();
    if (!token) throw Error("请填写 Token");
    await chrome.storage.local.set({ base: url.origin, token });
    const me = await chrome.runtime.sendMessage({ type: "me" });
    if (me.error) throw Error(me.error);
    $("token").value = "";
    $("cfg").open = false;
    tell("已连接 " + me.name + " · " + me.role);
  } catch (e) {
    tell(e.message);
  }
};
$("inspect").onclick = async () => {
  $("preview").hidden = true;
  try {
    const [tab] = await chrome.tabs.query({
      active: true,
      currentWindow: true,
    });
    if(tab.url && /^https?:\/\/(?:maps\.google\.|(?:www\.)?google\.[^/]+\/maps|maps\.app\.goo\.gl)/i.test(tab.url))
      throw Error("地图页面请改用获客任务的 Place ID 或获授权的结果文件");
    const [r] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      files: ["extract.js"],
    });
    if (!r.result) throw Error("请在普通网页中打开插件");
    sku = r.result.sku;
    $("kind").textContent = sku ? "1688 货源" : "企业线索";
    $("fields").replaceChildren();
    for (const [key, value] of Object.entries(r.result.data)) {
      const label = document.createElement("label"),
        field = document.createElement(
          ["fact", "tiers"].includes(key) ? "textarea" : "input",
        );
      label.textContent = labels[key];
      field.name = key;
      field.value = value;
      field.required = !["image", "city", "fact"].includes(key);
      label.append(field);
      $("fields").append(label);
    }
    $("preview").hidden = false;
    tell("请核实并补全信息后再保存");
  } catch (e) {
    tell(e.message);
  }
};
$("preview").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const data = Object.fromEntries(new FormData(e.currentTarget));
    if (sku) data.tiers = JSON.parse(data.tiers);
    else {
      data.country_code = $("market").value;
      data.via = "Extension";
      data.source = data.website;
    }
    const res = await chrome.runtime.sendMessage({
      type: sku ? "sku" : "lead",
      data,
    });
    if (res.error) throw Error(res.error);
    $("preview").hidden = true;
    tell("已入库 · " + res.name);
  } catch (err) {
    tell(err.message);
  }
};
