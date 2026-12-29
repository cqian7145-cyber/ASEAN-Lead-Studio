"use strict";
const cities = {
  新加坡: [103.85, 1.3, "Singapore"],
  吉隆坡: [101.69, 3.14, "Kuala Lumpur"],
  槟城: [100.33, 5.414, "Penang"],
  雪兰莪: [101.52, 3.07, "Selangor"],
  新山: [103.74, 1.49, "Johor Bahru"],
  马六甲: [102.25, 2.19, "Melaka"],
  怡保: [101.09, 4.6, "Ipoh"],
  古晋: [110.35, 1.55, "Kuching"],
  亚庇: [116.07, 5.98, "Kota Kinabalu"],
};
const products = {
  美业用品: ["美甲刷套装", "美甲工具收纳盒", "亚克力色卡架"],
  餐饮包装: ["定制纸袋", "咖啡杯套", "外带杯托"],
  健身用品: ["弹力带套装", "防滑瑜伽袜", "健身收纳袋"],
  门店用品: ["亚克力展示架", "定制价签", "桌面立牌"],
};
const industries = Object.keys(products);
function recommend(industry, text = "") {
  const rules = [
    [
      /收纳|organizer|storage|penyimpanan/i,
      /色卡|swatch|colour chart|display|展示/i,
    ],
    [
      /杯套|sleeve|hot drinks|热饮/i,
      /杯托|carry tray|cup carrier|delivery|外卖/i,
    ],
    [/袜|socks|stoking|grip/i, /收纳|bags|pouch|背包/i],
    [/价签|price tag|label|标签/i, /桌牌|立牌|signage|table sign/i],
  ];
  const list = products[industry] || [],
    pos = rules[industries.indexOf(industry)]?.findIndex((r) => r.test(text));
  return list[pos >= 0 ? pos + 1 : 0] || "";
}
const roles = [
  "批发商",
  "经销商",
  "进口商",
  "连锁门店",
  "独立门店",
  "培训机构",
  "品牌商",
  "竞争对手",
  "待确认",
];
const stages = [
  "待开发",
  "已联系",
  "已回复",
  "已询价",
  "已报价",
  "已成交",
  "已拒绝",
];
const signalRules = [
  [
    "采购公告",
    /采购公告|招标|request for quot|rfq\b|tender notice|sebut harga|looking for supplier/i,
  ],
  [
    "连锁扩张",
    /扩张|新增分店|新分店|new branch|expansion|cawangan baharu|[0-9]+(?:th|st|nd|rd) (store|outlet)/i,
  ],
  [
    "新店开业",
    /新开|开业|grand opening|newly opened|opening soon|coming soon|new outlet|pembukaan/i,
  ],
  ["新品上线", /新品|new product|new collection|new launch|produk baharu/i],
  [
    "渠道招募",
    /招募经销|招募代理|seeking distributors|become a distributor|distributor wanted|mencari pengedar/i,
  ],
  [
    "电商开店",
    /网店开业|线上店开业|online store launch|launch.*e-commerce|kedai dalam talian/i,
  ],
  ["行业展会", /参展|展位|trade show|exhibitor|booth [a-z0-9]|pameran/i],
];
const signals = [
  ...signalRules.map((r) => r[0]),
  "渠道匹配",
  "门店经营",
  "待核实",
];
function detect(s) {
  return signalRules.find((r) => r[1].test(s))?.[0] || "待核实";
}
const day = (delta = 0) => {
  let d = new Date();
  d.setDate(d.getDate() + delta);
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, 0),
    String(d.getDate()).padStart(2, 0),
  ].join("-");
};
const uid = () =>
  Date.now().toString(36) + Math.random().toString(36).slice(2, 9);
