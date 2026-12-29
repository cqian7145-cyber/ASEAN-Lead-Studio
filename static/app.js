"use strict";
const $ = (s) => document.querySelector(s),
  all = (s) => Array.from(document.querySelectorAll(s));
const paths = {
  radar:
    "M21 12a9 9 0 1 1-9-9 M12 7a5 5 0 1 0 5 5 M12 12l8-8 M12 11a1 1 0 1 0 0 2 1 1 0 1 0 0-2",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6",
  building:
    "M3 21h18M5 21V4a1 1 0 0 1 1-1h8v18m0-13h5v13M8 7h2m-2 4h2m-2 4h2m-2 5v-2h2v2",
  map: "M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16",
  box: "M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5m-9 5v10M7 5l9 5",
  msg: "M20 15a3 3 0 0 1-3 3H9l-5 3V7a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3zM8 9h8m-8 4h5",
  trade:
    "M6 3h12a1 1 0 0 1 1 1v17l-4-2-3 2-3-2-4 2V4a1 1 0 0 1 1-1zm2 5h8m-8 4h8m-8 4h4",
  crm: "M3 4h18v16H3zM9 4v16m6-16v16M5 8h2m4 0h2m4 0h2",
  chart: "M3 3v17h18M8 15v-4m5 4V5m5 10V8",
  auto: "M14 2 4 14h7l-1 8 10-12h-7z",
  settings:
    "M9 3h6l.5 2.5 2 1 2.5-.7 2 4-2 1.6v2l2 1.7-2 3.5-2.5-.7-2 1L15 21H9l-.5-2.2-2-1-2.5.8-2-3.7 2-1.6v-2L2 9.7l2-4 2.5.7 2-1zM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  down: "M6 9l6 6 6-6",
  right: "M9 6l6 6-6 6",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  plus: "M5 12h14M12 5v14",
  bell: "M4 17h16l-2-3V9a6 6 0 1 0-12 0v5zM10 20q2 3 4 0",
  x: "M6 6l12 12M6 18 18 6",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2",
  star: "M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4-6 4z",
  menu: "M3 6h18M3 12h18M3 18h18",
  spark:
    "M10 5q1 9 8 9-7 1-8 8-1-7-8-8 7 0 8-9zm8-3q0 4 4 4-4 0-4 4 0-4-4-4 4 0 4-4",
  pin: "M20 10q0 5-8 12-8-7-8-12a8 8 0 0 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  download: "M4 15v5h16v-5M12 3v12m-5-5 5 5 5-5",
  edit: "M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4",
  sliders:
    "M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0m6 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  refresh: "M20 10a8 8 0 1 0-1 6M20 4v6h-6",
  grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zm10 0h6v6h-6z",
  link: "M14 4h6v6m0-6L10 14M9 5H4v15h15v-5",
  check: "M4 13l5 5L20 6",
  user: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21a8 7 0 0 1 16 0",
  target:
    "M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0m-5 0a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  calendar: "M4 5h16v16H4zM4 10h16M8 3v4m8-4v4",
  copy: "M8 8h12v13H8zM5 16H3V3h12v2",
};
const icon = (n, w = 18, fill = false) =>
  `<svg width="${w}" height="${w}" viewBox="0 0 24 24" fill="${fill ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[n]}"/></svg>`;
