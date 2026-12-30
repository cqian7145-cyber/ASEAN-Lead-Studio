import {useState} from 'react'
import {ArrowUpRight,Bell,Search,ArrowRight,Workflow,CircleCheck,ScanSearch} from 'lucide-react'
import {Data, useApi, act, form, notice, session, date, markets, Person} from './api'
export const en=localStorage.getItem('lang')==='en'
export const l=(zh:string,english:string)=>en?english:zh
export const labels:Record<string,string>={'概览':'Overview','AI 获客':'AI prospecting','企业发现':'Discovery','企业情报':'Intelligence','客户资产':'Accounts','商品管理':'Catalog','智能匹配':'Matching','销售漏斗':'Pipeline','商务沟通':'Outreach','自动化任务':'Workflows','数据分析':'Analytics','系统设置':'Integrations','商机雷达':'Market radar','客户发现':'Quick search','企业档案':'Directory','选品池':'Sourcing','组套报价':'Quotations','触达队列':'Send queue','销售看板':'Kanban','监测中心':'Monitors','团队设置':'Team'}
export const P="pipeline/"
export type Task={id:string;goal:string;country:string;provider:string;research:string;status:string;spent:number;budget:number;created_at:number;plan:{persona:string;area:string;industry:string;categories:string[];keywords:string[];local_keywords:string[];filters:string[];estimate:number;model:boolean};progress:{total?:number;done?:number;failed?:number;suppressed?:number}}
export type Candidate={id:string;name:string;website:string;city:string;country_code:string;industry:string;phone:string;address:string;state:string;updated_at:number;grade:string;score:number|null;preference:string;task_id:string;provider:string;rating:string;source_url:string}
export type Deal={id:string;company_id:string;stage:string;task_id:string;origin:string;proposed:string;outcome:string}
export type Match={company_id:string;product_id:string;id:string;reason:string;scenario:string;pitch:string;confidence:number}
export type Product={id:string;name:string;market:string;image:string;specs:string;category:string;sku_id:string;selling_points:string;restrictions:string;currency:string;expected_price:number}
export type Status={twenty:boolean;online:boolean;crawl4ai:boolean;directory:boolean;models:boolean;stages:string[]}
type Metric=Record<string,number|null>
type Profile={scores:{task_id:string;id:string;grade:string;version:string;value:number|null;reasons:Record<string,{points:number;weight:number;why:string;evidence:string[]}>}[];evidence:{task_id:string;id:string;kind:string;url:string;excerpt:string;category:string;confidence:number;verified:boolean;created_at:number}[];contacts:Person[];profiles:{task_id:string;unknown:{fields:string[]};hypotheses:{method:string;procurement_scenario:string;uncertainty:string;recommendation:string}}[];activities:{id:string;created_at:number;text:string}[];preferences:{status:string}[];sync:{kind:string;external_id:string}[]}
const focus=(d:Data,k:string,id:string)=>{sessionStorage.setItem('focus:'+k,id);d.go(k)}
export const initial=(k:string)=>sessionStorage.getItem("focus:"+k)||""
export const empty=(text=l('暂无记录','No records yet'))=><p className="quiet">{text}</p>
export function Tools(d:Data){
 const [q,set]=useState(''),[show,toggle]=useState(false)
 const result=useApi<{id:string;name:string;city:string}[]>(q?P+'search?q='+encodeURIComponent(q):'')
 const alerts=useApi<{id:string;text:string}[]>('alerts',20000).data||[]
 return <div className="row tools"><Search size={16}/><input placeholder={l('搜索企业、城市、电话','Search accounts')} value={q} onChange={e=>set(e.target.value)}/>
 {q&&<section className="pop">{(result.data||[]).map(c=><button key={c.id} onClick={()=>{d.open(c.id);set('')}}>{c.name} · {c.city}</button>)}</section>}
 <button aria-label="Notifications" onClick={()=>toggle(!show)}><Bell size={16}/>{alerts.length}</button>{show&&<section className="pop">{alerts.slice(0,12).map(x=><p key={x.id}>{x.text}</p>)}{!alerts.length&&empty()}</section>}
 <button onClick={()=>{localStorage.setItem('lang',en?'zh':'en');location.reload()}}>{en?'中文':'EN'}</button></div>
}
const metrics:Record<string,string>={discovered:l("新发现企业","Discovered"),researched:l("已研究企业","Researched"),qualified:l("合格销售线索","Qualified"),contacted:l("已建立联系","Contacted"),replied:l("有效回复","Replied"),quotes:l("报价单","Quotes"),won:l("成交","Won"),conversion:l("成交转化率","Win rate"),ai_usd:l("AI 成本 · USD","AI cost · USD"),cost_per_lead:l("每条线索 · USD","Cost / lead · USD")}
export function Overview(d:Data){
 const k=useApi<Metric>(P+'metrics',8000)
 const tasks=useApi<Task[]>(P+'tasks',4000).data||[]
 const rows=useApi<Candidate[]>(P+'candidates',8000).data||[]
 const m=k.data
 const next=[...new Map(rows.filter(x=>x.score!=null&&!['refused','blocked','unsubscribed'].includes(x.preference)).map(c=>[c.id,c])).values()].sort((a,b)=>(b.score||0)-(a.score||0)).slice(0,5)
 return <><section className="hero between"><div><small>ASEAN · SALES INTELLIGENCE</small><h2>{l('从目标市场到合格商机','From target market to opportunity')}</h2><p>{l('用授权名录或企业官网研究客户。每个得分都能回到原始证据。','Review company evidence before moving leads into your CRM.')}</p></div><button className="primary" onClick={()=>d.go('AI 获客')}>{l('创建获客任务','New search')} <ArrowRight size={17}/></button></section>
 {m?<section className="kpis">{Object.entries(metrics).map(([key,label])=><div key={key}><small>{label}</small><strong>{m[key]??'—'}{key==='conversion'&&m[key]!=null?'%':''}</strong></div>)}</section>:<section>{k.error?.message||'…'}</section>}
 <div className="twocol"><section><div className="between"><h2><ScanSearch size={18}/> {l('优先研究','Priority leads')}</h2><button className="link" onClick={()=>d.go("企业发现")}>{l('查看全部','View all')} ↗</button></div>
 {next.map(c=><article key={c.id} className="between"><button className="link" onClick={()=>focus(d,"企业情报",c.id)}>{c.name}</button><b>{c.grade} · {c.score}</b></article>)}
 {!next.length&&empty(l("等待第一份有证据的评分。可先在商品管理添加产品。","Add products and start a search for evidence-based scores."))}
 <button onClick={()=>d.go('商机雷达')}>{d.companies.length} {l('家在库企业 · 查看市场分布','accounts · Market map')} <ArrowUpRight size={16}/></button></section>
 <section><div className="between"><h2><Workflow size={17}/> {l('最近任务','Recent workflows')}</h2><button className="link" onClick={()=>d.go("自动化任务")}>{l("运行日志","Logs")} ↗</button></div>{tasks.slice(0,5).map(t=><article key={t.id}><button className="link" onClick={()=>focus(d,"企业发现",t.id)}>{t.goal}</button><div className="between"><small>{date(t.created_at)} · {t.country}</small><b>{t.status}</b></div></article>)}{!tasks.length&&empty()}</section></div></>
}
export function Analytics(d:Data){
 const deals=useApi<Deal[]>(P+"deals").data||[],rows=useApi<Candidate[]>(P+"candidates").data||[]
 const stat=useApi<Status>(P+"status").data
 return <><Overview {...d}/><div className="twocol"><section><h2>{l('商机阶段分布','Current opportunity stages')}</h2>{stat?.stages.slice(2).map(stage=>{const n=deals.filter(x=>x.stage===stage).length;return <p className="between" key={stage}>{stage}<progress max={deals.length||1} value={n}/> {n}</p>})}</section><section><h2>{l('来源归因 · 发现 / 成交','Attribution · found / won')}</h2>{[...new Set(rows.map(c=>c.provider))].map(provider=>{const ids=new Set(rows.filter(c=>c.provider===provider).map(x=>x.id));return <p key={provider}>{provider} · {ids.size} / {deals.filter(x=>ids.has(x.company_id)&&x.stage==="won").length}</p>})}<small>{l('按来源去重，多来源企业可在多组出现。成本仅计模型，不含外部名录或运维费用。','Distinct per source. Multi-source accounts can appear in multiple groups. Model costs only.')}</small></section></div></>
}
const actions:Record<string,string[]>={draft:["start","cancel"],running:["pause","cancel"],paused:["resume","cancel"],failed:["retry","cancel"],needs_sources:["cancel"]}
const titles:Record<string,string>={start:"确认启动",cancel:"取消",pause:"暂停",retry:"重试",resume:"恢复"}
const weights={fit:30,demand:25,value:15,reach:15,trust:15}
export function Tasks(d:Data){
 const tasks=useApi<Task[]>(P+'tasks',3000),status=useApi<Status>(P+'status').data
 const [busy,set]=useState(false)
 return <><section><h2>{l('描述你要找的采购客户','Who would buy your products?')}</h2>
 <form className="stack" onSubmit={async e=>{e.preventDefault();if(busy)return;const f=form(e.currentTarget);set(true);await act(P+"tasks",{goal:f.goal,provider:f.provider,research:f.research,model:!!f.model,country:f.country||null,city:f.city,industry:f.industry,area:f.area,business_type:f.type,max_results:+f.limit,budget:+f.budget,weights:Object.fromEntries(Object.keys(weights).map(k=>[k,+f[k]]))});set(false)}}>
 <textarea name="goal" required rows={3} placeholder={l("寻找新加坡可能采购美甲灯、美甲工具与美甲收纳用品的连锁店、批发商和经销商","Find nail salons and beauty supply distributors in Singapore")}/>
 <div className="fields"><label>{l("市场","Market")}<select name="country" defaultValue=""><option value="">{l('从描述识别','Detect from text')}</option>{Object.keys(markets).map(m=><option key={m}>{m}</option>)}</select></label>{[['city','城市'],['area','区域'],['industry','行业'],['type','客户类型']].map(([k,z])=><label key={k}>{l(z,k)}<input name={k}/></label>)}</div>
 <div className="fields"><label>{l("数据来源","Source")}<select name="provider"><option value="import">{l("授权导入","Authorized files")}</option><option value="gosom">gosom · CSV / JSON</option>{["directory","google","serper","tavily","searxng"].map(p=><option disabled={!status?.online} key={p}>{p}</option>)}</select></label>
 <label>{l("研究方式","Research")}<select name="research"><option value="provided">{l('文件证据','File evidence')}</option><option value="direct" disabled={!status?.online}>HTTPS</option><option disabled={!status?.crawl4ai} value="crawl4ai">Crawl4AI</option></select></label>
 <label>{l("记录上限","Record limit")}<input required name="limit" type="number" min="1" max="100" defaultValue="10"/></label><label>{l("积分上限","Credit cap")}<input name="budget" type="number" min="0" max="500" defaultValue="25"/></label></div>
 <details><summary>{l('评分权重 · 总计 100','Weights · total 100')}</summary><div className="fields">{Object.entries(weights).map(([k,v])=><label key={k}>{k}<input name={k} type="number" min="0" max="100" required defaultValue={v}/></label>)}</div></details>
 <div className="between"><label className="row"><input type="checkbox" disabled={!status?.online} name="model"/>{l("模型规划与推断 · 生成画像即调用模型，默认本地规则","Use model for ICP and inference · planning consumes quota immediately")}</label><button className="primary" disabled={busy}>{l("生成画像","Build ICP")}</button></div></form></section>
 {tasks.error?.message}{tasks.data?.map(t=><section key={t.id}><div className="between"><h2>{t.goal}</h2><b>{t.status} · {t.country}</b></div>
 <p>{t.plan.area} · {t.plan.industry} · {t.plan.persona}</p><div className="row">{[...t.plan.keywords,...t.plan.local_keywords].map((x,i)=><b key={i}>{x}</b>)}</div><p>{t.plan.filters.join(' · ')}</p><p>{t.provider} / {t.research} · {t.plan.model?"AI":"Rules"} · {l("预计积分","Estimate")} {t.plan.estimate} · {l("已用","Used")} {t.spent} / {t.budget}</p>
 {t.status==="draft"&&["import","gosom"].includes(t.provider)&&<form className="row" onSubmit={e=>{e.preventDefault();act<{staged:number}>(P+'tasks/'+t.id+'/import',new FormData(e.currentTarget),'POST',x=>notice(l("新增来源 ","Staged ")+x.staged))}}><input name="file" type="file" required accept=".csv,.json,.jsonl,.ndjson"/><label className="row"><input name="authorized" value="true" required type="checkbox"/>{l("已获采集、存储与使用授权","I have permission to collect, store and use this data")}</label><button>{l("导入文件","Import file")}</button></form>}
 {t.provider==='google'&&<Places id={t.id}/>}
 <div className="between"><small>{date(t.created_at)} · {t.progress.done||0}/{t.progress.total||0} · {l("失败","Failed")} {t.progress.failed||0} · {l("禁联","Suppressed")} {t.progress.suppressed||0}</small>
 <div className="row">{actions[t.status]?.map(op=><button key={op} className={op==="start"?"primary":""} onClick={()=>act(P+'tasks/'+t.id+'/control/'+op)}>{l(titles[op],op)}</button>)}<button onClick={()=>focus(d,'企业发现',t.id)}>{l("查看结果","Results")}</button></div></div></section>)}</>
}
function Places({id}:{id:string}){
 const rows=useApi<{id:string;external_id:string;url:string;company_id:string}[]>(P+'tasks/'+id+'/places',8000)
 return <>{rows.data?.filter(x=>!x.company_id).map(x=><form className="row" key={x.id} onSubmit={e=>{e.preventDefault();act(P+'places/'+x.id+'/resolve',{...form(e.currentTarget),authorized:true})}}><a target="_blank" rel="noreferrer" href={x.url}>Google Maps · {x.external_id}</a>{["name","website","source_url","evidence"].map(key=><input key={key} name={key} placeholder={key} required/>)}<label className="row"><input required type="checkbox"/>{l("独立来源已核实授权","Authorized independent source")}</label><button>{l("关联","Link")}</button></form>)}</>
}
export function DiscoveryDesk(d:Data){
 const tasks=useApi<Task[]>(P+"tasks").data||[]
 const [id,choose]=useState(initial("企业发现")),[q,search]=useState(""),[grade,rank]=useState(""),[country,market]=useState(""),[selected,set]=useState<string[]>([])
 const key=tasks.some(x=>x.id===id)?id:tasks[0]?.id||""
 const result=useApi<Candidate[]>(key?P+"candidates?"+new URLSearchParams({task:key,q,grade,country}):'',4000)
 const rows=result.data||[],all=rows.map(x=>x.id)
 const body={task_id:key,companies:selected.filter(id=>all.includes(id))}
 async function download(){
 const r=await fetch('/api/v1/pipeline/export',{method:'POST',headers:{Authorization:'Bearer '+session()?.token,'Content-Type':'application/json'},body:JSON.stringify(body)})
 if(!r.ok)return notice(l('导出失败','Export failed'))
 const a=document.createElement('a');a.href=URL.createObjectURL(await r.blob());a.download='leads.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }
 return <section><div className="row"><select aria-label="Task" value={key} onChange={e=>{choose(e.target.value);set([])}}>{tasks.map(t=><option value={t.id} key={t.id}>{t.goal.slice(0,32)} · {date(t.created_at)}</option>)}</select><input placeholder={l("企业 / 行业 / 城市","Company / sector / city")} value={q} onChange={e=>search(e.target.value)}/><select value={country} onChange={e=>market(e.target.value)}><option value="">{l("全部市场","All markets")}</option>{Object.keys(markets).map(c=><option key={c}>{c}</option>)}</select><select value={grade} onChange={e=>rank(e.target.value)}><option value="">{l('全部分级','All grades')}</option>{["S","A","B","C","D","待研究"].map(x=><option key={x}>{x}</option>)}</select></div>
 <article className="row"><button onClick={()=>set(body.companies.length===all.length?[]:all)}>{l("全选","Select all")} · {body.companies.length}/{rows.length}</button><button disabled={!body.companies.length} onClick={download}>CSV ↓</button><button disabled={!body.companies.length} className="primary" onClick={()=>act(P+"review",body,"POST",()=>d.go("客户资产"))}><CircleCheck size={16}/> {l("审核通过并加入客户资产","Approve accounts")}</button></article>
 {!rows.length?empty(result.error?.message||l("暂无匹配记录，请确认已启动任务。","No results yet. Start a task first.")):<div className="scroll"><table><thead><tr>{["",l("企业","Business"),l("城市 / 地址","Location"),l("商务渠道","Contact"),l("来源 / 商家评分","Source / rating"),l("研究状态","Research"),l("评级","Grade")].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{rows.map(c=><tr key={c.id}><td><input aria-label={c.name} type="checkbox" checked={selected.includes(c.id)} onChange={e=>set(e.target.checked?[...selected,c.id]:selected.filter(i=>i!==c.id))}/></td><td><button className="link" onClick={()=>focus(d,"企业情报",c.id)}>{c.name}</button><small>{c.industry}</small></td><td>{c.country_code} · {c.city}<small>{c.address}</small></td><td>{c.phone||'—'}<small>{c.website}</small></td><td><a href={c.source_url} target="_blank" rel="noreferrer">{c.provider}</a> {c.rating}</td><td>{c.state} · {c.preference}<small>{date(c.updated_at)}</small></td><td><b>{c.grade} {c.score}</b></td></tr>)}</tbody></table></div>}</section>
}
export function Intelligence(d:Data){
 const all=useApi<Candidate[]>(P+"candidates").data||[]
 const [id,choose]=useState(initial('企业情报'))
 const c=all.find(c=>c.id===id)||all[0],info=useApi<Profile>(c?P+"companies/"+c.id:"")
 const p=info.data
 if(!c)return <section>{empty()}<button onClick={()=>d.go("企业发现")}>{l('企业发现','Discovery')}</button></section>
 return <><section className="between"><select value={c.id} onChange={e=>choose(e.target.value)}>{[...new Map(all.map(x=>[x.id,x])).values()].map(x=><option key={x.id} value={x.id}>{x.name}</option>)}</select><button onClick={()=>d.open(c.id)}>{l("企业档案","Directory")} ↗</button><button onClick={()=>focus(d,"智能匹配",c.id)}>{l('查看匹配','Matches')}</button></section>
 {p?.profiles.map(i=>{const s=p.scores.find(x=>x.task_id===i.task_id),h=i.hypotheses;return <div className="twocol" key={i.task_id}><section><h2>{l("来源与核验","Evidence")} · {i.task_id.slice(0,7)}</h2>{p.evidence.filter(e=>e.task_id===i.task_id).map(e=><article key={e.id} id={'ref-'+e.id}><div className="between"><b>{e.category} · {Math.round(+e.confidence*100)}%</b><small>{date(e.created_at)} · {e.kind}</small></div><p>{e.excerpt}</p><div className="between"><a href={e.url} rel="noreferrer" target="_blank">{e.url} ↗</a>{e.verified?<b>{l('人工核验','Verified')}</b>:<button onClick={()=>act(P+"evidence/"+e.id+"/verify")}>{l('标记为已核验','Verify')}</button>}</div></article>)}</section>
 <section><h2>{s?.grade} {s?.value} · {s?.version}</h2>{Object.entries(s?.reasons||{}).map(([k,r])=><article key={k}><div className="between"><strong>{k}</strong><b>{r.points} / {r.weight}</b></div><p>{r.why}</p>{r.evidence.map((x,n)=><button key={n} className="link" onClick={()=>document.getElementById('ref-'+x)?.scrollIntoView({behavior:'smooth'})}>[{n+1}] </button>)}</article>)}<h3>{l("推断，尚未核实","Hypothesis · unverified")} · {h.method||'—'}</h3><p>{h.procurement_scenario} {h.recommendation} {h.uncertainty}</p><small>{l("未知","Unknown")} · {i.unknown.fields.join(' / ')||'—'}</small><p>{l("公开渠道不等于营销许可。","Published contact details do not imply consent.")}</p>{p.contacts.map(x=><p key={x.id}>{x.email} {x.phone} {x.whatsapp_e164}</p>)}</section></div>})}</>
}