function safeUrl(s) {
  try {
    let u = new URL(s);
    return ["http:", "https:"].includes(u.protocol) &&
      !u.username &&
      !u.password
      ? u.href
      : "";
  } catch {
    return "";
  }
}
function host(s) {
  try {
    return new URL(s).hostname.toLowerCase().replace(/^www\./, "");
  } catch {
    return "";
  }
}
const normalize = (v) =>
  String(v || "")
    .toLowerCase()
    .replace(/[\s\(\)\-.,，。]/g, "");
function dup(list, l) {
  let url = host(l.website);
  return list.find(
    (x) =>
      x.id !== l.id &&
      ((url &&
        url === host(x.website) &&
        !/(?:facebook|instagram|shopee|linkedin|google|lazada|yellowpages|openstreetmap|tiktok)\./.test(
          url,
        )) ||
        (l.email &&
          l.email.trim().toLowerCase() === x.email?.trim().toLowerCase()) ||
        (normalize(l.name) === normalize(x.name) &&
          l.country === x.country &&
          l.city === x.city)),
  );
}
function contacts(t) {
  let emails = [
    ...new Set(t.match(/[\w.+-]+@[\w.-]+\.[a-z]{2,}/gi) || []),
  ].filter((x) => !/\.(png|svg|jpg|gif|webp)$/i.test(x));
  let email =
    emails.find((v) =>
      /^(?:info|sales|business|hello|contact|enquir|office|wholesale|trade|orders|support|admin|marketing)/i.test(
        v,
      ),
    ) ||
    emails[0] ||
    "";
  let whatsapp =
    t.match(/(?:wa\.me\/|whatsapp\.com\/send\?phone=)(\d{8,15})/i)?.[1] || "";
  let phone = t.match(
    /(?:\+65|\(65\))[\s.-]*[3689]\d{3}[\s.-]*\d{4}|(?:\+60|\(60\))[\s()-]*\d(?:[\s.-]*\d){7,9}|(?:tel(?:ephone)?|电话|phone|mobile|whatsapp|hubungi)\s*[:：]?\s*(\+?[\d() -]{8,19})/i,
  );
  return {
    email,
    phone: (phone?.[1] || phone?.[0] || "").trim(),
    whatsapp: whatsapp ? "+" + whatsapp : "",
  };
}
const channel = (l) => !!(l.email || l.phone || l.whatsapp || l.form);
function parts(l) {
  let age = (Date.parse(day()) - Date.parse(l.eventDate)) / 86400000;
  return [
    l.industry && products[l.industry]
      ? l.product && products[l.industry].includes(l.product)
        ? 35
        : 26
      : 5,
    l.type === "竞争对手"
      ? 0
      : Math.min(
          25,
          ([22, 21, 23, 19, 10, 9, 16, 0, 5][roles.indexOf(l.type)] || 5) +
            (l.signal === "采购公告"
              ? 9
              : signalRules.some((r) => r[0] === l.signal)
                ? 4
                : 0),
        ),
    (l.verified ? 8 : 0) +
      (safeUrl(l.source) ? 4 : 0) +
      (safeUrl(l.website) ? 3 : 0),
    Math.min(
      15,
      (l.email ? 10 : 0) +
        (l.phone || l.whatsapp ? 7 : 0) +
        (safeUrl(l.form) ? 5 : 0),
    ),
    age >= 0 && age <= 30
      ? 10
      : age > 30 && age <= 90
        ? 7
        : age > 90 && age <= 180
          ? 4
          : 0,
  ];
}
const baseWeights = [35, 25, 15, 15, 10],
  factorNames = [
    "产品匹配度",
    "采购潜力",
    "资料可信度",
    "商务渠道",
    "近期活跃度",
  ];
let weights = baseWeights;
const weightedParts = (l) =>
  parts(l).map((n, i) => Math.round((n * weights[i]) / baseWeights[i]));
const score = (l) => weightedParts(l).reduce((x, y) => x + y, 0);
const eligible = (l) => l.stage !== "已拒绝" && l.type !== "竞争对手";
const high = (l) =>
  score(l) >= 80 && eligible(l) && channel(l) && !!safeUrl(l.source);