const esc = (t) =>
  String(t ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const money = (n) =>
  Number(n).toLocaleString("zh-CN", {
    maximumFractionDigits: 2,
    minimumFractionDigits: 2,
  });
const yuan = (n) => "¥" + money(n),
  pct = (x, y) => (y ? ((100 * x) / y).toFixed(1) + "%" : "—");
const online =
  location.protocol !== "file:" &&
  !document.querySelector("meta[name=offline]");
const storage = (() => {
  try {
    window.localStorage.getItem("aseanSpace");
    return window.localStorage;
  } catch {
    return {
      getItem: () => null,
      setItem: () => {
        throw Error("当前窗口没有存储权限，请下载后用本机浏览器打开");
      },
    };
  }
})();
let space = storage.getItem("aseanSpace") === "live" ? "live" : "demo",
  db,
  version,
  conf = {},
  jobs = [],
  inbox = [],
  page = "radar",
  chosen = "",
  busy = false,
  locked = false,
  timer;
let filters = {},
  tab = 0,
  order = "时间优先",
  area = "",
  radarIndustry = "",
  lastPlan = null,
  candidates = [],
  queryText = "",
  readFrom = "",
  watchItem = 0;
let deal = {},
  neg = {},
  supplierPick = "",
  provider = storage.getItem("modelProvider") || "DEEPSEEK",
  model = storage.getItem("studioModel") || "";
const nav = {
  radar: "商机雷达",
  search: "客户发现",
  building: "企业档案",
  map: "市场地图",
  box: "反向选品",
  msg: "谈判助手",
  trade: "报价与订单",
  crm: "销售跟进",
  chart: "销售复盘",
  auto: "自动监测",
  settings: "系统设置",
};
const btn = (act, t, i = "", cls = "", id = "") =>
  `<button type="button" class="${cls}" data-act="${act}" data-id="${esc(id)}">${i ? icon(i, 16) : ""}${esc(t)}</button>`;
const ib = (act, i, title, id = "", extra = "") =>
  `<button type="button" data-act="${act}" data-id="${esc(id)}" class="ico ${extra}" title="${esc(title)}" aria-label="${esc(title)}">${icon(i, 18, extra === "saved")}</button>`;
const opts = (arr, val) =>
  arr
    .map((a) => {
      let [v, t] = Array.isArray(a) ? a : [a, a];
      return `<option value="${esc(v)}" ${v === val ? "selected" : ""}>${esc(t)}</option>`;
    })
    .join("");
const sel = (k, arr, v = "", label = "") =>
  `<select name="${k}" id="${k}" aria-label="${esc(label || k)}">${opts(arr, v)}</select>`;
const field = (k, l, v = "", kind = "text", attrs = "") =>
  `<label>${esc(l)}${kind === "area" ? `<textarea name="${k}" ${attrs}>${esc(v)}</textarea>` : Array.isArray(kind) ? sel(k, kind, v, l) : `<input name="${k}" value="${esc(v)}" type="${kind}" ${attrs}>`}</label>`;
const num = (k, l, v = 0, int = false) =>
  field(
    k,
    l,
    v,
    "number",
    `required min="${k === "qty" ? 1 : 0}" step="${int ? "1" : "any"}"`,
  );
const link = (u, t) =>
  safeUrl(u)
    ? `<a href="${esc(safeUrl(u))}" target="_blank" rel="noopener noreferrer">${esc(t)} ${icon("link", 13)}</a>`
    : "";
const tag = (s, c = "") => `<span class="tag ${c}">${esc(s)}</span>`;
const sig = (l) =>
  tag(
    l.signal,
    [
      "orange",
      "blue",
      "green",
      "purple",
      "blue",
      "green",
      "orange",
      "purple",
      "blue",
      "",
    ][signals.indexOf(l.signal)] || "",
  );
const empty = (t, a = "") =>
  `<div class="empty">${icon("radar", 29)}<p>${esc(t)}</p>${a}</div>`;
const card = (t, html, actions = "", cls = "") =>
  `<section class="card ${cls}"><div class="ch"><h2>${t}</h2><div class="actions">${actions}</div></div>${html}</section>`;
const table = (cols, rows) =>
  rows.length
    ? `<div class="scroll"><table><thead><tr>${cols.map((x) => "<th>" + x + "</th>").join("")}</tr></thead><tbody>${rows.map((r) => "<tr>" + r.map((c) => "<td>" + c + "</td>").join("") + "</tr>").join("")}</tbody></table></div>`
    : empty("暂无符合条件的记录");
const head = (desc, acts = "") =>
  `<div class="heading"><div><h1>${nav[page]}</h1><p>${desc}</p></div><div class="actions">${acts}</div></div>`;
const formData = (id) => Object.fromEntries(new FormData($(id)));
const get = (id) => db.leads.find((l) => l.id === id);
const selected = () => get(chosen) || db.leads.find(eligible) || db.leads[0];
const pick = (id = "customer", v = selected()?.id) =>
  sel(
    id,
    db.leads.map((l) => [l.id, l.name]),
    v,
    "选择企业",
  );
const logo = (l) => {
  let n = db.leads.indexOf(l),
    a = l.name.split(/\s+/).filter((s) => s !== "&");
  return `<span class="logo c${Math.max(n, 0) % 8}">${esc((a[0][0] + (a[1]?.[0] || "")).toUpperCase())}</span>`;
};
const company = (l) =>
  `<button type="button" class="company" data-act="profile" data-id="${l.id}">${logo(l)}<span><b>${esc(l.name)}</b><small>${esc(l.city || l.country)} · ${esc(l.industry || "待分类")}</small></span></button>`;
const rate = (l) =>
  `<strong class="rate ${score(l) < 75 ? "low" : ""}">${score(l)}<small> 分</small></strong>`;
const submit = (t = "保存") =>
  `<button class="primary" type="submit">${esc(t)}</button>`;
const note = (s) => `<div class="note">${s}</div>`;
function toast(msg) {
  let el = $("#toast");
  ($("#dialog").open ? $("#dialog") : document.body).appendChild(el);
  el.textContent = msg;
  el.className = "show";
  clearTimeout(timer);
  timer = setTimeout(() => (el.className = ""), 4000);
}
function modal(title, content, wide = false) {
  document.body.appendChild($("#toast"));
  let d = $("#dialog");
  d.className = wide ? "wide" : "";
  d.innerHTML = `<div class="ch"><h2 id="modalTitle">${esc(title)}</h2>${ib("close", "x", "关闭")}</div><div class="inside">${content}</div>`;
  if (!d.open) d.showModal();
  d.scrollTop = 0;
  d.querySelector(".inside").scrollTop = 0;
}
function closeDialog() {
  $("#dialog").close();
}
async function api(route, p = {}) {
  if (!online) throw Error("请用启动脚本打开完整工作台以连接外部服务");
  let r = await fetch("/api/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Studio": "1" },
    body: JSON.stringify({ ...p, space }),
  });
  let j = await r.json();
  if (!r.ok) {
    if (r.status === 409) locked = true;
    throw Error(j.error || "本机服务异常");
  }
  return j;
}
async function loadData() {
  let data;
  if (online) {
    let r = await api("state");
    version = r.version;
    data = r.data;
    conf = await api("config");
    await sync();
  } else data = JSON.parse(storage.getItem("studio-" + space) || "null");
  db = data || initData(space === "demo");
  weights = db.weights || baseWeights;
  if (!data && online) await save();
  chosen = selected()?.id || "";
}
async function save() {
  if (locked) throw Error("数据版本有冲突，请刷新此页");
  if (online) version = (await api("save", { data: db, version })).version;
  else storage.setItem("studio-" + space, JSON.stringify(db));
}
async function sync(p = {}) {
  if (online) {
    let a = await api("jobs", p);
    jobs = a.jobs;
    inbox = a.inbox;
  }
}
async function run(fn) {
  if (busy) return;
  busy = true;
  $("#progress").hidden = false;
  let before = db ? JSON.stringify(db) : "",
    rev = version;
  try {
    await fn();
  } catch (e) {
    if (before && version === rev) {
      db = JSON.parse(before);
      weights = db.weights || baseWeights;
    }
    toast(e.message);
    if (locked)
      modal(
        "工作区已更新",
        note("另一窗口已更新数据，本次未覆盖。刷新后再录入。") +
          btn("reload", "刷新", "refresh", "primary"),
      );
  } finally {
    busy = false;
    $("#progress").hidden = true;
  }
}
function shell() {
  let side = `<div class="brand"><img src="icon.svg" width="36" height="36" alt=""><div>Lead Studio<small>ASEAN</small></div></div>`;
  Object.keys(nav).forEach((k, i) => {
    if (i === 10) return;
    if ([0, 4, 8].includes(i))
      side += `<div class="group">${{ 0: "商机开发", 4: "交易管理", 8: "运营分析" }[i]}</div>`;
    side += `<button class="nav ${page === k ? "active" : ""}" data-act="go" data-id="${k}">${icon(k, 19)}${nav[k]}${k === "crm" && db.leads.some(due) ? "<em>" + db.leads.filter(due).length + "</em>" : ""}</button>`;
  });
  $("#side").innerHTML =
    side +
    `<div class="bottom"><button class="nav ${page === "settings" ? "active" : ""}" data-act="go" data-id="settings">${icon("settings")}系统设置</button>
<button class="identity" data-act="space"><span class="avatar">白</span><span><b>小白</b><small>${online ? "本地工作台" : "离线单页"}</small></span>${icon("down", 15)}</button></div>`;
  $("#bar").innerHTML =
    `<div class="crumb">${ib("menu", "menu", "打开导航", "", "mobile")}<span>工作台</span>${icon("right", 14)}<b>${nav[page]}</b></div>
<div class="toolbar"><button class="global" data-act="quick">${icon("search", 16)}<span>搜索企业、产品...</span><kbd>Ctrl K</kbd></button>
<button class="switch" data-act="space"><i class="dot ${space === "demo" ? "amber" : ""}"></i>${space === "demo" ? "演示空间" : "实战空间"}${icon("down", 14)}</button><span class="bell">${ib("notifications", "bell", "消息与跟进")}${inbox.length + db.leads.filter(due).length ? "<i></i>" : ""}</span></div>`;
}
function render() {
  shell();
  $("#main").innerHTML = {
    radar,
    search: discover,
    building: directory,
    map: market,
    box: sourcing,
    msg: negotiation,
    trade: trade,
    crm: crm,
    chart: analytics,
    auto: automation,
    settings,
  }[page]();
  if (page === "trade" && $("#quote")) recalc();
  document.title = nav[page] + " · ASEAN Lead Studio";
}
function go(k, id = "") {
  if (id) chosen = id;
  if (page === "msg" && $("#neg"))
    neg = { ...formData("#neg"), lead: $("#customer")?.value };
  if (k === "msg" && neg.lead && neg.lead !== selected()?.id) neg = {};
  if (k === "trade" && deal.lead && deal.lead !== selected()?.id) deal = {};
  page = k;
  closeDialog();
  document.body.classList.remove("opened");
  render();
  window.scrollTo(0, 0);
}
function spark(list, i) {
  let now = Date.parse(day()),
    values = Array.from(
      { length: 15 },
      (_, j) =>
        list.filter(
          (l) => Date.parse(l.created) <= now - (14 - j) * 2 * 86400000,
        ).length,
    );
  let hi = Math.max(...values),
    lo = Math.min(...values);
  let pts = values.map((v, j) => [
    j * 7,
    hi === lo ? 24 : 31 - ((v - lo) / (hi - lo)) * 25,
  ]);
  let path = pts
    .map(([x, y], j) =>
      j ? `C${x - 4} ${pts[j - 1][1]} ${x - 3} ${y} ${x} ${y}` : `M0 ${y}`,
    )
    .join(" ");
  return `<svg viewBox="0 0 100 40" class="spark"><title>近 28 天收录的当前组企业累计数</title><defs><linearGradient x2="0" y2="1" id="grad${i}"><stop stop-color="currentColor" stop-opacity=".23"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs><path d="${path} L98 40H0Z" fill="url(#grad${i})"/><path stroke="currentColor" stroke-width="2" fill="none" d="${path}"/></svg>`;
}
function metrics() {
  let L = db.leads;
  return (
    '<div class="metrics">' +
    [
      ["目标企业", "building", L, "家"],
      ["高价值商机", "target", L.filter(high), "家"],
      ["待跟进客户", "clock", L.filter(due), "家"],
      [
        "正在洽谈",
        "msg",
        L.filter((l) => ["已回复", "已询价", "已报价"].includes(l.stage)),
        "家",
      ],
    ]
      .map(
        ([t, ic, ls, unit], i) =>
          `<button data-act="metric" data-id="${i}" class="metric m${i}"><div><span>${icon(ic, 17)}</span>${t}</div><div class="counts"><strong>${ls.length}</strong>${spark(ls, i)}</div></button>`,
      )
      .join("") +
    "</div>"
  );
}
function feed() {
  let rows = db.leads.filter(
    (l) =>
      eligible(l) &&
      (!tab || (tab === 1 && high(l)) || (tab === 2 && l.star)) &&
      (!radarIndustry || l.industry === radarIndustry),
  );
  rows.sort((a, b) =>
    order === "评分优先"
      ? score(b) - score(a)
      : b.created.localeCompare(a.created) || score(b) - score(a),
  );
  let tabs = ["全部动态", "高价值", "已收藏"]
    .map((t, i) => btn("tab", t, "", tab === i ? "current" : "", i))
    .join("");
  return card(
    "商机动态",
    `<div class="tabs">${tabs}${sel("sort", ["时间优先", "评分优先"], order, "排序")}</div><div class="feed">` +
      (rows
        .map(
          (l) =>
            `<article><button class="entry" data-act="profile" data-id="${l.id}">${logo(l)}<span class="entrytext"><span class="line"><b>${esc(l.name)}</b>${sig(l)}</span><span class="summary">${esc(l.fact || "待补充经营信号与公开来源")}</span><small>${icon("pin", 13)} ${esc(l.city || l.country)} <i></i> ${esc(l.industry || "待分类")} <i></i> ${l.created === day() ? "今日收录" : esc(l.created.slice(5)) + " 收录"}</small></span>${rate(l)}</button>${ib("star", "star", l.star ? "取消收藏" : "收藏商机", l.id, l.star ? "saved" : "")}</article>`,
        )
        .join("") ||
        empty(
          "没有匹配的商机",
          btn("go", "发现客户", "search", "", "search"),
        )) +
      "</div>",
    sel(
      "radarIndustry",
      [["", "全部行业"], ...industries],
      radarIndustry,
      "筛选行业",
    ),
    "feedCard",
  );
}
function mapSvg(list, large = false) {
  let east = list.some((l) => ["古晋", "亚庇"].includes(l.city)),
    w = large ? 730 : 390,
    h = large ? 430 : 255;
  let scale = east ? w / 23.6 : Math.min(h / 7.6, w / 10),
    cx = east ? 108.4 : 102.22,
    cy = 3.48;
  let xy = ([x, y]) => [w / 2 + (x - cx) * scale, h / 2 + (cy - y) * scale];
  let land = LAND.map(
    (poly) =>
      "M" +
      poly
        .map((p) =>
          xy(p)
            .map((x) => x.toFixed(1))
            .join(" "),
        )
        .join("L") +
      "Z",
  ).join("");
  let markup = `<svg class="geo" role="img" aria-label="新马城市分布，点击城市圆点筛选" viewBox="0 0 ${w} ${h}"><rect width="100%" height="100%" fill="#e4f2f7"/><path d="${land}" fill="#f8faf6" stroke="#c4dcd9" stroke-width=".8"/>`;
  let path = (pts) =>
    pts.map((p, i) => (i ? "L" : "M") + xy(p).join(" ")).join(" ");
  if (!east)
    markup += `<path d="${path([
      [100.1, 6.7],
      [100.35, 6.5],
      [100.9, 6.25],
      [101.11, 5.69],
      [101.86, 5.9],
      [102.1, 6.24],
    ])}" stroke="#c1d6d1" stroke-dasharray="3 2" fill="none"/>`;
  for (let [loc, t] of [
    [[102.5, 4.83], "马 来 西 亚"],
    [[99.1, 1.5], "印 度 尼 西 亚"],
    [[106.2, 3.65], "南 海"],
    [[99.6, 6.98], "泰 国"],
  ]) {
    let [x, y] = xy(loc);
    if (!east) markup += `<text x="${x}" y="${y}" class="country">${t}</text>`;
  }
  for (let [c, coord] of Object.entries(cities)) {
    let count = list.filter((l) => l.city === c).length;
    if (!count) continue;
    let [x, y] = xy(coord),
      r = Math.min(11, 4 + Math.sqrt(count) * 1.4);
    let offset = {
      吉隆坡: [13, -6],
      新加坡: [10, 20],
      雪兰莪: [-13, 14],
      新山: [13, -4],
      槟城: [-12, 3],
      马六甲: [-12, 12],
      怡保: [12, 0],
    }[c] || [12, -8];
    let color = area === c ? "#ef8e38" : c === "新加坡" ? "#558be5" : "#008979";
    markup += `<g role="button" tabindex="0" data-act="city" data-id="${c}" transform="translate(${x},${y})"><title>${c} · ${count} 家</title><circle r="${r * 2.2}" fill="${color}" opacity=".13"/><circle r="${r * 1.45}" fill="${color}" opacity=".19"/><circle r="${r}" stroke="#fff" stroke-width="2" fill="${color}"/><text text-anchor="${offset[0] < 0 ? "end" : "start"}" x="${offset[0]}" y="${offset[1]}">${c}${large ? " " + count : ""}</text></g>`;
  }
  return markup + "</svg>";
}
function tasks(list) {
  return list.length
    ? list
        .map(
          (l) =>
            `<div class="task">${company(l)}${btn("follow", l.due < day() ? "已逾期" : l.due === day() ? "今天" : l.due.slice(5), "", l.due < day() ? "late" : "subtle", l.id)}</div>`,
        )
        .join("")
    : empty(
        "今天没有到期的跟进任务",
        btn("go", "安排跟进", "calendar", "", "crm"),
      );
}
function radar() {
  let L = db.leads,
    ds = L.filter(due).sort((a, b) => a.due.localeCompare(b.due));
  return (
    head(
      "追踪企业经营变化，发现值得跟进的采购机会。",
      btn("add", "录入企业", "plus") +
        btn("go", "发现客户", "search", "primary", "search"),
    ) +
    metrics() +
    `<div class="columns radar">${feed()}<div class="stack">${card("市场分布", mapSvg(L) + `<div class="legend">${["马来西亚", "新加坡"].map((c, i) => `<span><i class="dot ${i ? "blue" : ""}"></i>${c}<b>${L.filter((l) => l.country === c).length}</b></span>`).join("")}</div>`, ib("go", "arrow", "查看市场地图", "map"), "mapcard")}${card('今日跟进 <span class="bubble">' + ds.length + "</span>", tasks(ds.slice(0, 5)), ib("go", "arrow", "查看销售跟进", "crm"))}</div></div>`
  );
}

