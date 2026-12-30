import { useState } from "react";
import { Data, act, useApi, form, date, notice, markets } from "./api";
import {
  P,
  Deal,
  Product,
  Match,
  Status,
  Task,
  l,
  empty,
  initial,
} from "./pipeline";
const stageNames: Record<string, string> = {
  qualified: "合格线索",
  contacted: "已建立联系",
  replied: "客户回复",
  needs: "需求确认",
  quoted: "报价",
  negotiation: "商务谈判",
  won: "成交",
  lost: "流失",
};
const name = (d: Data, id: string) =>
  d.companies.find((x) => x.id === id)?.name || id.slice(0, 8);
function select(d: Data, k: string, id: string) {
  sessionStorage.setItem("focus:" + k, id);
  d.go(k);
}
export function Catalog(d: Data) {
  const list = useApi<Product[]>(P + "products").data || [];
  return (
    <>
      {d.me.role !== "sales" && (
        <section>
          <div className="between">
            <h2>{l("添加商品", "Add product")}</h2>
            <button onClick={() => d.go("选品池")}>
              {l("管理供应商、MOQ 与采购价", "Manage suppliers, MOQ and costs")}{" "}
              ↗
            </button>
          </div>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const el = e.currentTarget,
                f = form(el);
              act(
                P + "products",
                {
                  ...f,
                  sku_id: f.sku_id || null,
                  expected_price: +f.expected_price,
                },
                "POST",
                () => el.reset(),
              );
            }}
          >
            <div className="fields">
              <label>
                {l("商品名称", "Product name")}
                <input name="name" required />
              </label>
              <label>
                {l("市场", "Market")}
                <select name="market" defaultValue={d.country}>
                  {Object.keys(markets).map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <label>
                {l("选品池关联", "Source SKU")}
                <select name="sku_id">
                  <option value="">—</option>
                  {d.skus.map((x) => (
                    <option value={x.id} key={x.id}>
                      {x.name} · MOQ {x.moq}
                    </option>
                  ))}
                </select>
              </label>
              {Object.entries({
                category: "品类",
                image: "公开图片 URL",
                specs: "规格",
                selling_points: "核心卖点",
                restrictions: "运输限制",
              }).map(([k, t]) => (
                <label key={k}>
                  {l(t, k)}
                  <input
                    name={k}
                    type={k === "image" ? "url" : "text"}
                    pattern={k === "image" ? "https://.*" : undefined}
                  />
                </label>
              ))}
              <label>
                {l("预期售价", "Target price")}
                <input name="expected_price" type="number" min="0" step=".01" />
              </label>
              <label>
                {l("币种", "Currency")}
                <input
                  name="currency"
                  required
                  defaultValue={d.packs[d.country].currency}
                  pattern="[A-Z]{3}"
                />
              </label>
            </div>
            <button className="primary">{l("保存商品", "Save product")}</button>
          </form>
        </section>
      )}
      <section>
        <h2>
          {l("在售目录", "Products")} · {list.length}
        </h2>
        {list.map((p) => (
          <article key={p.id} className="between">
            <div>
              <strong>
                {p.market} · {p.name}
              </strong>
              　{p.category}{" "}
              <small>
                {p.specs} {p.selling_points} · {p.restrictions || "—"}
              </small>
              {/^https:\/\//.test(p.image) && (
                <a target="_blank" rel="noreferrer" href={p.image}>
                  {l("图片", "Image")}
                </a>
              )}
            </div>
            {p.sku_id && (
              <span>SKU · {d.skus.find((x) => x.id === p.sku_id)?.name}</span>
            )}
            <b>
              {p.currency} {+p.expected_price || "—"}
            </b>
            <button onClick={() => select(d, "智能匹配", "p:" + p.id)}>
              {l("匹配客户", "Find buyers")}
            </button>
          </article>
        ))}
        {!list.length && empty()}
      </section>
    </>
  );
}
export function Matching(d: Data) {
  const products = useApi<Product[]>(P + "products").data || [],
    tasks = useApi<Task[]>(P + "tasks").data || [];
  const key = initial("智能匹配");
  const [p, product] = useState(key.startsWith("p:") ? key.slice(2) : ""),
    [c, company] = useState(key.startsWith("p:") ? "" : key);
  const list =
    useApi<Match[]>(
      P + "matches?" + new URLSearchParams({ product: p, company: c }),
    ).data || [];
  return (
    <section>
      <div className="between">
        <div className="row">
          <select value={p} onChange={(e) => product(e.target.value)}>
            <option value="">{l("全部商品", "All products")}</option>
            {products.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
          <select value={c} onChange={(e) => company(e.target.value)}>
            <option value="">{l("全部企业", "All accounts")}</option>
            {d.companies.map((x) => (
              <option key={x.id} value={x.id}>
                {x.name}
              </option>
            ))}
          </select>
        </div>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            act(P + "tasks/" + form(e.currentTarget).task + "/match");
          }}
        >
          <select name="task" required>
            {tasks.map((x) => (
              <option key={x.id} value={x.id}>
                {x.goal.slice(0, 20)}
              </option>
            ))}
          </select>
          <button disabled={!tasks.length}>{l("重新匹配", "Recompute")}</button>
        </form>
      </div>
      {list.map((x) => (
        <article key={x.id}>
          <div className="between">
            <button
              className="link"
              onClick={() => select(d, "企业情报", x.company_id)}
            >
              {name(d, x.company_id)} ×{" "}
              {products.find((p) => p.id === x.product_id)?.name}
            </button>
            <b>{Math.round(100 * x.confidence)}%</b>
          </div>
          <p>
            {x.reason} · {x.scenario}
          </p>
          <small>{x.pitch}</small>
        </article>
      ))}
      {!list.length &&
        empty(
          l(
            "请添加目标市场商品，并对完成研究的任务重新匹配。",
            "Add a product and recompute a researched task.",
          ),
        )}
    </section>
  );
}
export function Accounts(d: Data) {
  const deals = useApi<Deal[]>(P + "deals", 8000).data || [];
  return (
    <section>
      <div className="between">
        <h2>
          {l("已审核客户", "Approved accounts")} · {deals.length}
        </h2>
        <button onClick={() => d.go("企业发现")}>
          {l("审核新线索", "Review leads")}
        </button>
      </div>
      {deals.map((deal) => (
        <article key={deal.id}>
          <div className="between">
            <button className="link" onClick={() => d.open(deal.company_id)}>
              {name(d, deal.company_id)}
            </button>
            <b>
              {deal.origin} · {deal.stage}
            </b>
            <button onClick={() => select(d, "商务沟通", deal.company_id)}>
              {l("起草沟通", "Draft")}
            </button>
          </div>
          <details>
            <summary>
              {l("活动时间线与联系限制", "Timeline and suppression")}
            </summary>
            <Timeline id={deal.company_id} />
          </details>
        </article>
      ))}
      {!deals.length && empty()}
    </section>
  );
}
function Timeline({ id }: { id: string }) {
  const p = useApi<{
    activities: { id: string; created_at: number; text: string }[];
    preferences: { status: string; reason: string }[];
    sync: { external_id: string; kind: string }[];
  }>(P + "companies/" + id).data;
  return (
    <>
      {p?.activities.map((x) => (
        <p key={x.id}>
          {date(x.created_at)} · {x.text}
        </p>
      ))}
      {p?.sync.map((x) => (
        <small key={x.external_id}>
          {x.kind} · {x.external_id}
        </small>
      ))}
      <p>
        {p?.preferences[0]?.status || l("营销许可未知", "Consent unknown")} ·{" "}
        {p?.preferences[0]?.reason}
      </p>
      <form
        className="row"
        onSubmit={(e) => {
          e.preventDefault();
          act(
            P + "companies/" + id + "/preference",
            form(e.currentTarget),
            "PUT",
          );
        }}
      >
        <select name="status">
          <option value="unsubscribed">{l("退订", "Unsubscribe")}</option>
          <option value="refused">{l("拒绝联系", "Refused")}</option>
          <option value="blocked">{l("禁止联系", "Do not contact")}</option>
          <option value="allowed">
            {l("有许可 · 仅管理员", "Consented · admins only")}
          </option>
        </select>
        <input
          required
          name="reason"
          minLength={2}
          placeholder={l("理由或授权依据", "Reason / basis")}
        />
        <button>{l("保存偏好", "Update")}</button>
      </form>
    </>
  );
}
export function Funnel(d: Data) {
  const deals = useApi<Deal[]>(P + "deals", 4000).data || [],
    status = useApi<Status>(P + "status").data;
  return (
    <>
      <section className="between">
        <span>
          {l(
            "候选与研究阶段在企业发现中审核，审核通过后进入漏斗。",
            "Only reviewed prospects enter this pipeline.",
          )}
        </span>
        <button onClick={() => d.go("企业发现")}>
          {l("候选客户 → 企业研究", "Candidates → research")}
        </button>
      </section>
      <div className="kanban">
        {Object.entries(stageNames).map(([k, z]) => (
          <section key={k}>
            <h3>
              {l(z, k)} · {deals.filter((x) => x.stage === k).length}
            </h3>
            {deals
              .filter((x) => x.stage === k)
              .map((x) => (
                <article key={x.id}>
                  <button className="link" onClick={() => d.open(x.company_id)}>
                    {name(d, x.company_id)}
                  </button>
                  <p>
                    {x.origin} {x.proposed && " → " + x.proposed}
                  </p>
                  <small>{x.outcome}</small>
                  <form
                    className="stack"
                    onSubmit={(e) => {
                      e.preventDefault();
                      act(
                        P + "deals/" + x.id + "/stage",
                        form(e.currentTarget),
                      );
                    }}
                  >
                    <select name="stage" defaultValue={k}>
                      {Object.entries(stageNames).map(([s, t]) => (
                        <option key={s} value={s}>
                          {l(t, s)}
                        </option>
                      ))}
                    </select>
                    <textarea
                      name="note"
                      placeholder={l("跟进记录或成交原因", "Note or outcome")}
                    />
                    <button>{l("记录进展", "Log progress")}</button>
                  </form>
                  <div className="row">
                    <button
                      disabled={!status?.twenty}
                      onClick={() => {
                        if (
                          window.confirm(
                            l(
                              "将企业、联系人、商机和跟进记录同步至 Twenty？",
                              "Sync account, contacts, deal and notes to Twenty?",
                            ),
                          )
                        )
                          act(P + "deals/" + x.id + "/sync");
                      }}
                    >
                      ↑ Twenty
                    </button>
                    {x.origin === "twenty" && (
                      <button
                        onClick={() => act(P + "deals/" + x.id + "/pull")}
                      >
                        ↓ {l("拉取", "Pull")}
                      </button>
                    )}
                  </div>
                </article>
              ))}
          </section>
        ))}
      </div>
    </>
  );
}
type Draft = {
  id: string;
  company_id: string;
  channel: string;
  source: string;
  body: string;
  state: string;
  updated_at: number;
};
export function Outreach(d: Data) {
  const deals = useApi<Deal[]>(P + "deals").data || [],
    products = useApi<Product[]>(P + "products").data || [],
    drafts = useApi<Draft[]>(P + "drafts").data || [];
  const [selected, set] = useState(initial("商务沟通"));
  const key =
    deals.find((x) => x.company_id === selected)?.company_id ||
    deals[0]?.company_id;
  return (
    <>
      <section>
        <div className="between">
          <h2>
            {l(
              "审核只保存草稿，不会发信",
              "Approval saves a draft. No automatic sending.",
            )}
          </h2>
          <button onClick={() => d.go("触达队列")}>
            {l("触达队列", "Send queue")}
          </button>
        </div>
        {key ? (
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              const f = form(e.currentTarget);
              act(P + "companies/" + key + "/drafts", {
                ...f,
                product_id: f.product_id || null,
                model: !!f.model,
              });
            }}
          >
            <div className="fields">
              <select value={key} onChange={(e) => set(e.target.value)}>
                {deals.map((x) => (
                  <option key={x.id} value={x.company_id}>
                    {name(d, x.company_id)}
                  </option>
                ))}
              </select>
              <select name="product_id">
                <option value="">{l("产品系列", "Product range")}</option>
                {products.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.name}
                  </option>
                ))}
              </select>
              <select name="channel">
                {[
                  "email",
                  "whatsapp",
                  "linkedin",
                  "recommendation",
                  "quote",
                  "followup",
                  "translate",
                ].map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
              <input name="language" defaultValue="English" required />
            </div>
            <textarea
              placeholder={l(
                "模型上下文 / 待翻译原文",
                "Model context / text to translate",
              )}
              name="context"
            />
            <div className="between">
              <label className="row">
                <input type="checkbox" name="model" disabled={d.me.offline} />
                {l(
                  "使用模型 · 多语种或翻译需要此项",
                  "Use model · required for translation",
                )}
              </label>
              <button className="primary">
                {l("生成草稿", "Create draft")}
              </button>
            </div>
          </form>
        ) : (
          empty(l("请先审核客户", "Review a lead first."))
        )}
      </section>
      {drafts
        .filter((x) => x.company_id === key)
        .map((x) => (
          <section key={x.id}>
            <div className="between">
              <h3>
                {x.channel} · {x.source}
              </h3>
              <b>{x.state}</b>
            </div>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                act(
                  P + "drafts/" + x.id,
                  {
                    body: form(e.currentTarget).body,
                    approve:
                      (e.nativeEvent as SubmitEvent).submitter?.id ===
                      "approve-" + x.id,
                  },
                  "PUT",
                );
              }}
            >
              <textarea
                key={x.body}
                rows={7}
                name="body"
                defaultValue={x.body}
                disabled={x.state === "blocked"}
              />
              {x.state !== "blocked" && (
                <div className="row">
                  <button>{l("保存修改", "Edit")}</button>
                  <button id={"approve-" + x.id}>
                    {l("批准草稿", "Approve")}
                  </button>
                  {x.state === "approved" && (
                    <button
                      type="button"
                      onClick={() =>
                        navigator.clipboard
                          .writeText(x.body)
                          .then(() => notice(l("已复制", "Copied")))
                      }
                    >
                      {l("复制已批准版本", "Copy approved")}
                    </button>
                  )}
                </div>
              )}
            </form>
          </section>
        ))}
    </>
  );
}
type Run = {
  id: string;
  action: string;
  task_id: string;
  result: string;
  state: string;
  attempts: number;
  next_run: number;
  updated_at: number;
};
export function Jobs() {
  const jobs = useApi<Run[]>(P + "runs", 3000);
  const [id, set] = useState("");
  const history = useApi<
    { phase: string; detail: string; created_at: number; id: string }[]
  >(id ? P + "runs/" + id + "/events" : "", 3000);
  return (
    <section>
      <h2>
        {l("执行历史 · 最近 200 步", "Workflow history · last 200 steps")}
      </h2>
      {jobs.data?.map((x) => (
        <article key={x.id}>
          <div className="between">
            <button
              className="link"
              onClick={() => set(x.id === id ? "" : x.id)}
            >
              {x.action} · {(x.task_id || x.id).slice(0, 8)}
            </button>
            <small>
              {date(x.updated_at)} · {x.attempts} {l("次失败", "failures")}{" "}
              {x.state === "queued" && date(x.next_run)}
            </small>
            <b>
              {x.state} · {x.result}
            </b>
          </div>
          {id === x.id &&
            history.data?.map((e) => (
              <p key={e.id}>
                {date(e.created_at)} · {e.phase} · {e.detail}
              </p>
            ))}
        </article>
      ))}
      {!jobs.data?.length && empty(jobs.error?.message)}
    </section>
  );
}
export function Integrations(d: Data) {
  const status = useApi<Status>(P + "status").data;
  const admin = ["owner", "admin"].includes(d.me.role);
  const audits = useApi<
    { action: string; created_at: number; id: string; target: string }[]
  >(admin ? P + "audit" : "");
  return (
    <>
      <section>
        <div className="between">
          <h2>
            {l(
              "服务开关 · 仅表示配置状态",
              "Integrations · configuration only",
            )}
          </h2>
          <button onClick={() => d.go("团队设置")}>
            {l("权限、密钥与通知", "Roles, keys and alerts")}
          </button>
        </div>
        <div className="row">
          {status &&
            Object.entries(status)
              .filter(([, v]) => typeof v === "boolean")
              .map(([k, v]) => (
                <b key={k} className={v ? "" : "warn"}>
                  {k} · {v ? "ON" : "OFF"}
                </b>
              ))}
        </div>
        <p>
          This product includes software developed by UncleCode
          (https://x.com/unclecode) as part of the Crawl4AI project
          (https://github.com/unclecode/crawl4ai).
        </p>
      </section>
      {admin && (
        <>
          <section>
            <h2>Twenty CRM · REST</h2><button disabled={!status?.twenty} onClick={()=>act(P+"twenty/pull")}>{l("拉取已关联商机变更","Refresh linked opportunities")}</button>
            <p>
              {l(
                "须先配置 TWENTY_URL。填写工作区实际的阶段枚举值与可选自定义字段名。",
                "Set TWENTY_URL first. Enter the workspace's stage values and optional custom field names.",
              )}
            </p>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                const el = e.currentTarget,
                  f = form(el);
                const stages = Object.fromEntries(
                  Object.keys(stageNames).map((k) => [k, f[k]]),
                );
                const mapping = Object.fromEntries(
                  Object.entries(f).filter(
                    ([k, v]) => k !== "token" && !(k in stages) && v,
                  ),
                );
                act(
                  P + "twenty",
                  { stages, mapping, token: f.token },
                  "POST",
                  () => {
                    el.reset();
                    notice(l("配置已保存", "Configuration saved"));
                  },
                );
              }}
            >
              <input
                name="token"
                type="password"
                autoComplete="off"
                placeholder="Workspace API key"
                required
              />
              <div className="fields">
                {Object.keys(stageNames).map((k) => (
                  <label key={k}>
                    {k}
                    <input name={k} required />
                  </label>
                ))}
              </div>
              <div className="fields">
                {["country", "city", "score", "studioId", "industry"].map(
                  (k) => (
                    <label key={k}>
                      {k}
                      <input name={k} />
                    </label>
                  ),
                )}
              </div>
              <button>{l("保存连接", "Save connection")}</button>
            </form>
          </section>
          <section>
            <h2>{l("审计记录", "Audit trail")}</h2>
            {audits.data?.map((x) => (
              <p key={x.id}>
                {date(x.created_at)} · {x.action} · {x.target.slice(0, 8)}
              </p>
            ))}
          </section>
        </>
      )}
    </>
  );
}