const due = (l) =>
  l.due && l.due <= day() && eligible(l) && l.stage !== "已成交";
const industryWords = [
  /美甲|美发|美容|美业|nail|beauty|salon|manicure|kuku/i,
  /咖啡|奶茶|烘焙|餐饮|纸杯|包装|餐厅|coffee|caf[eé]|kopi|bakery|restaurant|packaging|kafe/i,
  /健身|瑜伽|普拉提|fitness|gym|pilates|yoga|kecergasan/i,
  /家具|展示|陈列|零售|门店用品|服装|礼品|furniture|retail|display|perabot/i,
];
const typeWords = [
  /批发|wholesale|pemborong/i,
  /经销|分销|distribut|pengedar/i,
  /进口|import/i,
  /连锁|chain|rangkaian/i,
  /独立|independent/i,
  /培训|academy|training/i,
  /品牌|brand/i,
  /竞争对手|competitor/i,
];
function plan(q) {
  let city =
    Object.keys(cities).find(
      (k) =>
        q.includes(k) || q.toLowerCase().includes(cities[k][2].toLowerCase()),
    ) ||
    (/柔佛|johor/i.test(q)
      ? "新山"
      : /乔治市|george town/i.test(q)
        ? "槟城"
        : "");
  let country = city
    ? city === "新加坡"
      ? city
      : "马来西亚"
    : /马来|大马|malaysia/i.test(q)
      ? "马来西亚"
      : "";
  let a = industryWords.findIndex((r) => r.test(q)),
    b = typeWords.findIndex((r) => r.test(q)),
    industry = industries[a] || "",
    type = roles[b] || "";
  let loc =
    cities[city]?.[2] ||
    { 新加坡: "Singapore", 马来西亚: "Malaysia" }[country] ||
    "Singapore Malaysia";
  let en =
    [
      "nail beauty supplies",
      "coffee shops",
      "fitness studios",
      "retail display",
    ][a] || q;
  let ms =
    [
      "bekalan kuku kecantikan",
      "kedai kopi",
      "studio kecergasan",
      "kedai runcit",
    ][a] || q;
  if (/家具|furniture|perabot/i.test(q)) {
    en = "furniture";
    ms = "perabot";
  }
  if (/瑜伽|普拉提|pilates|yoga/i.test(q)) {
    en = ms = "yoga pilates";
  }
  if (/包装|packaging/i.test(q)) {
    en = "packaging";
    ms = "pembungkusan";
  }
  let et =
    [
      "wholesaler",
      "distributor",
      "importer",
      "chain",
      "independent shop",
      "academy",
      "brand",
    ][b] || "";
  let mt =
    [
      "pemborong",
      "pengedar",
      "pengimport",
      "rangkaian",
      "kedai bebas",
      "akademi",
      "jenama",
    ][b] || "";
  let motive = /开业|扩张|新店|opening|expan/i.test(q)
    ? "new opening"
    : /采购公告|招标|rfq/i.test(q)
      ? "tender"
      : "";
  return {
    city,
    country,
    industry,
    type,
    web: /官网|website|official/i.test(q),
    contact: /联系|邮箱|电话|whatsapp|contact|email/i.test(q),
    zh: q,
    en: [en, et, loc, motive, "contact"].filter(Boolean).join(" "),
    ms: [
      mt,
      ms,
      loc,
      motive === "new opening" ? "pembukaan" : motive,
      "hubungi",
    ]
      .filter(Boolean)
      .join(" "),
  };
}
function localMatches(l, p) {
  return (
    ["city", "country", "industry", "type"].every(
      (k) => !p[k] || p[k] === l[k],
    ) &&
    (!p.contact || channel(l)) &&
    (!p.web || safeUrl(l.website)) &&
    (p.city ||
      p.type ||
      p.industry ||
      p.country ||
      p.contact ||
      p.web ||
      [l.name, l.fact, l.product, l.website, l.email]
        .join(" ")
        .toLowerCase()
        .includes(p.zh.toLowerCase()))
  );
}
function calc(t) {
  let nums = [
    "qty",
    "unit",
    "freight",
    "other",
    "price",
    "fixed",
    "custom",
    "duty",
    "fee",
    "fx",
    "buffer",
    "moq",
  ];
  let v = Object.fromEntries(nums.map((k) => [k, Number(t[k] || 0)]));
  let {
    qty,
    unit,
    freight,
    other,
    price,
    fixed,
    custom,
    duty,
    fee,
    fx,
    buffer,
    moq,
  } = v;
  if (
    Object.values(v).some((x) => !Number.isFinite(x) || x < 0 || x > 1e10) ||
    !(
      qty > 0 &&
      Number.isInteger(qty) &&
      Number.isInteger(moq) &&
      fx > 0 &&
      price > 0 &&
      fee + buffer < 100
    )
  )
    throw Error("检查数量、汇率和售价，费用与汇损比例合计须小于 100%");
  let purchase = Math.max(qty, moq),
    rev = qty * price * fx,
    base = purchase * (unit + custom) + qty * (freight + other) + fixed + duty,
    variable = (rev * (fee + buffer)) / 100,
    cost = base + variable,
    profit = rev - cost;
  return {
    purchase,
    rev,
    base,
    variable,
    cost,
    profit,
    margin: (100 * profit) / rev,
    per: cost / qty,
    floor: base / (qty * fx * (1 - (fee + buffer) / 100)),
  };
}
function parseInquiry(t) {
  let m = t
    .replace(/(\d),(?=\d{3}\b)/g, "$1")
    .match(
      /(\d{1,8})\s*(?:pcs?\b|pieces?\b|units?\b|sets?\b|buah\b|helai\b|个|套|件|只|双)|(?:qty|quantity|kuantiti|数量)\s*[:：]?\s*(\d+)/i,
    );
  let spec =
    t.match(
      /(?:\d+(?:\.\d+)?\s*(?:[x×*]\s*\d+(?:\.\d+)?\s*){0,2}(?:mm|cm|ml|oz|gsm|kg|英寸|厘米|毫升)\b|custom logo|printed logo|kraft paper|logo tersuai|定制印刷|牛皮纸)/gi,
    ) || [];
  let deadline =
    t.match(
      /(?:by |before |sebelum |截至|交期[:：]?|最迟)\s*([A-Za-z0-9年月日./ -]{3,27})/i,
    )?.[1] ||
    t.match(/\d{4}[-/]\d{1,2}[-/]\d{1,2}/)?.[0] ||
    "";
  return {
    qty: m?.[1] || m?.[2] || "",
    spec: spec.join(" · "),
    deadline,
    destination: plan(t).city,
  };
}
function csvParse(s) {
  let out = [],
    row = [],
    v = "",
    quote = false;
  s = s.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n") + "\n";
  for (let i = 0; i < s.length; i++) {
    let c = s[i];
    if (c === '"') {
      if (quote && s[i + 1] === '"') {
        v += '"';
        i++;
      } else quote = !quote;
    } else if (!quote && (c === "," || c === "\n")) {
      row.push(v.trim());
      v = "";
      if (c === "\n") {
        if (row.some(Boolean)) out.push(row);
        row = [];
      }
    } else v += c;
  }
  if (quote) throw Error("CSV 引号不完整");
  let h = out.shift() || [];
  return out.map((r) => Object.fromEntries(h.map((k, i) => [k, r[i] || ""])));
}
function csvCell(v) {
  let s = String(v ?? "");
  return (
    '"' + (/^[\s]*[=+\-@]/.test(s) ? "'" : "") + s.replaceAll('"', '""') + '"'
  );
}
