from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from sqlalchemy import func, select, update

from app.core.auth import allow, current, encrypt
from app.core.config import settings as cfg
from app.core.db import add, fields, get, query
from app.models import (
 SKU,
 Company,
 Contact,
 Event,
 Ledger,
 Message,
 Quote,
 Secret,
 now,
 uid,
)
from app.services.enrichment import domain

from . import contracts as schema
from .agents import plan, structured
from .discovery import canonical, export_csv, read_rows, stage
from .governance import audit, contactable
from .intelligence import UNSAFE, qualify
from .models import (
 Audit,
 Connection,
 Deal,
 Evidence,
 Intel,
 Match,
 Outreach,
 Preference,
 Product,
 Research,
 Run,
 Score,
 Source,
 Sync,
 Task,
 WorkflowEvent,
)
from .twenty import STUDIO_STAGE
from .workflow import enqueue

router=APIRouter(prefix="/pipeline")
def project(db,obj):
 if db.info.get("role")!="sales":return obj
 if isinstance(obj,str):return "" if "1688.com" in obj.casefold() else obj
 if isinstance(obj,list):return [project(db,x) for x in obj]
 if isinstance(obj,dict):return {k:project(db,v) for k,v in obj.items() if k not in {"unit_cost","factory_source_url","supplier","procurement","tiers","profit"}}
 return obj

def manager(db):allow(db,"owner","admin")
def sales(db):allow(db,"owner","admin","sales")

@router.post("/tasks")
async def create(data:schema.RequestPlan,db=Depends(current)):
 existing=await db.scalar(query(db,Task).filter_by(run_key=data.run_key))
 if existing:return fields(existing)
 country,icp=await plan(db,data)
 if db.info["org"].plan=="Solo" and country not in ("SG","MY"):raise HTTPException(403,"Solo 限新马")
 t=await add(db,Task,**data.model_dump(exclude={"country","city","area","industry","business_type","model"}),country=country,city=icp["city"],plan=icp,spent=int(data.model))
 await audit(db,"task.plan",t.id,data.provider)
 return fields(t)

@router.get("/tasks")
async def tasks(db=Depends(current)):
 primary=list(await db.scalars(query(db,Task).order_by(Task.created_at.desc())))
 progress={}
 for item in await db.scalars(query(db,Research)):
  p=progress.setdefault(item.task_id,{"total":0,"done":0,"failed":0,"suppressed":0})
  p["total"]+=1
  if item.state in p:p[item.state]+=1
 return [fields(t)|{"progress":progress.get(t.id,{})} for t in primary]

@router.post("/tasks/{key}/import")
async def ingest(key:str,file:UploadFile,authorized:bool=Form(False),db=Depends(current)):
 t=await get(db,Task,key)
 if not authorized:raise HTTPException(403,"请确认来源及存储使用授权")
 if t.provider not in ("import","gosom") or t.status!="draft":raise HTTPException(409,"仅草案支持文件导入")
 data=await file.read(4000001)
 if len(data)>4000000:raise HTTPException(413)
 n=await stage(db,t,read_rows(data))
 await audit(db,"source.authorized",t.id,str(n))
 return {"staged":n}

@router.get("/tasks/{key}/places")
async def places(key:str,db=Depends(current)):
 await get(db,Task,key)
 return [fields(s,"id url external_id company_id") for s in await db.scalars(query(db,Source).filter_by(task_id=key,provider="google"))]

@router.post("/places/{key}/resolve")
async def resolve(key:str,body:schema.Independent,db=Depends(current)):
 row=await get(db,Source,key)
 t=await get(db,Task,row.task_id)
 if row.company_id or row.provider!="google" or not body.authorized or t.status=="cancelled":raise HTTPException(409)
 data=canonical(body.model_dump(),t)
 if not domain(data["website"]) or "google." in domain(data["source_url"]):raise ValueError("请提供独立核实的官网来源")
 row.raw=data
 row.name=data["name"]
 row.url=data["source_url"]
 from .discovery import identify
 c=await identify(db,t,row)
 await enqueue(db,"research",t.id+":"+c.id,t.id,c.id)
 t.status="running"
 await audit(db,"place.independent",c.id)
 return {"company":c.id}

