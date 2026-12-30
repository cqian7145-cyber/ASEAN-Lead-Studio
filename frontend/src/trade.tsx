import { useEffect, useState } from "react";
import { Data, form, act, api, money, notice, Sku, Quote } from "./api";
const dimensions = {
  moq: "MOQ",
  weight_kg: "单件毛重 kg",
  length: "箱长 cm",
  width: "箱宽 cm",
  height: "箱高 cm",
  carton: "每箱件数",
  unit_cost: "采购单价 ¥",
  custom: "定制单价 ¥",
  setup: "版费 ¥",
  inbound: "国内进仓 ¥",
  market: "本地参考价折合 ¥",
};
export function Products(d: Data) {
  const [edit, set] = useState<Sku>();
  const sales = d.me.role === "sales";
  return (
    <>
      <section>
        <h2>1688 货源 · {d.skus.length} 个 SKU</h2>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>产品 / 材质</th>
                <th>MOQ</th>
                <th>外箱 cm</th>
                <th>装箱</th>
                <th>{sales ? "保本参考" : "采购单价"}</th>
                <th>{sales ? "健康度" : "参考价差"}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {d.skus.map((s) => (
                <tr key={s.id}>
                  <td>
                    {s.name}
                    <small>{s.material}</small>
                  </td>
                  <td>{s.moq}</td>
                  <td>
                    {Number(s.length)
                      ? [s.length, s.width, s.height].map(Number).join(" × ")
                      : "待补箱规"}
                  </td>
                  <td>{s.carton}</td>
                  <td>¥{money(s.floor_price ?? s.unit_cost ?? 0)}</td>
                  <td>
                    {sales
                      ? s.health
                      : s.market
                        ? "¥" + money(s.market - Number(s.unit_cost))
                        : "—"}
                  </td>
                  <td>
                    {!sales && (
                      <button
                        onClick={() => {
                          set(s);
                          document.getElementById("editor")?.scrollIntoView();
                        }}
                      >
                        编辑
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p>报价时按整箱进位。单品参考价未含跨境运费及进口税。</p>
      </section>
      {!sales && (
        <section id="editor">
          <div className="between">
            <h2>{edit ? "编辑货源" : "新建货源"}</h2>
            {edit && <button onClick={() => set(undefined)}>取消编辑</button>}
          </div>
          <form
            key={edit?.id}
            className="grid three"
            onSubmit={(e) => {
              e.preventDefault();
              const el = e.currentTarget,
                v = form(el);
              const tiers = v.tiers
                .split(",")
                .filter(Boolean)
                .map((t) => {
                  const [qty, unit_cost] = t.split(":").map(Number);
                  return { qty, unit_cost };
                });
              act(
                "sourcing/skus" + (edit ? "/" + edit.id : ""),
                { ...v, tiers },
                edit ? "PUT" : "POST",
                () => {
                  notice("货源已保存");
                  el.reset();
                  set(undefined);
                },
              );
            }}
          >
            {Object.entries({
              name: "商品名称",
              supplier: "供应商",
              material: "材质 / 规格",
              factory_source_url: "1688 网址",
              image: "图片 HTTPS",
            }).map(([k, label]) => (
              <label key={k}>
                {label}
                <input
                  required={k === "name"}
                  name={k}
                  defaultValue={String(edit?.[k] ?? "")}
                />
              </label>
            ))}
            {Object.entries(dimensions).map(([k, label]) => (
              <label key={k}>
                {label}
                <input
                  name={k}
                  type="number"
                  min="0"
                  step="any"
                  required
                  defaultValue={
                    edit
                      ? Number(edit[k])
                      : ["custom", "setup", "market", "inbound"].includes(k)
                        ? 0
                        : undefined
                  }
                />
              </label>
            ))}
            <label>
              阶梯价 · 数量:单价
              <input
                name="tiers"
                placeholder="100:14,500:12,1000:11"
                defaultValue={edit?.tiers
                  ?.map((t) => t.qty + ":" + Number(t.unit_cost))
                  .join(",")}
              />
            </label>
            <label>
              备注
              <input name="note" defaultValue={String(edit?.note ?? "")} />
            </label>
            <button className="primary">保存 SKU</button>
          </form>
        </section>
      )}
    </>
  );
}
type Result = {
  total: number;
  actual: number;
  volume: number;
  air: number;
  volumetric: number;
  sea: number;
  freight: number;
  tax: number;
  clearance: number;
  profit?: number;
  losses: number;
  floor_price: number;
  health: string;
  comparison: (Result & { qty: number })[];
};
export function Quotes(d: Data) {
  const p = d.packs[d.country],
    customers = d.companies.filter((c) => c.country_code === d.country);
  const [cid, choose] = useState(""),
    [zone, setZone] = useState(p.zones[0]),
    [cur, currency] = useState(p.currency),
    [mode, setMode] = useState(p.modes[0]);
  const [fx, setFx] = useState(""),
    [tax, setTax] = useState(p.tax === null ? "sst" : "auto"),
    [terms, setTerms] = useState(
      p.payment + " · 30% deposit, balance before dispatch",
    );
  const [items, set] = useState([{ sku_id: "", qty: 500, price: 0 }]),
    [result, show] = useState<Result>(),
    [error, warn] = useState("");
  const [fees, setFees] = useState({
      fee: "2",
      damage: "1",
      consolidation: "0",
      sst: "",
      cif: "",
    }),
    [cbd, surcharge] = useState(false);
  const order = {
    items,
    company_id: cid,
    zone,
    mode,
    currency: cur,
    fx: Number(fx),
    terms,
    cbd,
    tax_mode: tax,
    damage: Number(fees.damage) / 100,
    fee: Number(fees.fee) / 100,
    consolidation: Number(fees.consolidation),
    sst: fees.sst ? Number(fees.sst) / 100 : null,
    cif: fees.cif || null,
  };
  const signature = JSON.stringify(order);
  useEffect(() => {
    let live = true;
    show(undefined);
    warn("");
    if (!cid || !fx || items.some((x) => !x.sku_id || !x.price)) return;
    const timer = setTimeout(() => {
      api<Result>("quotes/preview", JSON.parse(signature))
        .then((r) => {
          if (live) show(r);
        })
        .catch((e) => {
          if (live) warn(e.message);
        });
    }, 280);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [signature]);
  return (
    <>
      <section>
        <h2>DDP 组套 · {p.route}</h2>
        <div className="grid three">
          <label>
            客户
            <select
              value={cid}
              onChange={(e) => {
                choose(e.target.value);
                setZone(
                  customers.find((c) => c.id === e.target.value)
                    ?.shipping_zone || p.zones[0],
                );
              }}
            >
              <option value="">选择客户</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            物流分区
            <select value={zone} onChange={(e) => setZone(e.target.value)}>
              {p.zones.map((z) => (
                <option key={z}>{z}</option>
              ))}
            </select>
          </label>
          <label>
            计费方式
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              {p.modes.map((m) => (
                <option key={m} value={m}>
                  {{ air: "空运专线", sea: "海运散货", road: "陆运专线" }[m]}
                </option>
              ))}
            </select>
          </label>
          <label>
            币种
            <select
              value={cur}
              onChange={(e) => {
                currency(e.target.value);
                setFx("");
              }}
            >
              {[p.currency, "USD"].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label>
            结汇价 · CNY / {cur}
            <input
              type="number"
              step="any"
              placeholder="请填写实际买入价"
              value={fx}
              onChange={(e) => setFx(e.target.value)}
            />
          </label>
          {d.country === "SG" ? (
            <label className="row">
              <input
                type="checkbox"
                checked={cbd}
                onChange={(e) => surcharge(e.target.checked)}
              />
              CBD 派送 · GST 9%
            </label>
          ) : (
            <label>
              清关方案
              <select value={tax} onChange={(e) => setTax(e.target.value)}>
                {p.tax !== null && <option value="auto">LVG 10%</option>}
                <option value="sst">核定税率 / SST</option>
                <option value="inclusive">包税专线</option>
              </select>
            </label>
          )}
          {Object.entries({
            fee: "收款损耗 %",
            damage: "备品损耗 %",
            consolidation: "合箱费 ¥",
            cif: "CIF ¥ · 留空按销售额估算",
            sst: "核定税率 %",
          })
            .filter(([k]) => k !== "sst" || tax === "sst")
            .map(([k, v]) => (
              <label key={k}>
                {v}
                <input
                  type="number"
                  value={fees[k as keyof typeof fees]}
                  onChange={(e) => setFees({ ...fees, [k]: e.target.value })}
                />
              </label>
            ))}
          <label>
            付款与交付条款
            <input value={terms} onChange={(e) => setTerms(e.target.value)} />
          </label>
        </div>
        <h3>组套明细</h3>
        {items.map((l, i) => {
          const update = (v: Partial<typeof l>) =>
            set(items.map((x, j) => (j === i ? { ...x, ...v } : x)));
          return (
            <div className="row line" key={i}>
              <label>
                SKU
                <select
                  value={l.sku_id}
                  onChange={(e) => update({ sku_id: e.target.value })}
                >
                  <option value="">选择产品</option>
                  {d.skus.map((s) => (
                    <option value={s.id} key={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                订量
                <input
                  type="number"
                  value={l.qty}
                  onChange={(e) => update({ qty: Number(e.target.value) })}
                />
              </label>
              <label>
                单价 {cur}
                <input
                  type="number"
                  step="any"
                  value={l.price || ""}
                  onChange={(e) => update({ price: Number(e.target.value) })}
                />
              </label>
              <button
                disabled={items.length === 1}
                onClick={() => set(items.filter((_, j) => j !== i))}
              >
                移除
              </button>
            </div>
          );
        })}
        <button
          onClick={() => set([...items, { sku_id: "", qty: 500, price: 0 }])}
        >
          ＋ 添加 SKU
        </button>
        {!d.skus.length && (
          <button onClick={() => d.go("选品池")}>先添加货源</button>
        )}
        <p>{error || "预置运价仅用于测算。出单前核对承运报价与适用税制。"}</p>
        {result && (
          <>
            <div className="stats">
              {[
                ["实重 kg", result.actual],
                ["抛重 kg", result.volumetric],
                ["计费 kg", result.air],
                ["海运计费 m³", result.sea],
              ].map(([k, n]) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>{money(n)}</strong>
                </div>
              ))}
            </div>
            <p>
              体积 {Number(result.volume).toFixed(5)} m³　运费 ¥
              {money(result.freight)}　税金 ¥{money(result.tax)}　清关 ¥
              {money(result.clearance)}　损耗 ¥{money(result.losses)}
            </p>
            <h2>
              合计 {cur} {money(result.total)}　保本 {money(result.floor_price)}
              　
              {result.profit !== undefined && "净毛利 ¥" + money(result.profit)}{" "}
              <b>{result.health}</b>
            </h2>
            <p>各 SKU 同量试算 · CIF 按总销售额</p>
            <div className="row">
              {result.comparison.map((t) => (
                <button
                  key={t.qty}
                  onClick={() => set(items.map((i) => ({ ...i, qty: t.qty })))}
                >
                  {t.qty} 件 / 保本 {money(t.floor_price)} · {t.health}
                </button>
              ))}
            </div>
            <button
              className="primary"
              onClick={() =>
                act<Quote>("quotes", order, "POST", (q) => {
                  notice(q.number + " 已生成");
                  document.getElementById("pi")?.scrollIntoView();
                })
              }
            >
              生成形式发票
            </button>
          </>
        )}
      </section>
      <section id="pi">
        <h2>PI 中心 · 在线阅读</h2>
        {d.quotes.map((q) => (
          <article className="between" key={q.id}>
            <div>
              {q.buyer} · {q.currency} {money(q.total)}
              <small>
                {q.number} / {q.status} / {q.seconds} 秒
              </small>
            </div>
            {q.share_token && (
              <div className="row">
                <a
                  target="_blank"
                  rel="noreferrer"
                  href={"/q/" + q.share_token}
                >
                  在线 PI
                </a>
                <a
                  target="_blank"
                  rel="noreferrer"
                  href={"/q/" + q.share_token + "/pdf"}
                >
                  PDF
                </a>
                <button
                  onClick={() =>
                    navigator.clipboard
                      .writeText(location.origin + "/q/" + q.share_token)
                      .then(() => notice("已复制"))
                  }
                >
                  复制链接
                </button>
                <button
                  onClick={() =>
                    confirm("撤销后原链接将失效") &&
                    act("quotes/" + q.id + "/share", {}, "DELETE")
                  }
                >
                  撤销
                </button>
              </div>
            )}
          </article>
        ))}
      </section>
    </>
  );
}
