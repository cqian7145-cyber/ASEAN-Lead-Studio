import { useState } from "react";
import { Data, Company, form, act, notice, useApi, date, session } from "./api";
type Advice = {
  reply: string;
  summary: string;
  intent: string;
  next_action: string;
  model: string;
};
export function Messages(d: Data) {
  const [cid, set] = useState(""),
    [reply, write] = useState(""),
    [advice, show] = useState<Advice>();
  const c = useApi<Company>(cid ? "companies/" + cid : "").data;
  return (
    <>
      <div className="split">
        <section>
          <h2>谈判助手</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              act<Advice>("negotiate", form(e.currentTarget), "POST", (r) => {
                write(r.reply);
                show(r);
              });
            }}
          >
            <select
              name="company_id"
              required
              value={cid}
              onChange={(e) => {
                set(e.target.value);
                show(undefined);
                write("");
              }}
            >
              <option value="">选择客户</option>
              {d.companies
                .filter((c) => c.country_code === d.country)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
            </select>
            <div className="row">
              <select name="provider">
                <option>deepseek</option>
                <option>gemini</option>
              </select>
              <select name="language">
                {[
                  "English",
                  "简体中文",
                  "Malay",
                  "Vietnamese",
                  "Thai",
                  "Indonesian",
                  "Filipino",
                ].map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
            </div>
            <textarea
              placeholder="粘贴询盘、客户需求和谈判条件"
              name="context"
              required
            />
            <button>生成回复</button>
          </form>
          {advice && (
            <p>
              {advice.model} · {advice.intent} / {advice.summary} ·{" "}
              {advice.next_action}
            </p>
          )}
        </section>
        <section>
          <h2>安排 D1 / D2 / D5 / D10</h2>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              act("sequences", form(e.currentTarget));
            }}
          >
            <select name="contact_id" required>
              <option value="">选择决策人</option>
              {c?.contacts.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ·{" "}
                  {p.email || p.phone || p.whatsapp_e164 || p.wa_link}
                </option>
              ))}
            </select>
            <select name="quote_id">
              <option value="">不附报价链接</option>
              {d.quotes
                .filter((q) => q.company_id === cid && q.share_token)
                .map((q) => (
                  <option value={q.id} key={q.id}>
                    {q.number}
                  </option>
                ))}
            </select>
            <textarea
              name="draft"
              value={reply}
              onChange={(e) => write(e.target.value)}
              placeholder="确认首封邮件，留空使用模板"
            />
            <button className="primary">生成四步待审队列</button>
          </form>
        </section>
      </div>
      <section>
        <h2>今日待处理与后续安排</h2>
        {!d.messages.length && <p>可从企业档案或谈判助手安排触达。</p>}
        {d.messages.map((m) => (
          <article key={m.id}>
            <div className="between">
              <strong>
                {d.companies.find((c) => c.id === m.company_id)?.name} ·{" "}
                {m.channel} / {m.step}
              </strong>
              <b>
                {m.status === "pending"
                  ? m.due > Date.now() / 1000
                    ? "计划中"
                    : "待审批"
                  : m.status}
              </b>
            </div>
            <p>
              {date(m.due)} ·{" "}
              {m.channel === "email"
                ? m.email + " / " + m.verify_status
                : m.phone}
              {!!m.opened && " · 已打开 " + date(m.opened)}
            </p>
            {m.status === "pending" ? (
              <>
                <form
                  className="row"
                  onSubmit={(e) => {
                    e.preventDefault();
                    act("messages/" + m.id, form(e.currentTarget), "PATCH");
                  }}
                >
                  <textarea name="draft" defaultValue={m.draft} />
                  <button>保存草稿</button>
                </form>
                <div className="row">
                  {m.wa_url && (
                    <a target="_blank" rel="noreferrer" href={m.wa_url}>
                      WhatsApp 预填 ↗
                    </a>
                  )}
                  <button onClick={() => d.open(m.company_id)}>
                    查看与验活
                  </button>
                  <button
                    className="primary"
                    disabled={
                      m.channel === "email" && m.verify_status !== "deliverable"
                    }
                    onClick={() =>
                      confirm(
                        m.channel === "email"
                          ? "确认发送已保存的邮件给 " + m.email + "？"
                          : "确认已手动发送？",
                      ) && act("messages/" + m.id + "/approve")
                    }
                  >
                    {m.channel === "email"
                      ? d.me.offline
                        ? "模拟审批发信"
                        : "批准发信"
                      : "确认已手动发送"}
                  </button>
                </div>
              </>
            ) : (
              <p>{m.draft}</p>
            )}
          </article>
        ))}
      </section>
    </>
  );
}
type Watch = {
  id: string;
  keyword: string;
  url: string;
  active: boolean;
  status: string;
  next_run: number;
};
export function Monitors(d: Data) {
  const jobs = useApi<Watch[]>("monitors", 15000),
    alerts = useApi<{ id: string; text: string; created_at: number }[]>(
      "alerts",
      15000,
    );
  return (
    <>
      <section>
        <h2>跟踪网站与采购信号</h2>
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            act("monitors", form(e.currentTarget));
          }}
        >
          <input name="url" type="url" placeholder="https:// 官网" />
          <input name="keyword" placeholder="或输入关键词" />
          <select name="provider">
            {Object.keys(d.me.features).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
          <select name="hours">
            {[1, 6, 24, 168].map((h) => (
              <option key={h} value={h}>
                每 {h} 小时
              </option>
            ))}
          </select>
          <button className="primary">创建监测</button>
        </form>
        {jobs.data?.map((j) => (
          <article key={j.id} className="between">
            <div>
              {j.url || j.keyword}
              <small>
                {j.status} · {j.active ? "下次 " + date(j.next_run) : "暂停中"}
              </small>
            </div>
            <div className="row">
              <button onClick={() => act("monitors/" + j.id, {}, "PATCH")}>
                {j.active ? "暂停" : "恢复"}
              </button>
              <button
                onClick={() =>
                  confirm("移除监测任务？") &&
                  act("monitors/" + j.id, {}, "DELETE")
                }
              >
                移除
              </button>
            </div>
          </article>
        ))}
      </section>
      <section>
        <h2>商机提醒与阅读动态</h2>
        {!alerts.data?.length && <p>还没有新提醒</p>}
        {alerts.data?.map((a) => (
          <article key={a.id}>
            {a.text}
            <small>{date(a.created_at)}</small>
          </article>
        ))}
      </section>
    </>
  );
}
type User = { email: string; id: string; role: string };
type Bill = {
  id: string;
  provider: string;
  delta: number;
  kind: string;
  cost_usd: number;
  prompt_tokens: number;
  completion_tokens: number;
  status: string;
};
export function Settings(d: Data) {
  const admin = ["owner", "admin"].includes(d.me.role);
  const team = useApi<User[]>(admin ? "team" : ""),
    settings = useApi<string[]>(admin ? "settings" : ""),
    ledger = useApi<Bill[]>(admin ? "ledger" : "");
  return (
    <>
      <section>
        <div className="between">
          <h2>
            {d.me.brand} · {d.me.role}
          </h2>
          <button
            onClick={() =>
              navigator.clipboard
                .writeText(session()!.token)
                .then(() =>
                  notice("已复制当前空间令牌，12 小时内有效，请妥善保管"),
                )
            }
          >
            复制插件 Token
          </button>
        </div>
        <div className="grid three">
          {Object.entries(d.me.plans).map(([k, v]) => (
            <article key={k}>
              <h3>
                {k} · ¥{v.monthly} / 月
              </h3>
              <p>
                {v.seats} 席位 · {v.search} 搜客 · {v.enrich} 补全 · {v.ai} AI
              </p>
              {d.me.plan === k ? (
                <b>当前套餐</b>
              ) : (
                d.me.checkout &&
                d.me.role === "owner" && (
                  <button
                    onClick={() =>
                      act<{ url: string }>(
                        "checkout",
                        { plan: k },
                        "POST",
                        (r) => location.assign(r.url),
                      )
                    }
                  >
                    订阅
                  </button>
                )
              )}
            </article>
          ))}
        </div>
      </section>
      {admin && (
        <>
          <section>
            <h2>团队成员</h2>
            {team.data?.map((u) => (
              <article className="between" key={u.id}>
                {u.email}
                {u.role !== "owner" && d.me.role === "owner" ? (
                  <select
                    value={u.role}
                    onChange={(e) =>
                      act("team/" + u.id, { role: e.target.value }, "PATCH")
                    }
                  >
                    <option>admin</option>
                    <option>sales</option>
                    <option>procurement</option>
                  </select>
                ) : (
                  u.role
                )}
              </article>
            ))}
            <form
              className="row"
              onSubmit={(e) => {
                e.preventDefault();
                act("team", form(e.currentTarget));
              }}
            >
              <input
                name="email"
                type="email"
                placeholder="成员邮箱"
                required
              />
              <input
                name="password"
                placeholder="新成员初始密码"
                type="password"
                minLength={8}
                required
              />
              <select name="role">
                <option>sales</option>
                <option>procurement</option>
                {d.me.role === "owner" && <option>admin</option>}
              </select>
              <button>添加成员</button>
            </form>
          </section>
          <section>
            <h2>品牌与外部服务</h2>
            <form
              className="row"
              onSubmit={(e) => {
                e.preventDefault();
                act("brand", form(e.currentTarget));
              }}
            >
              <input name="brand" defaultValue={d.me.brand} />
              <input
                name="logo"
                placeholder="https:// Logo"
                defaultValue={d.me.logo}
              />
              <button>保存品牌</button>
            </form>
            <p>
              已配置 · {settings.data?.join(" / ") || "无"}。飞书、企微填
              Webhook，Telegram 填 botToken|chatId，SMTP 填
              账号|密码。留空清除。
            </p>
            <form
              className="row"
              onSubmit={(e) => {
                e.preventDefault();
                const el = e.currentTarget;
                act("settings", form(el), "POST", () => {
                  el.reset();
                  notice("密钥设置已更新");
                });
              }}
            >
              <select name="name">
                {[
                  "feishu",
                  "wecom",
                  "telegram",
                  "smtp",
                  "deepseek",
                  "gemini",
                ].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
              <input name="value" type="password" placeholder="加密存储" />
              <button>更新配置</button>
            </form>
            {["deepseek", "gemini"].map((k) => (
              <button
                key={k}
                onClick={() =>
                  act<Advice>("probe/" + k, {}, "POST", (v) =>
                    notice(v.model + " 连接成功"),
                  )
                }
              >
                测试 {k}
              </button>
            ))}
          </section>
          <section>
            <h2>积分流水</h2>
            {ledger.data?.map((l) => (
              <article key={l.id}>
                {l.provider} · {l.kind}　{l.delta} Credits　{l.prompt_tokens} /{" "}
                {l.completion_tokens} tokens　USD {l.cost_usd} · {l.status}
              </article>
            ))}
          </section>
        </>
      )}
    </>
  );
}