function directory() {
  let f = filters,
    L = db.leads
      .filter(
        (l) =>
          (!f.q ||
            [l.name, l.product, l.email, l.fact, l.city, l.type]
              .join(" ")
              .toLowerCase()
              .includes(f.q.toLowerCase())) &&
          (!f.ind || f.ind === l.industry) &&
          (!f.stage || f.stage === l.stage) &&
          (!f.city || f.city === l.city) &&
          (!f.country || f.country === l.country) &&
          (!f.metric ||
            [
              () => true,
              high,
              due,
              (l) => stages.slice(2, 5).includes(l.stage),
              (l) => l.star,
              (l) => !l.verified,
            ][+f.metric](l)),
      )
      .sort((a, b) => score(b) - score(a));
  window.filtered = L;
  return (
    head(
      "共 " + L.length + " 家企业，按产品匹配、采购潜力和证据质量排序。",
      btn("import", "导入 CSV", "plus") +
        btn("export", "导出 CSV", "download") +
        btn("add", "录入企业", "plus", "primary"),
    ) +
    `<form class="tools" id="filters"><input name="q" placeholder="搜索名称、产品或地区" value="${esc(f.q)}">${sel("country", [["", "全部市场"], "新加坡", "马来西亚"], f.country)}${sel("city", [["", "全部城市"], ...Object.keys(cities)], f.city)}${sel("ind", [["", "全部行业"], ...industries], f.ind)}${sel("stage", [["", "全部阶段"], ...stages], f.stage)}${sel(
      "metric",
      [
        ["", "全部企业"],
        ["1", "高价值"],
        ["2", "待跟进"],
        ["3", "洽谈中"],
        ["4", "已收藏"],
        ["5", "待核验"],
      ],
      f.metric,
    )}${submit("筛选")}${btn("reset", "重置")}</form>` +
    card(
      "企业清单",
      table(
        ["企业 / 市场", "类型", "公开商务渠道", "核验", "阶段", "评分", "操作"],
        L.map((l) => [
          company(l),
          esc(l.type),
          esc(l.email || l.phone || l.whatsapp || host(l.form) || "待补全"),
          l.verified ? tag("已核验", "green") : tag("待核验"),
          tag(l.stage),
          rate(l),
          ib("edit", "edit", "编辑", l.id) +
            ib("follow", "calendar", "记录跟进", l.id),
        ]),
      ),
    )
  );
}
function market() {
  let f = filters,
    base = db.leads.filter(
      (l) =>
        (!f.ind || f.ind === l.industry) &&
        (!f.country || f.country === l.country),
    );
  let ls = base.filter((l) => !area || l.city === area),
    names = [...new Set(base.map((l) => l.city || "待定位"))];
  let rows = names.map((c) => {
    let s = base.filter((l) => (l.city || "待定位") === c),
      n = funnel(s);
    return [
      btn("city", c, "", area === c ? "subtle" : "plain", c),
      s.length,
      s.filter((l) => l.stage !== "待开发").length,
      s.filter((l) => channel(l) && l.verified).length,
      pct(s.filter(high).length, s.length),
      s.filter((l) => l.type === "竞争对手").length,
      n.inquiry,
      pct(n.won, n.contacted),
    ];
  });
  if (area === "待定位") ls = base.filter((l) => !l.city);
  return (
    head(
      "按城市汇总样本，圆点大小代表收录数量。位置为城市中心，不代表门店地址。",
      sel("mapCountry", [["", "全部市场"], "新加坡", "马来西亚"], f.country) +
        sel("mapInd", [["", "全部行业"], ...industries], f.ind) +
        btn("city", "全部城市"),
    ) +
    `<div class="columns market">${card("区域分布", mapSvg(base, true) + note("底图 Natural Earth · " + base.filter((l) => !cities[l.city]).length + " 家无已知城市坐标。" + link("https://www.openstreetmap.org/copyright", "OSM 数据 © OpenStreetMap contributors · ODbL")))}${card(esc(area || "所有城市") + " · " + ls.length + " 家", '<div class="miniList">' + (ls.map((l) => '<div class="task">' + company(l) + rate(l) + "</div>").join("") || empty("没有企业")) + "</div>")}</div>` +
    card(
      "市场表现",
      table(
        [
          "地区",
          "总数",
          "已开发",
          "核验有渠道",
          "高价值占比",
          "竞对",
          "询价",
          "成交 / 已开发",
        ],
        rows,
      ),
    )
  );
}
function sourceOf(l, k) {
  if (!l[k]) return "";
  return (
    (l.history || []).find((v) => v[k] === l[k] && safeUrl(v.source))?.source ||
    l.source
  );
}
function profile(id) {
  let l = get(id);
  chosen = id;
  let reasons = factorNames;
  let logs = db.events.filter((v) => v.lead === id).reverse();
  modal(
    l.name,
    `<div class="between">${company(l)}${rate(l)}${ib("star", "star", "收藏", id, l.star ? "saved" : "")}${btn("edit", "编辑", "edit", "", id)}</div>
<div class="actions">${sig(l)}${tag(l.type)}${tag(l.stage, "blue")}${tag(l.verified ? "人工已核验" : "待人工核验", l.verified ? "green" : "orange")}</div>
<h3>经营事实与来源</h3><p class="prose">${esc(l.fact || "暂无已记录的信息")}</p>
<small>${esc(l.via)} · 收录 ${esc(l.created)} · 事件日期 ${esc(l.eventDate || "未注明")}</small>
<p>${link(l.source, "核对来源")}　${link(l.website, "企业网站")}　${link(l.form, "商务表单")}</p>
<dl>${[
      ["商务邮箱", l.email, "email"],
      ["企业电话", l.phone, "phone"],
      ["WhatsApp", l.whatsapp, "whatsapp"],
      ["下次跟进", l.due, ""],
    ]
      .map(
        ([k, v, f]) =>
          `<div><dt>${k}</dt><dd>${esc(v || "—")} ${f && v ? link(sourceOf(l, f), "依据") : ""}</dd></div>`,
      )
      .join("")}</dl>
<div class="actions">${btn("enrich", "补全资料", "refresh", "", id)}${btn("verify", l.verified ? "撤回核验" : "确认已核验", "check", "", id)}${btn("watch", "监测网页", "radar", "", id)}</div>
<h3>匹配评分</h3>${weightedParts(l)
      .map((v, i) => bar(reasons[i], v, weights[i]))
      .join("")}
<small>高价值要求 80 分以上、有来源与商务渠道，且未拒绝、非竞对。权重可在复盘中调整。</small><h3>采购假设 · 需向买方确认</h3>${note(esc(hypothesis(l)))}<div class="actions">${(products[l.industry] || []).map((p) => tag(p, "green")).join("")}</div>
<p class="prose" id="ana">${esc(l.analysis || "")}</p>${btn("analyze", "AI 分析公开资料", "spark", "", id)}
<h3>沟通记录</h3>${logs.length ? logs.map((v) => `<details><summary>${esc(v.date)}　${esc(v.stage)} · ${esc((v.text || v.reason || "更新").slice(0, 34))}</summary><p class="prose">${esc(v.text)} ${esc(v.reason)}</p></details>`).join("") : "<p>还没有沟通记录</p>"}
${(l.history || []).length ? "<details><summary>往期来源快照</summary>" + l.history.map((v) => `<p>${esc(v.date)} ${link(v.source, "来源")} ${esc(v.fact)}　${esc([v.email, v.phone, v.whatsapp].filter(Boolean).join(" / "))}</p>`).join("") + "</details>" : ""}
<div class="foot">${btn("sourceFor", "选品", "box", "", id)}${btn("talk", "谈判", "msg", "", id)}${btn("quoteFor", "报价", "trade", "", id)}${btn("follow", "记录跟进", "plus", "primary", id)}</div>`,
  );
}
function bar(t, n, max) {
  return `<div class="bar"><span>${esc(t)}</span><div><i style="width:${max ? Math.min(100, (100 * n) / max) : 0}%"></i></div><b>${n} / ${max}</b></div>`;
}
function hypothesis(l) {
  let advice = {
    采购公告: "先核对公告有效期、规格、投标资格和收货城市。",
    新店开业: "先确认开业日期、首批用量和门店能否独立采购。",
    连锁扩张: "先问总部是否统一采购，再确认各门店交付批次。",
    渠道匹配: "核对现有代理的排他条款，询问缺少的规格和样品要求。",
    新品上线: "询问新品的定制尺寸、上市时间及首批数量。",
    渠道招募: "先区分对方是在招代理还是寻找供货商。",
    行业展会: "核对展会排期，询问样品与现场展示计划。",
    电商开店: "询问分批补货、独立包装和标签需求。",
  };
  return (
    (l.industry
      ? l.type +
        "可能需要" +
        (l.product || products[l.industry]?.[0] || "相关商品") +
        "。"
      : "先确认经营范围。") +
    (advice[l.signal] || "先确认采购负责人、数量和预算，再决定是否打样。") +
    (l.stage === "已拒绝" ? " 已拒绝，停止主动跟进。" : "")
  );
}
let editing = null;
function editLead(l = newLead()) {
  editing = l;
  modal(
    get(l.id) ? "编辑企业档案" : "录入企业",
    `<form id="leadForm"><div class="grid2">${field("name", "企业名称 *", l.name, "text", 'required maxlength="140"')}${field("type", "企业类型", l.type, roles)}
${field("country", "市场", l.country, ["马来西亚", "新加坡"])}${field("city", "城市", l.city, [["", "待确认"], ...Object.keys(cities)])}
${field("industry", "行业", l.industry, [["", "待分类"], ...industries])}${field("product", "建议切入产品", l.product)}
${field("website", "企业官网", l.website, "url")}${field("form", "商务咨询页", l.form, "url")}
${field("email", "公开商务邮箱", l.email, "email")}${field("phone", "商务电话", l.phone)}${field("whatsapp", "WhatsApp 商务号", l.whatsapp)}${field("source", "证据来源 URL", l.source, "url")}
${field("signal", "经营信号", l.signal, signals)}${field("eventDate", "事件日期（未知请留空）", l.eventDate, "date")}</div>
${field("fact", "经营事实及对应依据", l.fact, "area", 'maxlength="5000"')}
${note("请核对公司名称、地区与渠道是否属于同一企业。搜索条件和推测不能作为验证依据。保存更改后请重新核验。")}
<div class="foot">${get(l.id) ? btn("removeLead", "移除企业", "", "danger", l.id) : ""}${submit("保存企业")}</div></form>`,
  );
}
function mergeLead(l) {
  let old = get(l.id);
  if (old) {
    l.history = [
      ...(old.history || []),
      {
        date: day(),
        fact: old.fact,
        source: old.source,
        email: old.email,
        phone: old.phone,
        whatsapp: old.whatsapp,
      },
    ];
    l.verified = false;
    l.analysis = "";
    Object.assign(old, l);
  } else db.leads.unshift(l);
  chosen = l.id;
}
function candidate(r, p) {
  let t = r.content || "",
    info = contacts(t),
    data = plan((r.title || "") + " " + t);
  let industry = data.industry || p.industry || "",
    city = data.city || p.city || "",
    country =
      city === "新加坡"
        ? "新加坡"
        : city
          ? "马来西亚"
          : data.country || p.country || "马来西亚";
  return newLead({
    name: (r.title || host(r.url)).split(/ \|| – | - /)[0].slice(0, 140),
    city,
    country,
    industry,
    type: data.type || p.type || "待确认",
    product: recommend(industry, t),
    fact: t.slice(0, 1500),
    email: r.email || info.email,
    phone: r.phone || info.phone,
    whatsapp: info.whatsapp,
    website: safeUrl(r.website),
    signal: detect(t),
    source: safeUrl(r.url),
    via: r.via + " · 候选，地区与行业待核",
  });
}
function discover() {
  let p = lastPlan;
  let sites = [
    ["新加坡黄页", "https://listing.yellowpages.com.sg/"],
    ["中华总商会", "https://www.sccci.org.sg/corporate-members-directory"],
    ["Bizfile", "https://www.bizfile.gov.sg/"],
    [
      "MATRADE",
      "https://www.matrade.gov.my/en/source-from-malaysia/directories",
    ],
    ["SSM", "https://www.ssm-einfo.my/"],
    ["SIAL 展会", "https://www.sialfooddrinksmalaysia.com/exhibitors-list/"],
  ];
  return (
    head(
      "用一句话描述目标客户。先预览搜索计划，再选择是否联网。",
      btn("import", "导入名单", "download") + btn("add", "录入企业", "plus"),
    ) +
    card(
      "自然语言搜索",
      `<form id="searchForm" class="pad">${field("goal", "", queryText, "area", 'required maxlength="350" placeholder="帮我找吉隆坡有官网和公开联系方式的美甲用品批发商"')}
<div class="between wrap"><div class="actions">${["吉隆坡美甲用品批发商", "新加坡咖啡馆", "马来西亚家具进口商", "槟城普拉提"].map((q) => btn("example", q, "", "chip", q)).join("")}</div><div class="actions">${btn("aiPlan", "AI 解析", "spark")}${submit("生成搜索计划")}</div></div></form>`,
    ) +
    (p
      ? card(
          "搜索计划",
          `<div class="pad"><div class="actions">${[
            p.country,
            p.city,
            p.industry,
            p.type,
            p.web ? "需官网" : "",
            p.contact ? "需公开渠道" : "",
          ]
            .filter(Boolean)
            .map((s) => tag(s, "green"))
            .join("")}</div>
<form id="webSearch">${["en", "zh", "ms"].map((k, i) => field(k, ["英语", "中文", "马来语"][i], p[k], "text", "required")).join("")}
<div class="tools">${sel(
            "sourceType",
            [
              ["TAVILY", "Tavily 搜索"],
              ["SEARX", "SearXNG"],
              ["OSM", "OSM 城市商户"],
            ],
            p.provider || (!conf.TAVILY && p.city ? "OSM" : "TAVILY"),
          )}${sel(
            "lang",
            [
              ["en", "英语"],
              ["zh", "中文"],
              ["ms", "马来语"],
              ["all", "三语分别搜索"],
            ],
            p.lang,
          )}${sel("count", ["5", "10", "20"], p.count || "10")}${submit("联网搜索")}${btn("trackQuery", "定时搜索", "clock")}</div></form>
${note("每种语言单独请求。OSM 按城市中心约 6 公里和行业检索，不筛选企业类型。目录条目需复核，公开渠道可在录入前补全。")}
<div class="actions">${link("https://www.google.com/search?q=" + encodeURIComponent(p.en), "人工搜索")}　${(p.country === "新加坡" ? sites.slice(0, 3) : p.country ? sites.slice(3) : sites).map(([t, u]) => link(u, t)).join("　")}</div></div>`,
          btn("copyPlan", "复制计划", "copy"),
        )
      : "") +
    (candidates.length
      ? card(
          "待审核候选 · " + candidates.length,
          `<div class="pad">${candidates.map((l, i) => `<section class="result"><div class="between wrap"><b>${esc(l.name)}</b>${sig(l)}${dup(db.leads, l) ? tag("疑似重复", "orange") : rate(l)}</div><p>${esc(l.fact.slice(0, 230))}</p><small>${esc(l.via)}　${esc(l.email || l.phone || "待补充公开渠道")}</small><div class="actions">${link(l.source, "原始来源")}${btn("readCandidate", "读取获准页面", "refresh", "", i)}${btn("review", "核对并录入", "plus", "subtle", i)}</div></section>`).join("")}</div>`,
        )
      : "") +
    (p
      ? card(
          "已收录的匹配企业",
          table(
            ["企业", "类型", "信号", "评分"],
            db.leads
              .filter((l) => localMatches(l, p))
              .sort((a, b) => score(b) - score(a))
              .map((l) => [company(l), esc(l.type), sig(l), rate(l)]),
          ),
        )
      : card(
          "查找渠道",
          '<div class="pad"><div class="actions">' +
            sites.map(([t, u]) => link(u, t)).join("　") +
            "</div>" +
            note(
              "规则模式覆盖新马两国和四个行业。复杂目标可用已配置的模型生成三语计划。授权名录可通过 CSV 导入，官网资料可粘贴补全。",
            ) +
            "</div>",
        ))
  );
}
let pendingLead = null;
function enrich(l) {
  pendingLead = l;
  modal(
    "补全企业资料",
    `<form id="enrichForm">${field("url", "来源页 URL", l.source || l.website, "url", "required")}${field("body", "粘贴官网原文，或选择下方服务读取", "", "area", 'rows="7"')}
<div class="tools">${sel(
      "reader",
      [
        ["TAVILY", "Tavily Extract"],
        ["FIRECRAWL", "Firecrawl"],
      ],
      conf.FIRECRAWL ? "FIRECRAWL" : "TAVILY",
    )}${btn("fetchUrl", "读取页面", "refresh")}</div>
${note("仅处理允许读取的企业网页。在线读取会将该 URL 发送给所选服务。建议依次检查 Contact、About、Wholesale 页面。")}<div class="foot">${submit("提取渠道与经营信号")}</div></form>`,
  );
}
function recordWatch(l = null) {
  let p = lastPlan || {},
    form = $("#webSearch") ? formData("#webSearch") : {};
  modal(
    l ? "监测官网变化" : "定时搜索商机",
    `<form id="watchForm" data-id="${l?.id || ""}">${field("title", "任务名称", l?.name || p.zh || "商机监测", "text", "required")}
${l ? field("url", "获准监测的页面", l.source || l.website, "url", "required") : field("query", "搜索词", form[form.lang] || form.en || p.en || "", "text", "required")}
${field("provider", "服务", l ? (conf.FIRECRAWL ? "FIRECRAWL" : "TAVILY") : form.sourceType, l ? ["TAVILY", "FIRECRAWL"] : ["TAVILY", "SEARX"])}
${field("hours", "间隔（小时）", "24", ["1", "6", "12", "24", "48", "168"])}${note("创建后会立即检查，随后在本机服务运行时定时执行。会消耗所选服务额度。变化内容需人工确认，不会自动写入客户档案。")}<div class="foot">${submit("启用监测")}</div></form>`,
  );
}

