import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Sparkles,
  ScanSearch,
  FileSearch,
  BookUser,
  Package,
  Combine,
  ChartNoAxesColumn,
  MessageCircle,
  Workflow,
  ChartPie,
  SlidersHorizontal,
  Radar,
  Search,
  Warehouse,
  Calculator,
  MessagesSquare,
  Columns3,
  Activity,
  Settings2,
  LogOut,
  Globe2,
  ArrowRight,
  Layers3,
  Building2,
} from "lucide-react";
import {
  client,
  session,
  login,
  api,
  act,
  useApi,
  markets,
  form,
  Session,
  Company,
  Me,
  Pack,
  Sku,
  Quote,
  Message,
  Data,
} from "./api";
import {
  RadarPage,
  Companies,
  Discovery,
  Drawer,
  Board,
  MapView,
} from "./leads";
import { Products, Quotes } from "./trade";
import { Messages, Monitors, Settings } from "./operations";
import {
  Overview,
  Analytics,
  Tasks,
  Intelligence,
  Tools,
  DiscoveryDesk,
  l,
  labels,
  en,
} from "./pipeline";
import {
  Accounts,
  Catalog,
  Matching,
  Funnel,
  Outreach,
  Jobs,
  Integrations,
} from "./sales";
import "./studio.css";
import "./pipeline.css";
const routes = [
  ["概览", LayoutDashboard, Overview],
  ["AI 获客", Sparkles, Tasks],
  ["企业发现", ScanSearch, DiscoveryDesk],
  ["企业情报", FileSearch, Intelligence],
  ["客户资产", BookUser, Accounts],
  ["商品管理", Package, Catalog],
  ["智能匹配", Combine, Matching],
  ["销售漏斗", ChartNoAxesColumn, Funnel],
  ["商务沟通", MessageCircle, Outreach],
  ["自动化任务", Workflow, Jobs],
  ["数据分析", ChartPie, Analytics],
  ["系统设置", SlidersHorizontal, Integrations],
  ["商机雷达", Radar, RadarPage],
  ["客户发现", Search, Discovery],
  ["企业档案", Building2, Companies],
  ["选品池", Warehouse, Products],
  ["组套报价", Calculator, Quotes],
  ["触达队列", MessagesSquare, Messages],
  ["销售看板", Columns3, Board],
  ["监测中心", Activity, Monitors],
  ["团队设置", Settings2, Settings],
] as const;
function Mark() {
  return (
    <div className="mark">
      <Layers3 size={31} />
      <span>
        ASEAN <small>Lead Studio</small>
      </span>
    </div>
  );
}
function Login() {
  const [error, set] = useState("");
  const [local, mode] = useState(false);
  useEffect(() => {
    fetch("/health")
      .then((r) => r.json())
      .then((r) => mode(r.offline))
      .catch(() => set("无法连接工作台"));
  }, []);
  return (
    <div className="entry">
      <section>
        <Mark />
        <h1>
          把东南亚商机
          <br />
          带到报价桌前。
        </h1>
        <p>新马客户发现 · 多厂组套 · 跨境到门报价</p>
        <MapView companies={[]} />
      </section>
      <form
        className="stack"
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            login(await api<Session>("login", form(e.currentTarget)));
          } catch (e) {
            set((e as Error).message);
          }
        }}
      >
        <h2>登录采销工作台</h2>
        <label>
          邮箱
          <input
            required
            type="email"
            name="email"
            autoComplete="username"
            key={String(local)}
            defaultValue={local ? "owner@studio.local" : ""}
          />
        </label>
        <label>
          密码
          <input
            required
            type="password"
            name="password"
            autoComplete="current-password"
          />
        </label>
        {error && <strong>{error}</strong>}
        <button className="primary">
          登录 <ArrowRight size={16} />
        </button>
        {local && <small>离线环境 · 本地初始密码 Local-Studio-2026</small>}
      </form>
    </div>
  );
}
function Studio({ auth }: { auth: Session }) {
  const [page, go] = useState(
      decodeURIComponent(location.hash.slice(1)) || routes[0][0],
    ),
    [drawer, open] = useState(""),
    [country, setCountry] = useState("SG"),
    [msg, toast] = useState("");
  const me = useApi<Me>("me"),
    companies = useApi<Company[]>("companies", 6000),
    skus = useApi<Sku[]>("sourcing/skus"),
    quotes = useApi<Quote[]>("quotes", 15000),
    packs = useApi<Record<string, Pack>>("packs"),
    messages = useApi<Message[]>("messages", 30000);
  useEffect(() => {
    let t: number;
    const handler = (e: Event) => {
      toast((e as CustomEvent).detail);
      clearTimeout(t);
      t = window.setTimeout(() => toast(""), 4200);
    };
    window.addEventListener("toast", handler);
    return () => window.removeEventListener("toast", handler);
  }, []);
  useEffect(() => {
    window.history.replaceState(null, "", "#" + encodeURIComponent(page));
    open("");
    window.scrollTo(0, 0);
  }, [page]);
  const failure = [me, companies, skus, packs, quotes, messages].find(
    (q) => q.isError,
  );
  if (failure)
    return (
      <section>
        {failure.error?.message}
        <button onClick={() => failure.refetch()}>重试</button>
        <button onClick={() => login()}>退出</button>
      </section>
    );
  if (!me.data || !packs.data) return <section>正在载入工作空间…</section>;
  const data: Data = {
    me: me.data,
    companies: companies.data || [],
    skus: skus.data || [],
    quotes: quotes.data || [],
    messages: messages.data || [],
    packs: packs.data,
    country,
    setCountry,
    go,
    open,
  };
  const Page = routes.find((r) => r[0] === page)?.[2] || RadarPage;
  const m = me.data;
  return (
    <div className="shell">
      <aside>
        <Mark />
        <nav>
          {routes.map(([name, Icon]) => (
            <button
              key={name}
              className={page === name ? "selected" : ""}
              onClick={() => go(name)}
            >
              <Icon size={18} />
              {l(name, labels[name])}
            </button>
          ))}
        </nav>
        <button onClick={() => login()}>
          <LogOut size={16} />
          {m.role} · {l("退出", "Sign out")}
        </button>
      </aside>
      <main>
        <header>
          <div className="row">
            <select
              aria-label="工作空间"
              value={auth.tenant_id}
              onChange={(e) =>
                act<Session>(
                  "switch",
                  { tenant_id: e.target.value },
                  "POST",
                  login,
                )
              }
            >
              {auth.spaces.map((t) => (
                <option value={t.id} key={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
            <Globe2 size={17} />
            <select
              aria-label="国家"
              value={country}
              onChange={(e) => setCountry(e.target.value)}
            >
              {Object.entries(markets).map(([k, v]) => (
                <option key={k} value={k}>
                  {en ? k : v + " · " + k}
                </option>
              ))}
            </select>
          </div>
          <Tools {...data} />
          <div className="row">
            {m.offline && <b className="warn">{l("离线", "Offline")}</b>}
            <b>{m.plan}</b>
            <small>
              {l("搜客", "Search")} {m.search}　{l("补全", "Enrich")} {m.enrich}
              　AI {m.ai}
            </small>
          </div>
        </header>
        <div className="content">
          <div className="between">
            <h1>{l(page, labels[page])}</h1>
            <small>
              {en ? country : data.packs[country].route}　/　
              {data.packs[country].channel}
            </small>
          </div>
          <Page {...data} key={m.id + country + page} />
        </div>
      </main>
      {drawer && <Drawer {...data} id={drawer} key={drawer} />}{" "}
      {msg && (
        <div className="toast" role="status">
          {msg}
        </div>
      )}
    </div>
  );
}
const auth = session();
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    {auth ? <Studio auth={auth} /> : <Login />}
  </QueryClientProvider>,
);