@router.post("/tasks/{key}/control/{op}")
async def control(key:str,op:str,db=Depends(current)):
 t=await db.scalar(query(db,Task).filter_by(id=key).with_for_update())
 if not t:raise HTTPException(404)
 target={"start":("draft","running"),"pause":("running","paused"),"resume":("paused","running"),"cancel":("draft running paused failed needs_sources","cancelled"),"retry":("failed","running")}.get(op)
 if not target or t.status not in target[0].split():raise HTTPException(409,"任务状态已变更")
 if op=="start":
  if t.plan["estimate"]>t.budget:raise HTTPException(402,"预计积分超过上限，请减少企业数或提高预算")
  if t.provider in ("import","gosom") and not await db.scalar(query(db,Source).filter_by(task_id=key)):raise ValueError("请先导入授权资料")
  if (cfg.offline or db.info["org"].demo) and (t.research!="provided" or t.provider not in ("import","gosom")):raise ValueError("当前环境仅支持授权资料研究")
  await enqueue(db,"discovery",t.id,task=t.id)
 else:
  for r in await db.scalars(query(db,Run).filter_by(task_id=t.id)):
   if op=="pause" and r.state=="queued":r.state="paused"
   if op=="cancel" and r.state!="done":r.state="cancelled"
   if (op=="resume" and r.state=="paused") or (op=="retry" and r.state=="failed"):
    r.state="queued"
    r.attempts=0
    r.next_run=now()
  if op=="retry":
   await db.execute(update(Research).where(Research.tenant_id==t.tenant_id,Research.task_id==t.id,Research.state=="failed").values(state="pending",reason=""))
 t.status=target[1]
 await audit(db,"task."+op,t.id)
 return fields(t)

@router.get("/runs")
async def runs(db=Depends(current)):
 return [fields(r) for r in await db.scalars(query(db,Run).order_by(Run.updated_at.desc()).limit(200))]
@router.get("/runs/{key}/events")
async def history(key:str,db=Depends(current)):
 await get(db,Run,key)
 return [fields(e) for e in await db.scalars(query(db,WorkflowEvent).filter_by(run_id=key).order_by(WorkflowEvent.created_at))]
@router.get("/audit")
async def logs(db=Depends(current)):
 manager(db)
 return [fields(e) for e in await db.scalars(query(db,Audit).order_by(Audit.created_at.desc()).limit(100))]

async def candidates(db,task="",country="",q="",grade=""):
 stmt=query(db,Research).add_columns(Company).join(Company,Company.id==Research.company_id).where(Company.tenant_id==db.info["tenant"])
 if country:stmt=stmt.where(Company.country_code==country)
 if task:stmt=stmt.where(Research.task_id==task)
 if q:stmt=stmt.where(Company.name.ilike("%"+q+"%")|Company.city.ilike("%"+q+"%")|Company.industry.ilike("%"+q+"%"))
 scores={(s.task_id,s.company_id):s for s in await db.scalars(query(db,Score).order_by(Score.created_at,Score.id))}
 sources={(s.task_id,s.company_id):s for s in await db.scalars(query(db,Source).order_by(Source.created_at))}
 blocked={p.company_id:p.status for p in await db.scalars(query(db,Preference))}
 out=[]
 for r,c in await db.execute(stmt.order_by(Research.created_at.desc())):
  s=scores.get((r.task_id,c.id))
  source=sources.get((r.task_id,c.id))
  rank=s.grade if s else "待研究"
  if grade and rank!=grade:continue
  out.append(fields(c,"id name city country_code industry website stage")|{"task_id":r.task_id,"state":r.state,"updated_at":r.updated_at,"score":s.value if s else None,"grade":rank,"preference":blocked.get(c.id,"unknown"),"phone":source.telephone if source else "","address":source.address if source else "","source_url":source.url if source else "","provider":source.provider if source else c.via,"rating":source.rating if source else ""})
 return project(db,out)

@router.get("/search")
async def global_search(q:str,db=Depends(current)):
 pattern="%"+q.strip()[:80]+"%"
 channels=query(db,Contact).where(Contact.email.ilike(pattern)|Contact.phone.ilike(pattern)|Contact.whatsapp_e164.ilike(pattern)).with_only_columns(Contact.company_id)
 stmt=query(db,Company).where(Company.name.ilike(pattern)|Company.website.ilike(pattern)|Company.city.ilike(pattern)|Company.industry.ilike(pattern)|Company.id.in_(channels)).limit(10)
 return [fields(c,"id name city") for c in await db.scalars(stmt)]