function sourcing() {
  let l = selected(),
    L = db.leads.filter(eligible);
  let list = [
    ...new Set([
      ...Object.values(products).flat(),
      ...db.suppliers.map((s) => s.product),
      ...L.map((x) => x.product).filter(Boolean),
    ]),
  ]
    .map((p) => {
      let exact = L.filter((a) => a.product === p),
        potential = L.filter(
          (a) => products[a.industry]?.includes(p) || a.product === p,
        );
      let demand = exact.filter((a) =>
        ["已询价", "已报价", "已成交"].includes(a.stage),
      );
      let ss = db.suppliers.filter((s) => s.product === p);
      return {
        p,
        exact,
        potential,
        demand,
        ss,
        rank: exact.length + potential.length * 0.2 + demand.length * 3,
      };
    })
    .sort((a, b) => b.rank - a.rank);
  let product = supplierPick || l?.product || list[0].p,
    group = list.find((v) => v.p === product) || list[0];
  return (
    head(
      "从已有客户的经营信号推断商品机会，再用实际询价和供应商报价验证。",
      btn("supplier", "添加供应商", "plus", "primary"),
    ) +
    card(
      "反向选品",
      `<div class="pad">${l ? `<div class="tools">${pick()}${tag(l.industry)}${tag(l.type)}</div><p>${esc(hypothesis(l))}</p>` : ""}
<div class="actions">${list.map((a) => btn("product", a.p + " · " + a.potential.length, "", a.p === product ? "subtle" : "chip", a.p)).join("")}</div>
${note("数字为可能适配该商品的企业数。排序综合同业覆盖、主推产品和销售进展，不能当成客户已确认的采购量。")}</div>`,
    ) +
    card(
      esc(product) + " · 供应商比较",
      table(
        [
          "供应商",
          "单价 / 定制",
          "起订量",
          "单件运费",
          "交期",
          "参考售价",
          "预估毛利率",
          "操作",
        ],
        group.ss
          .sort(
            (a, b) =>
              +a.unit +
              +a.custom +
              +a.freight -
              (+b.unit + +b.custom + +b.freight),
          )
          .map((s) => [
            esc(s.name) +
              " " +
              link(s.source, "货源") +
              "<small>" +
              esc(s.note) +
              "</small>",
            yuan(s.unit) + " / " + yuan(s.custom),
            esc(s.moq),
            yuan(s.freight),
            esc(s.days) + " 天",
            yuan(s.market),
            +s.market
              ? pct(s.market - s.unit - s.custom - s.freight, s.market)
              : "—",
            ib("supplier", "edit", "修改供应商", s.id) +
              btn("useSupplier", "带入报价", "", "subtle", s.id),
          ]),
      ) +
        note(
          "金额均为人民币。参考毛利未计其他费用，需进入报价核算。1688 仅打开选定商品的找货页面，价格由你核实后录入。",
        ),
      link(
        "https://s.1688.com/selloffer/offer_search.htm?keywords=" +
          encodeURIComponent(product),
        "去 1688 找货",
      ),
    ) +
    card(
      "匹配客户 · " + group.potential.length + " 家",
      table(
        ["企业", "依据", "信号", "销售进度", "下一步"],
        group.potential.map((c) => [
          company(c),
          esc(c.product === product ? "档案主推" : "行业关联"),
          sig(c),
          tag(c.stage),
          btn("talkProduct", "准备沟通", "", "subtle", c.id),
        ]),
      ),
    )
  );
}
function supplier(s) {
  let v = s || {
    id: uid(),
    product: supplierPick || selected()?.product || "美甲刷套装",
  };
  modal(
    s ? "编辑供应商" : "添加供应商",
    `<form id="supForm" data-id="${v.id}"><div class="grid2">${field("name", "供应商名称", v.name, "text", "required")}${field("product", "供货商品", v.product, "text", "required")}${num("unit", "采购价 / 件 ¥", v.unit)}${num("moq", "起订量", v.moq || 1, true)}${num("custom", "定制成本 / 件 ¥", v.custom)}${num("freight", "物流 / 件 ¥", v.freight)}${num("market", "当地同款售价（折合 ¥）", v.market)}${num("days", "预计交期（天）", v.days, true)}</div>${field("source", "货源链接", v.source, "url")}${field("note", "联系人、报价日期与样品备注", v.note, "area")}<div class="foot">${s ? btn("delSupplier", "移除", "", "danger", s.id) : ""}${submit()}</div></form>`,
  );
}
function none() {
  return (
    head("从第一家目标企业开始。") +
    empty("还没有客户", btn("add", "录入企业", "plus", "primary"))
  );
}
function negotiation() {
  let l = selected();
  if (!l) return none();
  let p = neg.product || l.product;
  return (
    head("将买方来信转成需求清单、供应商询价单和下一轮沟通草稿。", pick()) +
    `<form id="neg"><div class="columns equal">${card(
      "买方来信与需求",
      '<div class="pad">' +
        (eligible(l)
          ? ""
          : note("客户已拒绝或被标记为竞争对手，停止主动开发。")) +
        field(
          "input",
          "来信原文 · 英语 / 马来语 / 中文",
          neg.input,
          "area",
          'rows="6" placeholder="粘贴来信，首次开发可留空"',
        ) +
        '<div class="actions">' +
        btn("parse", "提取需求", "sliders") +
        (space === "demo" ? btn("sample", "试用询价样例") : "") +
        '</div><div class="grid2">' +
        field("product", "产品", p) +
        field("qty", "数量", neg.qty, "number", 'min="1"') +
        field("spec", "尺寸、材质或定制", neg.spec) +
        field("deadline", "交期", neg.deadline) +
        field("destination", "交付地点", neg.destination) +
        field("language", "回复语言", neg.language || "English", [
          "English",
          "Bahasa Melayu",
          "中文",
        ]) +
        "</div>" +
        field("template", "话术标签", neg.template || "需求确认", [
          "需求确认",
          "样品提案",
          "产品介绍",
          "报价跟进",
        ]) +
        '<div class="actions">' +
        btn("draft", "生成规则草稿", "edit") +
        btn("aiReply", "AI 翻译与回信", "spark", "primary") +
        "</div></div>",
    )}${card(
      "谈判草稿",
      `<div class="pad">${field("output", "可编辑 · 审阅后再手动使用", neg.output, "area", 'rows="17" placeholder="本地规则可生成中英马三语模板。自由文本翻译及复杂需求分析请连接模型。"')}
${note("模型会收到本次来信、产品和公开摘要。确认数量、样品费、交期、运费及付款条件后再使用。工作台不会自动发送。")}<div class="actions">${btn("copyDraft", "仅复制客户回信", "copy")}${btn("logDraft", "保存至档案", "star")}${btn("draftTrade", "带入报价", "trade", "primary")}</div></div>`,
    )}</div></form>`
  );
}
const english = [
  "Nail brush sets",
  "Manicure organizers",
  "Acrylic swatch holders",
  "Custom paper bags",
  "Coffee cup sleeves",
  "Takeaway cup carriers",
  "Resistance band sets",
  "Grip socks",
  "Gym bags",
  "Acrylic display stands",
  "Custom price tags",
  "Tabletop signs",
];
const malay = [
  "Set berus kuku",
  "Bekas alat kuku",
  "Rak sampel warna",
  "Beg kertas tersuai",
  "Sarung cawan kopi",
  "Pemegang cawan",
  "Set jalur rintangan",
  "Stoking antislip",
  "Beg sukan",
  "Rak paparan akrilik",
  "Tag harga",
  "Papan tanda meja",
];
function trans(p, lan) {
  let j = Object.values(products).flat().indexOf(p);
  return (
    (lan === "English" ? english[j] : lan === "Bahasa Melayu" ? malay[j] : p) ||
    p
  );
}
function draft(l, n) {
  let { qty, spec, deadline, destination, language, product, template } = n;
  let p = trans(product, language),
    cn = n.input ? "感谢来信。" : "您好，想了解贵司采购计划。",
    sample = template === "样品提案";
  let s = `需求摘录（请复核）\n数量　${qty || "未注明"}\n规格　${spec || "未注明"}\n交期　${deadline || "未注明"}\n地点　${destination || "未注明"}\n\n供应商询价单\n请报 ${product || "待定产品"}，数量 ${qty || "待确认"}，规格 ${spec || "待确认"}，送至 ${destination || "待确认"}，目标交期 ${deadline || "待确认"}。请列出阶梯价、MOQ、样品费、定制费、包装尺寸、重量、生产周期和运费。\n\n风险提示\n未确认库存、样品和运费前，不承诺交期或到岸价。\n\n客户草稿\n`;
  let item = [qty, p].filter(Boolean).join(" ");
  let msg =
    language === "English"
      ? `Hello ${l.name} team,\n\n${n.input ? "Thank you for your inquiry." : "May I ask who handles sourcing for your business?"} ${sample ? "Would you like to review sample options for" : "I would like to discuss"} ${item || "your next order"}${sample ? "?" : "."} Could you confirm ${qty ? "the final volume" : "the quantity"}, specifications, delivery postcode and target arrival date? I can then check the minimum order, customization costs and shipping options.\n\nBest regards`
      : language === "Bahasa Melayu"
        ? `Salam pasukan ${l.name},\n\n${n.input ? "Terima kasih atas pertanyaan anda." : "Bolehkah saya menghubungi pegawai pembelian anda?"} Saya ingin membincangkan ${sample ? "pilihan sampel untuk " : ""}${item || "pesanan anda"}. Boleh sahkan kuantiti, spesifikasi, poskod penghantaran dan tarikh penerimaan yang dikehendaki? Saya akan menyemak kuantiti minimum, kos penyesuaian dan pilihan penghantaran.\n\nTerima kasih.`
        : `${l.name} 团队，${cn}\n关于 ${item}，${sample ? "是否希望先确认样品？" : ""}烦请确认数量、规格、收货邮编及期望到货日期，我会据此核对起订量、定制费用和运费。谢谢。`;
  return s + msg;
}
function trade() {
  let l = selected();
  if (!l) return none();
  let t = {
    product: l.product || "",
    qty: 100,
    unit: 20,
    freight: 8,
    other: 3,
    price: 48,
    fx: 1,
    moq: 1,
    currency: "CNY",
    ...deal,
  };
  return (
    head(
      "采购与费用按人民币录入，销售报价可使用客户币种。默认数字用于试算。",
      pick(),
    ) +
    `<div class="columns"><section class="card"><div class="ch"><h2>报价明细</h2>${btn("clearDeal", "重置", "refresh")}</div><form id="quote" class="pad"><div class="grid2">${field("product", "产品名称", t.product, "text", "required")}${field("supplier", "供应商", t.supplier)}${num("qty", "订单数量", t.qty, true)}${num("moq", "最低起订量", t.moq, true)}${num("unit", "采购单价 ¥", t.unit)}${num("custom", "单件定制 ¥", t.custom)}${num("freight", "单件物流 ¥", t.freight)}${num("other", "单件其他 ¥", t.other)}${num("fixed", "固定费用合计 ¥", t.fixed)}${num("duty", "税费合计 ¥", t.duty)}${num("fee", "交易手续费 %", t.fee)}${num("buffer", "汇损预留 %", t.buffer)}${field("currency", "报价币种", t.currency, ["CNY", "SGD", "MYR", "USD"])}${num("fx", "每单位外币折合人民币", t.fx)}${num("price", "单件销售报价（所选币种）", t.price)}${field("valid", "报价有效期", t.valid || day(7), "date", "required")}</div>${field("terms", "对外条款（交付、付款、有效条件）", t.terms, "text", 'placeholder="待双方书面确认"')}<div class="foot">${submit("保存报价草案")}</div></form></section>${card("利润试算", '<div class="pad" id="calculation"></div>', "", "estimate")}</div>` +
    card(
      "报价与订单记录",
      table(
        [
          "编号 / 日期",
          "企业",
          "产品 × 数量",
          "预计销售额",
          "预计毛利",
          "状态",
          "实收利润",
          "操作",
        ],
        db.quotes.map((t) => [
          esc(t.id) + "<small>" + esc(t.date) + "</small>",
          esc(get(t.lead)?.name),
          esc(t.product) + " × " + esc(t.qty),
          yuan(calc(t).rev),
          yuan(calc(t).profit),
          tag(t.status, "blue"),
          t.status === "已结算" ? yuan(t.received - t.paid) : "—",
          btn("quoteDetail", "查看", "", "subtle", t.id),
        ]),
      ),
    )
  );
}
function quoteForm() {
  let v = formData("#quote");
  if (v.currency === "CNY") v.fx = "1";
  return v;
}
function recalc() {
  let box = $("#calculation"),
    v = quoteForm();
  $("#quote [name=fx]").readOnly = v.currency === "CNY";
  if (v.currency === "CNY") $("#quote [name=fx]").value = "1";
  try {
    let a = calc(v);
    box.innerHTML = `<p>预计订单毛利润</p><strong class="total ${a.profit < 0 ? "red" : ""}">${yuan(a.profit)}</strong><div class="breakdown">${[
      ["预计销售额", yuan(a.rev)],
      ["需采购数量", a.purchase],
      ["订单总成本", yuan(a.cost)],
      ["单件综合成本", yuan(a.per)],
      ["手续费与汇损", yuan(a.variable)],
      ["预计毛利率", a.margin.toFixed(1) + "%"],
      ["保本单价", v.currency + " " + money(Math.ceil(a.floor * 100) / 100)],
    ]
      .map(
        ([k, x]) => `<div class="between"><span>${k}</span><b>${x}</b></div>`,
      )
      .join(
        "",
      )}</div>${note((a.purchase > +v.qty ? "低于 MOQ，已将多采购的产品及定制费用全部计入本单。" : "") + (a.profit < 0 ? "该报价预计亏损。" : "") + "汇率手动填写。未录入的税费、售后等支出不会自动计入。")}`;
  } catch (e) {
    box.textContent = e.message;
  }
}
function quoteDetail(id) {
  let q = db.quotes.find((v) => v.id === id),
    l = get(q.lead),
    a = calc(q);
  let text = `QUOTATION  ${q.id}\n${q.date}    Valid through ${q.valid || "to be confirmed"}\nTo  ${l.name}\n\n${trans(q.product, "English")}   × ${q.qty}\nUnit price   ${q.currency} ${q.price}\nTotal   ${q.currency} ${money(q.price * q.qty)}\n\n${q.terms || "Delivery, payment and specifications subject to written confirmation."}`;
  modal(
    "报价与订单",
    tag(q.status, "green") +
      `<pre id="quoteText">${esc(text)}</pre><div class="actions">${btn("copyQuote", "复制对外报价", "copy")}${btn("quoteFile", "导出报价", "download", "", q.id)}${btn("reuse", "重新试算", "refresh", "", id)}</div>
<h3>内部核算</h3><p>预计总成本 ${yuan(a.cost)}　毛利润 ${yuan(a.profit)}</p>` +
      (q.status === "已结算"
        ? note(
            "已结算 · 实际利润 " +
              yuan(q.received - q.paid) +
              "　实收 " +
              yuan(q.received) +
              "　成本 " +
              yuan(q.paid),
          )
        : q.status === "草案"
          ? btn("markQuote", "已人工发出，记录报价", "check", "primary", id)
          : `<form id="settle" data-id="${id}"><div class="grid2">${num("received", "实际收款 ¥", "")}${num("paid", "全部实际成本 ¥", "")}</div><div class="foot">${submit("确认成交并结算")}</div></form>`),
  );
}
function event(l, stage, text, extra = {}) {
  let e = {
    id: uid(),
    lead: l.id,
    date: day(),
    stage,
    text,
    product: l.product,
    template: "未标记",
    ...extra,
  };
  db.events.push(e);
  if (stages.includes(stage)) l.stage = stage;
  if (["已拒绝", "已成交"].includes(stage)) l.due = "";
  return e;
}
function follow(id) {
  let l = get(id);
  modal(
    "跟进 · " + l.name,
    `<form id="followForm" data-id="${id}"><div class="grid2">${field("stage", "销售阶段", l.stage, stages)}${field("due", "下次跟进", l.due, "date")}${field("template", "开发话术", "未标记", ["未标记", "需求确认", "样品提案", "产品介绍", "报价跟进"])}${field("product", "沟通产品", l.product)}${field("reason", "拒绝原因", "", ["", "价格偏高", "已有供应商", "交期不符", "起订量过高", "暂无需求", "要求停止联系", "其他"])}${field("channel", "沟通渠道", "Email", ["Email", "WhatsApp", "LinkedIn", "Instagram", "Messenger", "官网表单", "电话", "其他"])}</div>${field("text", "沟通内容与下一步", "", "area", "required")}${note("拒绝或成交后清除待跟进提醒。成交金额与实际成本请在报价记录中结算。")}<div class="foot">${submit("保存跟进")}</div></form>`,
  );
}
function crm() {
  return (
    head(
      "每列按下次跟进日期排序。点击企业看记录，点击日历更新进度。",
      btn("notifications", "到期提醒", "bell") +
        btn("add", "录入企业", "plus", "primary"),
    ) +
    `<div class="board">${stages
      .map((s, i) => {
        let ls = db.leads
          .filter((l) => l.stage === s)
          .sort((a, b) => (a.due || "z").localeCompare(b.due || "z"));
        return `<div class="lane"><h3>${tag(s, ["", "blue", "purple", "orange", "blue", "green", ""][i])} ${ls.length}</h3>${ls.map((l) => `<section class="card pad">${company(l)}<p>${esc(l.product || "待选品")}</p><div class="between"><small class="${due(l) ? "red" : ""}">${esc(l.due || "未安排")}</small>${ib("follow", "calendar", "记录跟进", l.id)}</div></section>`).join("")}</div>`;
      })
      .join("")}</div>`
  );
}

