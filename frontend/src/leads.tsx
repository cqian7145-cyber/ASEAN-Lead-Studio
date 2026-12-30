import { useState } from "react";
import { X, Star, Plus, ArrowUpRight, Search, MapPin } from "lucide-react";
import { LAND } from "./land";
import {
  Company,
  Data,
  markets,
  useApi,
  form,
  act,
  notice,
  change,
  stages,
} from "./api";
const cities: [string, number, number, number, number][] = [
  ["吉隆坡", 101.69, 3.14, -78, -6],
  ["新加坡", 103.85, 1.3, -35, 37],
  ["槟城", 100.33, 5.414, -60, -6],
  ["雪兰莪", 101.52, 3.07, -82, 19],
  ["新山", 103.74, 1.49, 17, -7],
  ["马六甲", 102.19, 2.3, -76, 23],
  ["怡保", 101.09, 4.6, 17, -7],
  ["古晋", 110.35, 1.55, 12, -13],
  ["亚庇", 116.07, 5.98, -57, -12],
];
const x = (a: number) => (a - 97) * 33,
  y = (a: number) => (8 - a) * 33;
const land = LAND.map(
  (poly) =>
    "M" +
    poly.map(([a, b]) => x(a).toFixed(1) + "," + y(b).toFixed(1)).join("L") +
    "Z",
).join("");
export function MapView({
  companies,
  select,
}: {
  companies: Company[];
  select?: (s: string) => void;
}) {
  return (
    <div className="map">
      <svg viewBox="0 0 720 270" aria-label="新加坡、西马与东马物流分区">
        <defs>
          <pattern
            id="grid"
            width="33"
            height="33"
            patternUnits="userSpaceOnUse"
          >
            <path d="M33 0H0V33" fill="none" stroke="#b4d3d5" opacity=".42" />
          </pattern>
        </defs>
        <rect width="720" height="270" fill="url(#grid)" />
        <path d={land} fill="#bcd8c9" stroke="#88b6a9" strokeWidth=".9" />
        <path
          d="M157 160 Q380 -16 629 67 M226 221 Q343 119 440 213"
          strokeDasharray="4 6"
          stroke="#468a8d"
          fill="none"
        />
        <g fill="#628886" fontSize="15" letterSpacing="4">
          <text x="201" y="81">
            西马
          </text>
          <text x="540" y="202">
            东马
          </text>
        </g>
        {cities.map(([name, a, b, dx, dy]) => {
          const count = companies.filter((c) => c.city === name).length;
          const color =
            a > 108 ? "#d37630" : name === "新加坡" ? "#3065cb" : "#007d71";
          return (
            <g
              key={name}
              transform={"translate(" + x(a) + " " + y(b) + ")"}
              onClick={() => select?.(name)}
              style={{ cursor: "pointer" }}
            >
              <title>
                {name} · {count} 家
              </title>
              <circle r={8 + Math.sqrt(count) * 2} fill={color} opacity=".17" />
              <circle r={4 + Math.sqrt(count)} fill={color} stroke="white" />
              <text
                x={dx}
                y={dy}
                fontSize={14}
                fontWeight="600"
                fill="#173e46"
                stroke="#e7f3f2"
                paintOrder="stroke"
                strokeWidth={3}
              >
                {name}
                {count ? " " + count : ""}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
function List({ rows, d }: { rows: Company[]; d: Data }) {
  const [limit, set] = useState(40);
  return (
    <>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {["企业 / 地区", "市场", "经营信号", "销售阶段", "核验", ""].map(
                (x) => (
                  <th key={x}>{x}</th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((c) => (
              <tr key={c.id}>
                <td>
                  <button className="link" onClick={() => d.open(c.id)}>
                    {c.name}
                  </button>
                  <small>
                    {c.city}　{c.industry}
                  </small>
                </td>
                <td>{c.shipping_zone}</td>
                <td>
                  {c.signal}
                  <small>{c.eventDate}</small>
                </td>
                <td>
                  <b>{c.stage}</b>
                </td>
                <td>{c.verified ? "已核实" : "待核实"}</td>
                <td>
                  <button
                    aria-label="收藏"
                    onClick={() => change(c, { star: !c.star })}
                  >
                    <Star size={15} fill={c.star ? "#e59436" : "none"} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>没有匹配的客户</p>}
      {limit < rows.length && (
        <button onClick={() => set(limit + 40)}>加载更多</button>
      )}
    </>
  );
}
export function RadarPage(d: Data) {
  const [city, set] = useState("");
  const rows = d.companies.filter((c) => !city || c.city === city);
  return (
    <>
      <div className="stats">
        {[
          ["企业总数", d.companies.length],
          [
            "待审批触达",
            d.messages.filter(
              (m) => m.status === "pending" && m.due < Date.now() / 1000,
            ).length,
          ],
          ["已发报价", d.quotes.length],
          ["高意向阅读", d.quotes.filter((q) => q.seconds >= 15).length],
        ].map(([k, v]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
          </div>
        ))}
      </div>
      <div className="split">
        <section className="chart">
          <div className="between">
            <h2>
              <MapPin size={17} />
              新马商机分布
            </h2>
            <small>选择城市筛选</small>
          </div>
          <MapView
            companies={d.companies}
            select={(v) => set(city === v ? "" : v)}
          />
          <div className="legend">
            {["MY_WEST", "SG", "MY_EAST"].map((k) => (
              <span key={k}>
                {k}　{d.companies.filter((c) => c.shipping_zone === k).length}
              </span>
            ))}
          </div>
        </section>
        <section>
          <div className="between">
            <h2>重点跟进</h2>
            <button onClick={() => d.go("触达队列")}>
              <ArrowUpRight size={16} />
            </button>
          </div>
          {rows
            .filter((c) => !["已拒绝", "已成交"].includes(c.stage))
            .slice(0, 5)
            .map((c) => (
              <button key={c.id} className="focus" onClick={() => d.open(c.id)}>
                <span>{c.name.slice(0, 1)}</span>
                <div>
                  {c.name}
                  <small>
                    {c.signal} · {c.city}
                  </small>
                </div>
              </button>
            ))}
        </section>
      </div>
      <section>
        <div className="between">
          <h2>
            {city || "最新企业"} · {rows.length}
          </h2>
          {city ? (
            <button onClick={() => set("")}>清除城市</button>
          ) : (
            <button className="primary" onClick={() => d.go("客户发现")}>
              <Plus size={16} />
              发现客户
            </button>
          )}
        </div>
        <List d={d} rows={rows.slice(0, 8)} />
      </section>
    </>
  );
}
export function Companies(d: Data) {
  const [q, set] = useState("");
  return (
    <section>
      <div className="between">
        <input
          placeholder="搜索企业、城市或行业"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <button onClick={() => d.go("客户发现")}>录入企业</button>
      </div>
      <List
        rows={d.companies.filter((c) =>
          (c.name + c.industry + c.city + c.country_code)
            .toLowerCase()
            .includes(q.toLowerCase()),
        )}
        d={d}
      />
    </section>
  );
}
type Hit = {
  name: string;
  website: string;
  phone?: string;
  fact: string;
  source?: string;
};
export function Discovery(d: Data) {
  const [hits, set] = useState<Hit[]>([]),
    pack = d.packs[d.country];
  function capture(v: object) {
    act<Company>(
      "companies/capture",
      { ...v, country_code: d.country },
      "POST",
      (c) => d.open(c.id),
    );
  }
  return (
    <>
      <section>
        <h2>
          {markets[d.country]} · {pack.currency}
        </h2>
        <p>
          {pack.channel}　/　{pack.compliance}　/　
          {pack.tax === null ? "税率待核定" : pack.tax * 100 + "%"}
        </p>
        <p>{pack.template}</p>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            act<Hit[]>(
              "discovery",
              { ...form(e.currentTarget), country: d.country },
              "POST",
              (v) => {
                set(v);
                notice("返回 " + v.length + " 条候选");
              },
            );
          }}
        >
          <button type="button" onClick={()=>d.go("AI 获客")}>Places / 授权文件</button><select name="provider">
            {Object.entries(d.me.features).filter(([k])=>k!=="google").map(([k, v]) => (
              <option key={k} disabled={!v} value={k}>
                {k === "google" ? "Google Places" : k}
                {!v ? " · 未配置" : ""}
              </option>
            ))}
          </select>
          <input name="query" placeholder="城市、行业或采购关键词" required />
          <button className="primary">
            <Search size={16} />
            搜索
          </button>
        </form>
        {hits.map((h, i) => (
          <article key={i}>
            <h3>{h.name}</h3>
            <p>{h.fact}</p>
            <button onClick={() => capture(h)}>加入档案</button>
          </article>
        ))}
      </section>
      <div className="split">
        <section>
          <h2>手工录入</h2>
          <form
            className="grid"
            onSubmit={(e) => {
              e.preventDefault();
              capture(form(e.currentTarget));
            }}
          >
            {Object.entries({
              name: "企业名称",
              city: "所在城市",
              website: "官网 https://",
              industry: "行业",
              email: "商务邮箱",
              phone: "联系电话",
              whatsapp_e164: "WhatsApp",
              fact: "经营事实",
            }).map(([k, label]) => (
              <label key={k}>
                {label}
                <input required={k === "name"} name={k} />
              </label>
            ))}
            <button className="primary">保存企业</button>
          </form>
        </section>
        <section>
          <h2>导入名录</h2>
          <p>支持旧版 CSV 与当前空间的 JSON 备份。</p>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              act<{ added: number }>(
                "import",
                new FormData(e.currentTarget),
                "POST",
                (r) => notice("已导入 " + r.added + " 家"),
              );
            }}
          >
            <input required type="file" accept=".csv,.json" name="file" />
            <button>导入当前空间</button>
          </form>
        </section>
      </div>
    </>
  );
}
export function Drawer(d: Data & { id: string }) {
  const c = useApi<Company>("companies/" + d.id).data;
  if (!c) return null;
  const k = "companies/" + c.id;
  return (
    <div className="scrim" onClick={() => d.open("")}>
      <div className="drawer stack" onClick={(e) => e.stopPropagation()}>
        <div className="between">
          <h2>{c.name}</h2>
          <button onClick={() => d.open("")}>
            <X size={16} />
          </button>
        </div>
        <div className="row">
          <b>{c.shipping_zone}</b>
          {c.city} · {c.type}
          {/^https?:/.test(c.website) && (
            <a href={c.website} target="_blank" rel="noreferrer">
              官网 ↗
            </a>
          )}
        </div>
        <p>{c.fact}</p>
        <small>{d.packs[c.country_code]?.compliance}</small>
        <form
          className="grid"
          key={c.revision}
          onSubmit={(e) => {
            e.preventDefault();
            const v = form(e.currentTarget);
            change(c, {
              ...v,
              stores: Number(v.stores),
              verified: !!v.verified,
            });
          }}
        >
          <label>
            {c.country_code === "SG" ? "ACRA UEN" : "SSM / 注册号"}
            <input name="uen_or_ssm" defaultValue={c.uen_or_ssm} />
          </label>
          <label>
            合规标签
            <input
              name="tags"
              defaultValue={c.tags}
              placeholder="Halal / HSA"
            />
          </label>
          <label>
            信号日期
            <input name="eventDate" type="date" defaultValue={c.eventDate} />
          </label>
          <label>
            门店数
            <input type="number" name="stores" defaultValue={c.stores} />
          </label>
          <label>
            下次跟进
            <input name="due" type="date" defaultValue={c.due} />
          </label>
          <label>
            销售阶段
            <select name="stage" defaultValue={c.stage}>
              {stages.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label className="row">
            <input
              type="checkbox"
              name="verified"
              defaultChecked={c.verified}
            />
            已核实
          </label>
          <button>保存档案</button>
        </form>
        <div className="between">
          <h2>决策人 · {c.contacts.length}</h2>
          <button onClick={() => act(k + "/enrich")}>多页补全并验活</button>
        </div>
        {c.contacts.map((p) => (
          <article key={p.id}>
            <strong>
              {p.name || p.role}　{p.email || p.phone}
            </strong>
            <div className="row">
              {p.email && (
                <button onClick={() => act("contacts/" + p.id + "/verify")}>
                  验活 · {p.verify_status}
                </button>
              )}
              {p.wa_link.startsWith("https://wa.link/") && (
                <a href={p.wa_link}>WhatsApp</a>
              )}
              <button onClick={() => act("sequences", { contact_id: p.id })}>
                加入四步序列
              </button>
            </div>
          </article>
        ))}
        <form
          className="grid"
          onSubmit={(e) => {
            e.preventDefault();
            const el = e.currentTarget;
            act(k + "/contacts", form(el), "POST", () => el.reset());
          }}
        >
          {Object.entries({
            name: "姓名",
            role: "职务",
            email: "邮箱",
            whatsapp_e164: "WhatsApp",
          }).map(([k, v]) => (
            <input key={k} name={k} placeholder={v} />
          ))}
          <button>添加联系人</button>
        </form>
        <h2>证据快照</h2>
        {c.snapshots.map((s, i) => (
          <details key={i}>
            <summary>{s.url || "原始证据"}</summary>
            <p>{s.body}</p>
          </details>
        ))}
        <h2>跟进记录</h2>
        {c.events.map((e, i) => (
          <small key={i}>{e.text}</small>
        ))}
      </div>
    </div>
  );
}
export function Board(d: Data) {
  const funnel = useApi<Record<string, number>>("funnel");
  return (
    <>
      <section>
        <h2>销售漏斗 · 累计到达阶段</h2>
        {stages.map((s) => {
          const n = d.companies.filter((c) =>
            s === "已拒绝"
              ? c.stage === s
              : c.stage !== "已拒绝"
                ? stages.indexOf(c.stage) >= stages.indexOf(s)
                : s === "待开发",
          ).length;
          return (
            <div className="row" key={s}>
              {s}
              <progress value={n} max={d.companies.length || 1} />
              {n} 家 ·{" "}
              {d.companies.length
                ? Math.round((n / d.companies.length) * 100)
                : 0}
              %
            </div>
          );
        })}
      </section>
      <div className="kanban">
        {stages.map((s) => (
          <section
            key={s}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              const c = d.companies.find(
                (c) => c.id === e.dataTransfer.getData("text"),
              );
              if (c) change(c, { stage: s });
            }}
          >
            <h2>{s}</h2>
            {d.companies
              .filter((c) => c.stage === s)
              .map((c) => (
                <article
                  key={c.id}
                  draggable
                  onDragStart={(e) => e.dataTransfer.setData("text", c.id)}
                >
                  <button onClick={() => d.open(c.id)}>{c.name}</button>
                  <small>
                    {c.city}　{c.signal}
                  </small>
                </article>
              ))}
          </section>
        ))}
      </div>
    </>
  );
}