@router.get("/candidates")
async def listing(task:str="",country:str="",q:str="",grade:str="",db=Depends(current)):
 return await candidates(db,task,country,q,grade)
@router.post("/export")
async def export(body:schema.Review,db=Depends(current)):
 sales(db)
 rows=[c for c in await candidates(db,body.task_id) if c["id"] in body.companies]
 if not rows:raise HTTPException(404)
 await audit(db,"export",body.task_id,str(len(rows)))
 return Response(export_csv(rows),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=leads.csv"})

@router.get("/companies/{key}")
async def profile(key:str,db=Depends(current)):
 c=await get(db,Company,key)
 out=fields(c,"id name country_code website")
 for label,model in [("scores",Score),("research",Research),("evidence",Evidence),("profiles",Intel),("matches",Match),("contacts",Contact),("preferences",Preference),("activities",Event),("sync",Sync)]:
  out[label]=[fields(r) for r in await db.scalars(query(db,model).filter_by(company_id=key).order_by(model.created_at.desc(),model.id.desc()))]
 return project(db,out)
@router.post("/evidence/{key}/verify")
async def verify_evidence(key:str,db=Depends(current)):
 sales(db)
 e=await get(db,Evidence,key)
 e.verified=True
 await audit(db,"evidence.verify",key)
 await qualify(db,await get(db,Task,e.task_id),await get(db,Company,e.company_id))
 return fields(e)

@router.get("/suppliers")
async def suppliers(db=Depends(current)):
 allow(db,"owner","admin","procurement")
 from .models import Supplier, Supply
 from .suppliers import reconcile
 await reconcile(db)
 ids={}
 for item in await db.scalars(query(db,Supply)):ids.setdefault(item.supplier_id,[]).append(item.sku_id)
 return [fields(s,"id name")|{"skus":ids.get(s.id,[])} for s in await db.scalars(query(db,Supplier))]

@router.post("/products")
async def catalog(body:schema.Catalog,db=Depends(current)):
 allow(db,"owner","admin","procurement")
 if db.info["org"].plan=="Solo" and body.market not in ("SG","MY"):raise HTTPException(403)
 if body.image and (not body.image.startswith("https://") or "1688.com" in body.image.lower()):raise ValueError("请使用公开产品图链接")
 if body.sku_id:await get(db,SKU,body.sku_id)
 p=await add(db,Product,**body.model_dump())
 await audit(db,"product.create",p.id)
 return fields(p)
@router.get("/products")
async def products(db=Depends(current)):
 return [project(db,fields(p)) for p in await db.scalars(query(db,Product))]
@router.get("/matches")
async def matches(product:str="",company:str="",db=Depends(current)):
 stmt=query(db,Match)
 if product:stmt=stmt.filter_by(product_id=product)
 if company:stmt=stmt.filter_by(company_id=company)
 return project(db,[fields(r) for r in await db.scalars(stmt.order_by(Match.confidence.desc()))])
@router.post("/tasks/{key}/match")
async def rematch(key:str,db=Depends(current)):
 t=await get(db,Task,key)
 for r in await db.scalars(query(db,Research).filter_by(task_id=key,state="done")):
  await qualify(db,t,await get(db,Company,r.company_id))
 await audit(db,"match.refresh",key)
 return {"status":"done"}

@router.post("/review")
async def review(data:schema.Review,db=Depends(current)):
 sales(db)
 await get(db,Task,data.task_id)
 accepted=[]
 for key in dict.fromkeys(data.companies):
  c=await get(db,Company,key)
  await contactable(db,key)
  s=await db.scalar(query(db,Score).filter_by(company_id=key,task_id=data.task_id).order_by(Score.created_at.desc(),Score.id.desc()))
  if not s or s.value is None:raise HTTPException(409,"证据不足，暂不能审核")
  deal=await db.scalar(query(db,Deal).filter_by(company_id=c.id))
  if not deal:deal=await add(db,Deal,company_id=c.id,task_id=data.task_id)
  await audit(db,"review.accepted",c.id,s.grade)
  if data.sync:await queue_sync(db,c.id)
  accepted.append(fields(deal))
 return accepted

async def queue_sync(db,cid,pull=False):
 if cfg.offline or db.info["org"].demo or not await db.scalar(query(db,Connection).filter_by(active=True)):raise HTTPException(409,"未启用 Twenty，未同步")
 previous=await db.scalar(query(db,Run).filter_by(company_id=cid).where(Run.action.in_(["sync","pull"]),Run.state.in_(["running","queued"])))
 if previous:
  if previous.action!=("pull" if pull else "sync"):raise HTTPException(409,"请等待当前同步结束")
  return previous
 return await enqueue(db,"pull" if pull else "sync","sync:"+uid(),company=cid)

@router.post("/twenty/pull")
async def pull_revisions(db=Depends(current)):
 manager(db)
 from .governance import suppressed
 jobs=[]
 for d in await db.scalars(query(db,Deal).filter_by(origin="twenty")):
  if not await suppressed(db,d.company_id):jobs.append((await queue_sync(db,d.company_id,True)).id)
 await audit(db,"twenty.refresh",str(len(jobs)))
 return {"jobs":jobs}

@router.get("/deals")
async def deals(db=Depends(current)):
 return [fields(d) for d in await db.scalars(query(db,Deal).order_by(Deal.updated_at.desc()))]
@router.post("/deals/{key}/stage")
async def stage_deal(key:str,body:schema.Stage,db=Depends(current)):
 sales(db)
 d=await get(db,Deal,key)
 c=await get(db,Company,d.company_id)
 if d.origin=="twenty":
  await contactable(db,c.id)
  d.proposed=body.stage
  await queue_sync(db,c.id)
 else:
  d.stage=body.stage
  c.stage=STUDIO_STAGE[d.stage]
  c.revision+=1
 if body.stage in ("won","lost"):d.outcome=body.note
 await add(db,Event,company_id=c.id,stage=c.stage,text=body.note or "Studio · "+body.stage)
 await audit(db,"deal.stage",key,body.stage)
 return fields(d)
@router.post("/deals/{key}/{action}")
async def sync(key:str,action:str,db=Depends(current)):
 sales(db)
 if action not in ("sync","pull"):raise HTTPException(404)
 d=await get(db,Deal,key)
 await contactable(db,d.company_id)
 await audit(db,"twenty.request",key,action)
 return fields(await queue_sync(db,d.company_id,action=="pull"))

@router.post("/twenty")
async def configure(body:schema.TwentySetup,db=Depends(current)):
 manager(db)
 endpoint=cfg.twenty_url.rstrip("/")
 if not endpoint or (not endpoint.startswith("https://") and urlsplit(endpoint).hostname not in ("127.0.0.1","localhost","twenty")):raise ValueError("请由运营人员设置可信 TWENTY_URL")
 conn=await db.scalar(query(db,Connection))
 if conn and conn.endpoint!=endpoint:raise HTTPException(409,"迁移前请核对旧实例映射")
 if not conn:conn=await add(db,Connection,endpoint=endpoint)
 conn.active=True
 conn.mapping=body.mapping
 conn.stages=body.stages
 value=encrypt(conn.tenant_id,"twenty",body.token)
 secret=await db.scalar(query(db,Secret).filter_by(name="twenty"))
 if secret:secret.ciphertext=value
 else:await add(db,Secret,name="twenty",ciphertext=value)
 await audit(db,"crm.configure",conn.id)
 return fields(conn)
@router.get("/status")
async def status(db=Depends(current)):
 conn=await db.scalar(query(db,Connection).filter_by(active=True))
 online=not (cfg.offline or db.info["org"].demo)
 return {"twenty":bool(conn and cfg.twenty_url and online),"crawl4ai":bool(cfg.crawl4ai_url and cfg.crawl4ai_isolated and online),"directory":bool(cfg.directory_url and online),"online":online,"models":online and bool(cfg.deepseek_api_key or cfg.gemini_api_key or cfg.compatible_model),"stages":schema.STAGES}

@router.put("/companies/{key}/preference")
async def preference(key:str,data:schema.ContactRule,db=Depends(current)):
 sales(db)
 await get(db,Company,key)
 rule=await db.scalar(query(db,Preference).filter_by(company_id=key))
 if data.status=="allowed":manager(db)
 if not rule:rule=await add(db,Preference,company_id=key)
 rule.status=data.status
 rule.reason=data.reason
 if data.status!="allowed":
  await db.execute(update(Message).where(Message.tenant_id==rule.tenant_id,Message.company_id==key,Message.status=="pending").values(status="blocked"))
  await db.execute(update(Outreach).where(Outreach.tenant_id==rule.tenant_id,Outreach.company_id==key).values(state="blocked"))
 await audit(db,"preference",key,data.status)
 return fields(rule)
@router.post("/companies/{key}/drafts")
async def compose(key:str,data:schema.Compose,db=Depends(current)):
 sales(db)
 c=await get(db,Company,key)
 await contactable(db,key)
 deal=await db.scalar(query(db,Deal).filter_by(company_id=key))
 if not deal:raise HTTPException(409,"请先完成客户审核")
 p=await get(db,Product,data.product_id) if data.product_id else None
 evidence=[e for e in await db.scalars(query(db,Evidence).filter_by(company_id=key,task_id=deal.task_id)) if e.category not in ("social","contact") and not UNSAFE.search(e.excerpt)]
 if not evidence:raise HTTPException(409,"请先核实企业业务")
 product=p.name if p else "our product range"
 if data.model:
  result=await structured(db,None,"sales-1.0","Write a short, factual business draft in the requested language and channel. No sending. Use only the evidence. For translation translate the supplied context.",{"company":c.name,"country":c.country_code,"evidence":[e.excerpt for e in evidence[:4]],"product":fields(p,"name category specs selling_points expected_price currency") if p else None,**data.model_dump()},schema.Reply)
  if not result:raise HTTPException(503,"模型未配置或未通过校验")
  body=result.body
 else:
  if data.language!="English" or data.channel=="translate":raise ValueError("翻译或非英文草稿需启用模型")
  ask={"email":"May I share specifications and sample options for","whatsapp":"Can I send a short catalogue for","linkedin":"Would you be open to connecting to discuss","recommendation":"Would a product sheet help you assess","quote":"May I confirm quantities and delivery details before quoting","followup":"Would you like more information about"}[data.channel]
  excerpt=" ".join(evidence[0].excerpt.split())[:100]
  body=f"Hello {c.name} team,\n\nI came across your business in {c.city or c.country_code}. Your public profile mentions “{excerpt}”. {ask} {product}? If this is relevant, who handles sourcing for your team?\n\nIf you prefer no further contact, please let me know."
 draft=await add(db,Outreach,company_id=key,product_id=data.product_id,channel=data.channel,language=data.language,body=body,source="model" if data.model else "template",evidence_ids={"ids":[e.id for e in evidence[:4]]})
 await audit(db,"draft.create",draft.id)
 return fields(draft)
@router.get("/drafts")
async def drafts(db=Depends(current)):
 return [fields(d) for d in await db.scalars(query(db,Outreach).order_by(Outreach.created_at.desc()))]
@router.put("/drafts/{key}")
async def edit(key:str,data:schema.DraftEdit,db=Depends(current)):
 sales(db)
 d=await get(db,Outreach,key)
 await contactable(db,d.company_id)
 if d.state=="blocked":raise HTTPException(409)
 d.body=data.body
 d.state="approved" if data.approve else "draft"
 await audit(db,"draft."+d.state,key)
 return fields(d)

@router.get("/metrics")
async def metrics(db=Depends(current)):
 async def count(model,condition=True):
  return await db.scalar(select(func.count()).select_from(query(db,model).where(condition).subquery()))
 stages=[d.stage for d in await db.scalars(query(db,Deal))]
 cost=await db.scalar(query(db,Ledger).where(Ledger.kind=="ai",Ledger.status!="mock").with_only_columns(func.sum(Ledger.cost_usd))) or 0
 n=len(stages)
 won=stages.count("won")
 contacted=set(await db.scalars(query(db,Event).where(Event.stage=="已联系",~Event.text.contains("simulated")).with_only_columns(Event.company_id)))
 replied=set(await db.scalars(query(db,Event).where(Event.stage=="已回复").with_only_columns(Event.company_id)))
 contacted.update(d.company_id for d in await db.scalars(query(db,Deal).where(Deal.stage=="contacted")))
 return {"discovered":await db.scalar(query(db,Source).with_only_columns(func.count(func.distinct(Source.company_id)))),"researched":await db.scalar(query(db,Intel).with_only_columns(func.count(func.distinct(Intel.company_id)))),"qualified":n,"contacted":len(contacted),"replied":len(replied),"quotes":await count(Quote),"won":won,"conversion":round(100*won/n,1) if n else None,"ai_usd":float(cost),"cost_per_lead":round(float(cost)/n,6) if n else None}