function funnel(ls) {
  let m = new Map(ls.map((l) => [l.id, new Set([l.stage])]));
  db.events.forEach((e) => m.get(e.lead)?.add(e.stage));
  let n = (...ss) =>
    [...m.values()].filter((set) => ss.some((s) => set.has(s))).length;
  return {
    contacted: n(...stages.slice(1)),
    reply: n("已回复", "已询价", "已成交", "已拒绝"),
    inquiry: n("已询价"),
    quoted: n("已报价"),
    won: n("已成交"),
    valid: ls.filter((l) => l.verified && channel(l) && l.type !== "竞争对手")
      .length,
  };
}
function groupBy(list, f) {
  let m = new Map();
  for (let x of list) {
    let k = f(x) || "未标注";
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(x);
  }
  return [...m];
}
let dimension = "industry";
function analytics() {
  let L = db.leads,
    n = funnel(L),
    orders = db.quotes.filter((q) => q.status === "已结算"),
    quotes = db.quotes.filter((q) => q.status !== "草案"),
    profit = orders.reduce((v, q) => v + q.received - q.paid, 0);
  let groups = groupBy(L, (l) => {
    let h = db.events.filter(
      (e) => e.lead === l.id && stages.slice(1).includes(e.stage),
    );
    return dimension === "template"
      ? h.find((e) => e.template && e.template !== "未标记")?.template
      : dimension === "product"
        ? h.filter((e) => e.product).at(-1)?.product || l.product
        : l[dimension];
  });
  let stats = groups
    .map(([k, s]) => [k, s, funnel(s)])
    .sort(
      (a, b) =>
        b[2].reply / (b[2].contacted || 1) - a[2].reply / (a[2].contacted || 1),
    );
  let best = stats.find((a) => a[2].contacted >= 5 && a[2].reply > 0);
  let reject = groupBy(
    db.events.filter((e) => e.stage === "已拒绝"),
    (e) => e.reason,
  ).sort((a, b) => b[1].length - a[1].length);
  return (
    head(
      "按企业去重统计销售进展，按报价单核算转化和实收利润。",
      btn("weights", "调整评分", "sliders") +
        btn("budget", "获客支出 ¥" + money(db.budget), "edit"),
    ) +
    `<div class="metrics six">${[
      ["有效客户发现率", pct(n.valid, L.length), n.valid + " / " + L.length],
      ["商务回复率", pct(n.reply, n.contacted), n.reply + " / " + n.contacted],
      ["有效询价", n.inquiry, "家企业"],
      [
        "报价转化率",
        pct(orders.length, quotes.length),
        orders.length + " / " + quotes.length + " 单",
      ],
      [
        "每成交客户成本",
        n.won ? yuan(db.budget / n.won) : "—",
        n.won + " 家成交",
      ],
      ["已结算利润", yuan(profit), orders.length + " 笔订单"],
    ]
      .map(
        ([t, v, d]) =>
          `<div class="metric"><small>${t}</small><strong>${v}</strong><small>${d}</small></div>`,
      )
      .join("")}</div>` +
    card(
      "分组表现",
      table(
        [
          "分组",
          "企业",
          "已联系",
          "已回复",
          "回复率",
          "询价",
          "报价",
          "成交",
          "成交率",
        ],
        stats.map(([k, g, z]) => [
          esc(k),
          g.length,
          z.contacted,
          z.reply,
          pct(z.reply, z.contacted),
          z.inquiry,
          z.quoted,
          z.won,
          pct(z.won, z.contacted),
        ]),
      ) +
        note(
          best
            ? esc(best[0]) +
                " 组回复率为 " +
                pct(best[2].reply, best[2].contacted) +
                "，已联系 " +
                best[2].contacted +
                " 家。建议小批量复测，先比较客户规模和来源差异。"
            : "至少有一组联系满 5 家且收到回复后，再推荐下一轮验证方向。",
        ),
      sel(
        "dimension",
        [
          ["industry", "行业"],
          ["country", "国家"],
          ["type", "企业类型 / 规模"],
          ["product", "沟通产品"],
          ["template", "开发话术"],
          ["via", "线索来源"],
        ],
        dimension,
      ),
    ) +
    card(
      "拒绝原因",
      '<div class="pad">' +
        (reject
          .map(([k, v]) =>
            bar(
              k,
              v.length,
              reject.reduce((n, t) => n + t[1].length, 0),
            ),
          )
          .join("") || "还没有拒绝记录") +
        "</div>",
    ) +
    note(
      "有效客户 = 人工核验且有公开渠道的非竞对企业。联系含已推进或拒绝企业，回复取已回复、询价、成交或明确拒绝，单独报价不算回复。询价只统计标记过已询价的企业。话术按首次已标注记录归因，产品按最近一条销售记录。拒绝按次数。金额均为人民币。",
    )
  );
}
function automation() {
  return (
    head(
      "仅在本机服务运行期间按设定间隔检查。首次建立快照，内容变化后进入待审核列表。",
      btn("sync", "刷新", "refresh") +
        btn("watchSearch", "新增监测", "plus", "primary"),
    ) +
    card(
      "待审核变化 · " + inbox.length,
      table(
        ["任务", "检查时间", "内容", "操作"],
        inbox.map((x) => [
          esc(x.config.title),
          new Date(x.created * 1000).toLocaleString(),
          x.rows.length +
            " 条 · " +
            esc(detect(x.rows.map((r) => r.content).join(" "))),
          btn("reviewJob", "审核", "", "subtle", x.id) +
            btn("dismiss", "忽略", "", "plain", x.id),
        ]),
      ),
    ) +
    card(
      "监测任务",
      table(
        ["名称", "渠道", "频率", "状态", "下次检查", "操作"],
        jobs.map((x) => [
          esc(x.title),
          esc(x.provider),
          x.hours + " 小时",
          esc(x.status || "等待检查"),
          x.active
            ? x.next > Date.now() / 1000
              ? new Date(x.next * 1000).toLocaleString()
              : "即将运行"
            : "已暂停",
          btn("jobToggle", x.active ? "暂停" : "恢复", "", "", x.id) +
            btn("jobRun", "立即检查", "", "", x.id) +
            btn("jobDelete", "删除", "", "danger", x.id),
        ]),
      ),
    ) +
    note(
      "可在企业档案监测具体网页，也可以在客户发现中监测搜索词。频繁变动的广告或排序可能引起误报，页面变化本身不证明采购需求。",
    )
  );
}
function settings() {
  return (
    head(
      "配置仅供本机使用的搜索和模型服务。" +
        (online
          ? "当前连接本地 SQLite。"
          : "单页模式仅保存在当前浏览器，完整功能请使用启动脚本。"),
    ) +
    card(
      "服务连接",
      `<form id="settings" class="pad"><div class="grid2">${["TAVILY", "FIRECRAWL", "DEEPSEEK", "GEMINI"].map((k, i) => field(k, ["Tavily · 搜索与提取", "Firecrawl · 网页读取", "DeepSeek · 推理", "Gemini · 多语言"][i] + (conf[k] ? "　已配置" : "　未配置"), "", "password", 'autocomplete="new-password" placeholder="输入 API Key，留空保留原设置"')).join("")}
${field("provider", "当前模型服务", provider, ["DEEPSEEK", "GEMINI"])}${field("model", "模型 ID（可手动覆盖）", model, "text", 'placeholder="留空使用服务默认配置"')}</div>
${note("密钥仅留在 Python 进程内，重启后需重新输入，或设置对应的环境变量。SearXNG " + (conf.SEARX ? "已配置" : "可用 SEARXNG_URL 配置") + "。在线搜索、监测、分析和翻译会把相关输入交给相应服务，可能产生费用。请先脱敏。")}
<div class="foot">${btn("forget", "清空本次密钥", "", "danger")}${submit("保存设置")}</div></form>`,
    ) +
    card(
      "工作区与备份",
      `<div class="pad"><p>${space === "demo" ? "演示空间使用虚构企业和订单。" : "实战空间包含 8 家官网初筛候选。经营信息可能变化，联系前请复核。"} 两个空间彼此隔离。</p><div class="actions">${btn("space", "切换空间", "grid")}${btn("backup", "导出 JSON 备份", "download")}${btn("restore", "恢复备份", "refresh")}${btn("exportAll", "企业 CSV", "download")}</div>${note("备份包括客户、跟进、供应商和报价，另请保管数据库中的监测任务。备份不含密钥，包含商业信息，请妥善保存。")}</div>`,
    ) +
    card(
      "地图与数据来源",
      '<div class="pad">' +
        link(
          "https://www.naturalearthdata.com/about/terms-of-use/",
          "Natural Earth 1:50m 陆地轮廓",
        ) +
        "　" +
        link(
          "https://www.openstreetmap.org/copyright",
          "© OpenStreetMap contributors · ODbL",
        ) +
        "</div>",
    )
  );
}
function download(name, txt, mime = "text/plain;charset=utf-8") {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([txt], { type: mime }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const csvFields = {
  name: "企业名称",
  country: "国家",
  city: "城市",
  industry: "行业",
  type: "企业类型",
  website: "官网",
  email: "商务邮箱",
  phone: "商务电话",
  whatsapp: "WhatsApp",
  form: "联系表单",
  product: "产品",
  source: "来源",
  fact: "经营事实",
  signal: "经营信号",
  eventDate: "事件日期",
  via: "渠道",
  stage: "阶段",
  due: "跟进日期",
  verified: "核验",
  score: "评分",
};
function exportCSV(ls) {
  let rows = [
    Object.values(csvFields),
    ...ls.map((l) =>
      Object.keys(csvFields).map((k) =>
        k === "score"
          ? score(l)
          : k === "verified"
            ? l.verified
              ? "已核验"
              : "待核验"
            : l[k],
      ),
    ),
  ];
  download(
    "Leads-" + space + "-" + day() + ".csv",
    "\uFEFF" + rows.map((r) => r.map(csvCell).join(",")).join("\r\n"),
    "text/csv;charset=utf-8",
  );
}
async function copy(s) {
  if (!s) throw Error("还没有可复制的内容");
  try {
    await navigator.clipboard.writeText(s);
    toast("已复制");
  } catch {
    modal(
      "复制内容",
      field("copy", "选中文本后按 Ctrl+C", s, "area", 'rows="12"'),
    );
    $("#dialog textarea").select();
  }
}
function csvLeads(s) {
  let rows = csvParse(s),
    ls = [],
    bad = 0,
    dups = 0;
  for (let r of rows) {
    let a = Object.fromEntries(
      Object.entries(csvFields).map(([k, v]) => [k, r[k] || r[v] || ""]),
    );
    a.name = a.name || r.company_name;
    a.email = a.email || r.public_email;
    a.phone = a.phone || r.business_phone;
    a.source = a.source || r.source_url;
    a.type = a.type || r.business_type;
    if (!a.name || !a.name.trim()) {
      bad++;
      continue;
    }
    for (let k of ["phone", "whatsapp"])
      a[k] = (a[k] || "").replace(/^'\+/, "+");
    a.country = /Singapore|新加坡|^SG$/i.test(a.country || a.city)
      ? "新加坡"
      : /Malaysia|马来西亚|^MY$/i.test(a.country) || cities[a.city]
        ? "马来西亚"
        : "";
    if (
      !a.country ||
      (a.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(a.email)) ||
      ["website", "source", "form"].some((k) => a[k] && !safeUrl(a[k]))
    ) {
      bad++;
      continue;
    }
    a.industry = products[a.industry] ? a.industry : plan(a.industry).industry;
    a.type = roles.includes(a.type)
      ? a.type
      : plan(a.type || "").type || "待确认";
    a.product = a.product || recommend(a.industry, a.fact);
    a.signal = signals.includes(a.signal) ? a.signal : detect(a.fact);
    a.via = a.via || "CSV 导入";
    a.stage = stages.includes(a.stage) ? a.stage : stages[0];
    a.verified = false;
    let l = newLead(a);
    if (dup(db.leads, l) || dup(ls, l)) {
      dups++;
      continue;
    }
    ls.push(l);
  }
  return { ls, bad, dups };
}
let pendingCsv = [],
  restoring;
function filePrompt(kind) {
  modal(
    kind === "import" ? "导入 CSV 名单" : "恢复 JSON 备份",
    `<form id="fileForm" data-id="${kind}"><input type="file" name="file" accept="${kind === "import" ? ".csv" : ".json"}" required>${kind === "import" ? note("UTF-8 格式，首行为字段名。必填企业名称和国家（新加坡 / 马来西亚）。相同域名、邮箱或同城同名的记录会跳过。") + btn("template", "下载空模板", "download") : note("仅恢复本工作台同一空间导出的可信备份。恢复前请先导出当前数据。")}<div class="foot">${submit("预览")}</div></form>`,
  );
}
function validateBackup(r) {
  if (
    r.space !== space ||
    r.format !== 1 ||
    !r.data ||
    !Number.isFinite(r.data.budget)
  )
    throw Error("文件版本或工作区不一致");
  let d = r.data;
  if (
    d.weights &&
    (!Array.isArray(d.weights) ||
      d.weights.length !== 5 ||
      d.weights.some((n) => !Number.isInteger(n) || n < 0) ||
      d.weights.reduce((a, b) => a + b, 0) !== 100)
  )
    throw Error("备份权重无效");
  for (let k of ["leads", "events", "quotes", "suppliers"]) {
    if (
      !Array.isArray(d[k]) ||
      new Set(d[k].map((x) => x.id)).size !== d[k].length
    )
      throw Error("无效或重复的备份数据");
    for (let v of d[k]) {
      if (!/^[a-zA-Z0-9_-]+$/.test(v.id) || typeof v.id !== "string")
        throw Error("备份 ID 不合法");
      if (
        k === "leads" &&
        (!v.name ||
          typeof v.name !== "string" ||
          !stages.includes(v.stage) ||
          typeof v.created !== "string" ||
          (v.history && !Array.isArray(v.history)))
      )
        throw Error("企业档案缺少必要字段");
      if (
        ["events", "quotes"].includes(k) &&
        !d.leads.some((l) => l.id === v.lead)
      )
        throw Error("找不到关联企业");
      if (k === "quotes") calc(v);
    }
  }
  return d;
}
function quick(q = "") {
  return (
    db.leads
      .filter((l) =>
        [l.name, l.industry, l.city, l.product, l.email, l.fact]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
      )
      .slice(0, 40)
      .map((l) => '<div class="task">' + company(l) + rate(l) + "</div>")
      .join("") || empty("没有符合条件的企业")
  );
}
function followModal() {
  modal(
    "待办与提醒",
    `<div class="between"><b>待审核监测结果 · ${inbox.length}</b>${btn("go", "查看监测", "auto", "", "auto")}</div><h3>已到期的跟进</h3>${tasks(db.leads.filter(due))}`,
  );
}
function requireAI() {
  if (!conf[provider])
    throw Error("请先在系统设置配置 " + provider + " API Key，或使用本地规则");
}
async function ai(task, input) {
  requireAI();
  return (await api("ai", { provider, model, task, input })).output;
}
function publicData(l) {
  return {
    name: l.name,
    industry: l.industry,
    city: l.city,
    source: l.source,
    evidence: l.fact,
    product: l.product,
  };
}
async function commit(msg = "已保存") {
  await save();
  closeDialog();
  render();
  toast(msg);
}

async function action(a, id) {
  let l = get(id);
  switch (a) {
    case "go":
      filters = {};
      area = "";
      go(id);
      break;
    case "reload":
      location.reload();
      break;
    case "menu":
      document.body.classList.toggle("opened");
      break;
    case "close":
      closeDialog();
      break;
    case "quick":
      modal(
        "搜索工作区",
        '<input id="quick" placeholder="输入企业、行业、商品或地区"><div id="quickList">' +
          quick() +
          "</div>",
      );
      $("#quick").focus();
      break;
    case "space":
      modal(
        "切换工作空间",
        `<p>演示数据与实战客户独立保存。</p>${[
          ["demo", "演示空间", "36 家虚构企业，含示例供应商、跟进与订单"],
          ["live", "实战空间", "8 家来自企业官网的初筛候选，零虚构成交"],
        ]
          .map(
            ([k, t, d]) =>
              `<button class="choice" data-act="chooseSpace" data-id="${k}">${icon(space === k ? "check" : "grid")}<span>${t}<small>${d}</small></span></button>`,
          )
          .join("")}`,
      );
      break;
    case "chooseSpace":
      storage.setItem("aseanSpace", id);
      location.reload();
      break;
    case "metric":
      filters = { metric: id === "0" ? "" : id };
      go("building");
      break;
    case "notifications":
      await sync();
      followModal();
      break;
    case "tab":
      tab = +id;
      render();
      break;
    case "reset":
      filters = {};
      render();
      break;
    case "city":
      if (page !== "map") filters = {};
      area = id;
      go("map");
      break;
    case "profile":
      profile(id);
      break;
    case "star":
      l.star = !l.star;
      await save();
      render();
      if ($("#dialog").open) profile(id);
      break;
    case "edit":
      editLead(l);
      break;
    case "add":
      editLead();
      break;
    case "verify":
      if (!l.verified && (!safeUrl(l.source) || !l.fact))
        throw Error("核验前请补充来源网址与经营事实");
      l.verified = !l.verified;
      await save();
      render();
      profile(id);
      break;
    case "removeLead":
      if (
        db.quotes.some((q) => q.lead === id) ||
        db.events.some((e) => e.lead === id) ||
        jobs.some((j) => j.lead === id)
      )
        throw Error("已有关联记录，建议更新销售阶段并保留历史");
      if (confirm("确认移除 " + l.name + "？")) {
        db.leads = db.leads.filter((v) => v.id !== id);
        await commit("企业已移除");
      }
      break;
    case "enrich":
      enrich(l);
      break;
    case "readCandidate":
      enrich(candidates[+id]);
      break;
    case "fetchUrl": {
      let f = formData("#enrichForm");
      if (!f.url) throw Error("请先填写来源页");
      let r = await api("extract", { url: f.url, provider: f.reader });
      $("#enrichForm textarea").value = r.content;
      toast("已读取，核对原文后提取");
      break;
    }
    case "analyze":
      l.analysis = await ai("profile", publicData(l));
      await save();
      $("#ana").textContent = l.analysis;
      break;
    case "example":
      queryText = id;
      lastPlan = plan(id);
      candidates = [];
      render();
      break;
    case "aiPlan": {
      let q = formData("#searchForm").goal.trim();
      if (!q) throw Error("请先填写目标");
      let r = await ai("plan", q);
      queryText = q;
      lastPlan = { ...plan(q), en: r.en, zh: r.zh, ms: r.ms };
      for (let [k, vals] of Object.entries({
        city: Object.keys(cities),
        industry: industries,
        country: ["马来西亚", "新加坡"],
        type: roles,
      }))
        if (vals.includes(r[k])) lastPlan[k] = r[k];
      candidates = [];
      render();
      break;
    }
    case "copyPlan":
      await copy(
        JSON.stringify({ ...lastPlan, ...formData("#webSearch") }, null, 2),
      );
      break;
    case "review":
      editLead(candidates[+id]);
      break;
    case "import":
    case "restore":
      filePrompt(a);
      break;
    case "template":
      exportCSV([]);
      break;
    case "csvConfirm":
      db.leads.unshift(...pendingCsv);
      await save();
      filters = {};
      go("building");
      toast("已导入 " + pendingCsv.length + " 家");
      pendingCsv = [];
      break;
    case "export":
      exportCSV(window.filtered);
      break;
    case "exportAll":
      exportCSV(db.leads);
      break;
    case "backup":
      download(
        "Studio-" + space + "-" + day() + ".json",
        JSON.stringify({ space, format: 1, data: db }, null, 2),
        "application/json",
      );
      break;
    case "confirmRestore":
      db = restoring;
      await save();
      location.reload();
      break;
    case "sourceFor":
      supplierPick = l.product;
      go("box", id);
      break;
    case "product":
      supplierPick = id;
      render();
      break;
    case "supplier":
      if (!id && !supplierPick) supplierPick = selected()?.product || "";
      supplier(db.suppliers.find((v) => v.id === id));
      break;
    case "delSupplier":
      if (confirm("确认移除此供应商报价？")) {
        db.suppliers = db.suppliers.filter((v) => v.id !== id);
        await commit("已移除");
      }
      break;
    case "useSupplier": {
      let v = db.suppliers.find((s) => s.id === id);
      deal = {
        supplier: v.name,
        product: v.product,
        moq: v.moq,
        unit: v.unit,
        custom: v.custom,
        freight: v.freight,
        price: v.market,
        other: 0,
      };
      go("trade");
      break;
    }
    case "talk":
    case "talkProduct":
      neg = {
        product:
          a === "talkProduct" ? supplierPick || selected()?.product : l.product,
      };
      if (page === "msg") page = "";
      go("msg", id);
      break;
    case "sample":
      $("#neg textarea").value =
        "Hi, could you quote 500 pcs with a custom logo, 12 oz, delivered to Kuala Lumpur by 15 March 2027? Please include shipping and MOQ.";
      break;
    case "parse": {
      let f = formData("#neg");
      if (!f.input) throw Error("请先粘贴来信");
      neg = { ...f, ...parseInquiry(f.input) };
      render();
      toast("已提取，请复核空缺和单位");
      break;
    }
    case "draft":
    case "aiReply": {
      if (!eligible(selected())) throw Error("已停止开发此客户");
      let f = formData("#neg");
      delete f.output;
      for (let [k, v] of Object.entries(parseInquiry(f.input)))
        if (!f[k]) f[k] = v;
      f.output =
        a === "draft"
          ? draft(selected(), f)
          : await ai("reply", { ...f, profile: publicData(selected()) });
      neg = f;
      render();
      break;
    }
    case "copyDraft": {
      let s = formData("#neg").output,
        marker = "客户草稿";
      if (!s.includes(marker))
        throw Error("未识别客户草稿分隔行，请单独选中并复制对外内容。");
      await copy(
        s
          .slice(s.lastIndexOf(marker) + marker.length)
          .replace(/^[：:\s*#-]+/, "")
          .trim(),
      );
      break;
    }
    case "logDraft": {
      let f = formData("#neg");
      if (!f.output) throw Error("请先生成或填写草稿");
      event(selected(), "草稿", f.input + "\n" + f.output, {
        product: f.product,
        template: f.template,
      });
      neg = f;
      await commit("草稿已存入档案，未发送");
      break;
    }
    case "draftTrade": {
      let f = formData("#neg");
      deal = { product: f.product, qty: f.qty || 100 };
      go("trade");
      break;
    }
    case "quoteFor":
      deal = {};
      go("trade", id);
      break;
    case "clearDeal":
      deal = {};
      render();
      break;
    case "quoteDetail":
      quoteDetail(id);
      break;
    case "copyQuote":
      await copy($("#quoteText").textContent);
      break;
    case "quoteFile":
      download(id + ".txt", $("#quoteText").textContent);
      break;
    case "reuse": {
      let t = db.quotes.find((q) => q.id === id);
      deal = { ...t, valid: day(7) };
      go("trade", t.lead);
      break;
    }
    case "markQuote": {
      let t = db.quotes.find((q) => q.id === id),
        c = get(t.lead);
      if (!eligible(c)) throw Error("客户已停止开发");
      t.status = "已报价";
      event(
        c,
        "已报价",
        t.id + " · " + t.currency + " " + money(t.price * t.qty),
        { product: t.product },
      );
      await commit("已记录报价");
      quoteDetail(id);
      break;
    }
    case "follow":
      follow(id);
      break;
    case "weights":
      modal(
        "调整评分权重",
        '<form id="weightForm">' +
          note(
            "根据成交复盘手动调整。所有权重相加须为 100，保存后将重新计算当前空间全部客户的排序。",
          ) +
          factorNames
            .map((k, i) => num("w" + i, k, weights[i], true))
            .join("") +
          '<div class="foot">' +
          btn("baseWeights", "恢复默认") +
          submit("更新评分") +
          "</div></form>",
      );
      break;
    case "baseWeights":
      baseWeights.forEach(
        (n, i) => ($("#weightForm [name=w" + i + "]").value = n),
      );
      break;
    case "budget":
      modal(
        "获客支出",
        `<form id="budgetForm">${num("budget", "累计获客费用（人民币）", db.budget)}<div class="foot">${submit()}</div></form>`,
      );
      break;
    case "forget":
      conf = await api("config", {
        keys: { DEEPSEEK: "", GEMINI: "", FIRECRAWL: "", TAVILY: "" },
      });
      render();
      toast("已清空进程密钥");
      break;
    case "watch":
      recordWatch(l);
      break;
    case "trackQuery":
      recordWatch();
      break;
    case "watchSearch":
      recordWatch();
      break;
    case "sync":
      await sync();
      render();
      break;
    case "jobRun":
    case "jobToggle":
    case "jobDelete":
    case "dismiss":
      if (a === "jobDelete" && !confirm("确认删除监测任务及其待审快照？"))
        return;
      await sync({
        id: +id,
        action: {
          jobRun: "run",
          jobToggle: "toggle",
          jobDelete: "remove",
          dismiss: "dismiss",
        }[a],
      });
      render();
      break;
    case "reviewJob": {
      let x = inbox.find((v) => v.id === +id),
        c = get(x.config.lead);
      if (c) {
        enrich(c);
        $("#enrichForm [name=url]").value = x.rows[0].url;
        $("#enrichForm textarea").value = x.rows[0].content;
      } else {
        queryText = x.config.query;
        lastPlan = plan(queryText);
        candidates = x.rows.map((r) => candidate(r, x.config));
        go("search");
      }
      toast("审核完成后可在监测页忽略该快照");
      break;
    }
  }
}
async function handleForm(el) {
  if (!el.id) return;
  let v = Object.fromEntries(new FormData(el)),
    id = el.dataset.id;
  for (let k in v) if (typeof v[k] === "string") v[k] = v[k].trim();
  switch (el.id) {
    case "filters":
      filters = v;
      render();
      break;
    case "leadForm": {
      let l = { ...editing, ...v };
      if (!l.name) throw Error("请填写企业名称");
      if (l.city && (l.city === "新加坡") !== (l.country === "新加坡"))
        throw Error("城市和国家不一致");
      if (["source", "form", "website"].some((k) => l[k] && !safeUrl(l[k])))
        throw Error("链接需使用 http 或 https");
      let same = dup(db.leads, l);
      if (same)
        throw Error("已存在疑似重复企业 " + same.name + "，请先核对其档案");
      if (!l.product) l.product = recommend(l.industry, l.fact);
      if (l.signal === "待核实") l.signal = detect(l.fact);
      mergeLead(l);
      candidates = candidates.filter((t) => t.id !== l.id);
      await commit("企业已保存");
      profile(l.id);
      break;
    }
    case "enrichForm": {
      if (!v.body || !safeUrl(v.url)) throw Error("请填写来源和网页内容");
      let c = contacts(v.body),
        l = pendingLead,
        s = detect(v.body),
        rx = signalRules.find((r) => r[0] === s)?.[1],
        i = rx ? v.body.search(rx) : 0;
      editLead({
        ...l,
        source: v.url,
        fact: v.body.slice(Math.max(0, i - 90), i + 580),
        signal: rx ? s : l.signal,
        eventDate: rx ? "" : l.eventDate,
        email: c.email || l.email,
        phone: c.phone || l.phone,
        whatsapp: c.whatsapp || l.whatsapp,
        via: "网页补全 · 人工复核",
      });
      break;
    }
    case "searchForm":
      if (!v.goal) throw Error("请填写目标");
      queryText = v.goal;
      lastPlan = plan(v.goal);
      candidates = [];
      render();
      break;
    case "webSearch": {
      if (v.sourceType !== "OSM" && !conf[v.sourceType])
        throw Error("请在系统设置配置该搜索服务，或选择 OSM 城市商户");
      lastPlan = { ...lastPlan, ...v, provider: v.sourceType };
      let rows = [],
        langs =
          v.sourceType !== "OSM" && v.lang === "all"
            ? ["en", "zh", "ms"]
            : [v.lang === "all" ? "en" : v.lang];
      for (let k of langs) {
        let a = await api("search", { ...lastPlan, query: v[k] });
        rows.push(...a.rows);
      }
      candidates = Array.from(
        new Map(rows.map((r) => [r.url, candidate(r, lastPlan)])).values(),
      ).sort((a, b) => score(b) - score(a));
      render();
      toast("返回 " + candidates.length + " 条不重复的页面，请人工核验");
      break;
    }
    case "fileForm": {
      if (v.file.size > 9000000) throw Error("文件过大，请分批导入");
      let t = await v.file.text();
      if (id === "import") {
        let { ls, bad, dups } = csvLeads(t);
        pendingCsv = ls;
        modal(
          "导入预览",
          note(
            "可导入 " +
              ls.length +
              " 家，跳过重复 " +
              dups +
              " 家，无效 " +
              bad +
              " 行。",
          ) +
            table(
              ["企业", "地区", "渠道"],
              ls
                .slice(0, 12)
                .map((l) => [
                  esc(l.name),
                  esc(l.country),
                  esc(l.email || l.phone || "—"),
                ]),
            ) +
            (ls.length
              ? btn("csvConfirm", "确认导入", "check", "primary")
              : ""),
        );
      } else {
        restoring = validateBackup(JSON.parse(t));
        modal(
          "确认覆盖当前工作区",
          note(
            "恢复 " +
              restoring.leads.length +
              " 家企业与 " +
              restoring.quotes.length +
              " 笔报价。当前客户、跟进、供应商与报价将被替换。",
          ) + btn("confirmRestore", "确认覆盖", "", "danger"),
        );
      }
      break;
    }
    case "supForm": {
      if (!v.name || !v.product) throw Error("名称和产品不能为空");
      let s = db.suppliers.find((s) => s.id === id);
      if (s) Object.assign(s, v);
      else db.suppliers.push({ ...v, id });
      supplierPick = v.product;
      await commit();
      break;
    }
    case "quote": {
      let t = quoteForm();
      calc(t);
      if (!eligible(selected())) throw Error("企业已停止开发");
      if (!t.product.trim()) throw Error("请填写产品");
      if (
        t.currency !== "CNY" &&
        +t.fx === 1 &&
        !confirm("当前外币汇率为 1，确认按此汇率保存？")
      )
        return;
      let q = {
        ...t,
        lead: selected().id,
        date: day(),
        id: "Q-" + uid().slice(-9).toUpperCase(),
        status: "草案",
        paid: 0,
        received: 0,
      };
      db.quotes.unshift(q);
      deal = t;
      await commit("已保存，不计为已发出");
      quoteDetail(q.id);
      break;
    }
    case "settle": {
      let t = db.quotes.find((v) => v.id === id);
      if (+v.received <= 0 || +v.paid < 0) throw Error("请录入真实收款和成本");
      t.received = +v.received;
      t.paid = +v.paid;
      t.status = "已结算";
      event(get(t.lead), "已成交", id + " 已结算", { product: t.product });
      await commit("已计入实际利润");
      break;
    }
    case "followForm": {
      let l = get(id);
      if (!v.text || (v.stage === "已拒绝" && !v.reason))
        throw Error("请填写跟进记录，拒绝时选择原因");
      if (
        l.stage === "已拒绝" &&
        v.stage !== "已拒绝" &&
        !confirm("仅在客户重新同意沟通后恢复。确认恢复？")
      )
        return;
      l.due = v.due;
      event(l, v.stage, v.text, v);
      await commit("跟进已保存");
      break;
    }
    case "weightForm": {
      let w = baseWeights.map((_, i) => +v["w" + i]);
      if (w.reduce((a, b) => a + b, 0) !== 100)
        throw Error("五个权重之和须为 100");
      db.weights = w;
      weights = w;
      await commit("评分权重已更新");
      break;
    }
    case "budgetForm":
      db.budget = +v.budget;
      await commit();
      break;
    case "settings": {
      let { provider: pr, model: m, ...keys } = v;
      conf = await api("config", {
        keys: Object.fromEntries(Object.entries(keys).filter((x) => x[1])),
      });
      provider = pr;
      model = m;
      storage.setItem("modelProvider", provider);
      storage.setItem("studioModel", model);
      render();
      toast("设置已保存，密钥未写入浏览器");
      break;
    }
    case "watchForm":
      await sync({
        ...(id ? {} : lastPlan || {}),
        ...v,
        action: "create",
        lead: id,
      });
      go("auto");
      toast("监测任务已启用");
      break;
  }
}
document.addEventListener("click", (e) => {
  let b = e.target.closest("[data-act]");
  if (b) {
    e.preventDefault();
    run(() => action(b.dataset.act, b.dataset.id || ""));
  }
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  run(() => handleForm(e.target));
});
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    action("quick", "");
  }
  if (e.key === "Enter" && e.target.matches("g[data-act]"))
    action("city", e.target.dataset.id);
});
document.addEventListener("input", (e) => {
  if (e.target.id === "quick")
    $("#quickList").innerHTML = quick(e.target.value);
  if (e.target.closest("#quote")) recalc();
});
document.addEventListener("change", (e) => {
  let v = e.target.value;
  switch (e.target.id) {
    case "sort":
      order = v;
      break;
    case "radarIndustry":
      radarIndustry = v;
      break;
    case "mapCountry":
      filters.country = v;
      area = "";
      break;
    case "mapInd":
      filters.ind = v;
      area = "";
      break;
    case "customer":
      chosen = v;
      neg = {};
      deal = {};
      supplierPick = "";
      break;
    case "dimension":
      dimension = v;
      break;
    case "city":
      if (e.target.closest("#leadForm") && v)
        $("#leadForm [name=country]").value =
          v === "新加坡" ? "新加坡" : "马来西亚";
      else if (e.target.closest("#filters")) {
        filters = formData("#filters");
        render();
      }
      return;
    default:
      if (e.target.closest("#filters") && e.target.tagName === "SELECT") {
        filters = formData("#filters");
        render();
      }
      return;
  }
  render();
});
run(async () => {
  await loadData();
  render();
  if (online)
    setInterval(async () => {
      if (busy || $("#dialog").open || document.hidden) return;
      try {
        await sync();
        if (page === "auto" && !busy) render();
        else if (!busy) shell();
      } catch {}
    }, 15000);
});
