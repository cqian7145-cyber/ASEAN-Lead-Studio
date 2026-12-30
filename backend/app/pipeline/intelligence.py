import asyncio
import hashlib
import re
import time
from urllib.parse import urljoin, urlsplit

from sqlalchemy import delete

from app.core.auth import debit
from app.core.config import settings as cfg
from app.core.db import add, query
from app.models import Snapshot, uid
from app.services.enrichment import clean, domain, extract, save_contacts
from app.services.security import api, checked, fetch

from .agents import structured
from .contracts import Inference
from .governance import contactable
from .models import Evidence, Intel, Match, Product, Score, Source

UNSAFE=re.compile(r"ignore (?:all |any )?(?:prior|previous|above)|system prompt|system:|developer message|<script|javascript:|data:application|忽略.{0,5}指令|泄露.{0,4}密钥",re.I)
SOCIAL={"linkedin.com","facebook.com","instagram.com","tiktok.com","wa.me","wa.link"}
TAGS={
 "nail":r"美甲|指甲|\bnails?\b|manicure|pedicure|làm móng|เล็บ|kuku",
 "beauty":r"美业|美容|beauty|cosmetic|spa\b|salon",
 "lighting":r"灯|lamp|\bled\b|\buv\b",
 "tools":r"工具|器具|tools?|equipment",
 "storage":r"收纳|整理盒|organizer|storage",
 "packaging":r"包装|纸袋|package|packaging|paper bag|cups?",
 "coffee":r"咖啡|coffee|cafe|café",
 "fitness":r"健身|yoga|瑜伽|gym|pilates|fitness",
}
def terms(text):
 return {k for k,v in TAGS.items() if re.search(v,text,re.I)}|set(re.findall(r"[a-z]{4,}|[\u4e00-\u9fff]{2,6}",text.lower()))-{"https","about","email","your","with","from","contact","supply","company","products"}

async def page(url,host,reader):
 if cfg.offline:raise ValueError("离线环境仅支持用户提供的证据")
 if domain(url)!=host:raise ValueError("仅允许同域官网")
 if reader=="direct":
  html=await fetch(url,host)
  return clean(html)
 if not cfg.crawl4ai_url or not cfg.crawl4ai_isolated:raise ValueError("Crawl4AI 出网隔离尚未确认")
 await checked(url)
 response=await api("POST",cfg.crawl4ai_url.rstrip("/")+"/crawl",headers={"Authorization":"Bearer "+cfg.crawl4ai_token} if cfg.crawl4ai_token else {},json={"urls":[url],"browser_config":{"type":"BrowserConfig","params":{"headless":True,"accept_downloads":False}},"crawler_config":{"type":"CrawlerRunConfig","params":{"page_timeout":20000,"remove_overlay_elements":True,"excluded_tags":["script","style","nav","footer","noscript"],"check_robots_txt":True,"cache_mode":{"type":"CacheMode","params":"bypass"}}}})
 result=response["results"][0]
 if not result.get("success"):raise ValueError("Crawl4AI 研究失败")
 final=result.get("redirected_url") or result.get("url",url)
 if domain(final)!=host or not final.startswith("https://"):raise ValueError("Crawl4AI 重定向离开官网")
 md=result.get("markdown") or ""
 if isinstance(md,dict):md=md.get("raw_markdown") or md.get("fit_markdown") or ""
 text,links=clean((result.get("cleaned_html") or result.get("html") or md)[:1000000])
 for group in ("internal","external"):
  links.extend(x.get("href","") for x in (result.get("links") or {}).get(group,[])[:120])
 return text,links

async def pages(website,reader):
 root="https://"+urlsplit(website).netloc+"/"
 host=domain(root)
 text,links=await page(root,host,reader)
 yield root,text,links
 found=[]
 for l in links:
  u=urljoin(root,l).split("#")[0]
  if u.startswith("https://") and domain(u)==host and re.search("about|contact|product|catalog|wholesale|outlet|service",urlsplit(u).path,re.I) and u not in found:found.append(u)
 for url in found[:3]:
  try:body,refs=await page(url,host,reader)
  except (ValueError,TimeoutError):continue
  yield url,body,refs

async def save_snapshot(db,company,url,text):
 snapshot=await add(db,Snapshot,company_id=company.id,url=url,body=text[:160000])
 if cfg.r2_bucket and not cfg.offline and not db.info["org"].demo:
  def store():
   import boto3
   storage=boto3.client("s3",endpoint_url=cfg.r2_endpoint,region_name="auto",aws_access_key_id=cfg.r2_key,aws_secret_access_key=cfg.r2_secret)
   storage.put_object(Bucket=cfg.r2_bucket,Key=f"{company.tenant_id}/{company.id}/{snapshot.id}.txt",Body=snapshot.body.encode(),ContentType="text/plain; charset=utf-8")
  await asyncio.to_thread(store)

async def record(db,t,c,url,text,links,kind):
 sanitized=[]
 for line in text.splitlines():
  v=" ".join(line.split())
  if v and not UNSAFE.search(v):sanitized.append(v[:550])
 for l in links:
  if isinstance(l,str) and l.startswith("https://") and domain(l) in SOCIAL and not UNSAFE.search(l):sanitized.append(l[:350])
  if isinstance(l,str) and l.startswith(("mailto:","tel:")):sanitized.append(l[:180])
 if kind=="website":await save_snapshot(db,c,url,"\n".join(sanitized))
 seen=set(await db.scalars(query(db,Evidence).filter_by(company_id=c.id,task_id=t.id).with_only_columns(Evidence.fingerprint)))
 selected=[]
 for line in sanitized:
  category="overview"
  if line.startswith("https://") and domain(line) in SOCIAL:category="social"
  elif re.search(r"@|tel:|\+6[05]|wa\.me",line):category="contact"
  elif re.search("tender|rfq|looking for supplier|采购|招标|wholesale|dealer|business inquiry",line,re.I):category="cooperation"
  elif re.search("branch|outlet|stores|locations|门店|分店|salons",line,re.I):category="scale"
  elif re.search("distributor|wholesaler|importer|经销|代理|批发",line,re.I):category="role"
  elif any(re.search(pattern,line,re.I) for pattern in TAGS.values()):category="products"
  elif re.search("customers|clients|professionals|customer|面向|客户群",line,re.I):category="audience"
  elif len(line)<12 or len(selected)>4:continue
  selected.append((line,category))
 selected.sort(key=lambda x:x[1]=="overview")
 for line,category in selected[:35]:
  fingerprint=hashlib.sha256((url+"\n"+line).encode()).hexdigest()
  if fingerprint in seen:continue
  seen.add(fingerprint)
  await add(db,Evidence,company_id=c.id,task_id=t.id,url=url,excerpt=line,category=category,confidence=.88 if kind=="website" else .68,kind=kind,fingerprint=fingerprint)
 await save_contacts(db,c,extract("\n".join(x for x,_ in selected[:35]),c.country_code))

def grade(score):
 return next(k for n,k in [(90,"S"),(80,"A"),(65,"B"),(50,"C"),(0,"D")] if score>=n)

def evaluate(evidence,goal,weights,semantic=()):
 def group(pattern):return [e.id for e in evidence if re.search(pattern,e.excerpt,re.I)]
 overlap=terms(goal)
 fit=[e.id for e in evidence if e.category not in ("contact","social") and (terms(e.excerpt)&overlap or e.id in semantic)]
 intent=group(r"procurement|tender|rfq|looking for supplier|招标|采购公告|采购需求")
 role=group(r"distribut|wholesale|retail|chain|批发|连锁|经销|importer")
 channels=[e.id for e in evidence if e.category in ("contact","social")]
 scale=[e.id for e in evidence if e.category=="scale"]
 trust=[e.id for e in evidence if e.verified or e.kind=="website"]
 refs=[e.id for e in evidence]
 rules={
 "fit":(1 if fit else 0,"语义关联及证据关键词" if semantic else "业务与商品关键词交集",fit),
 "demand":(1 if intent else .6 if fit and role else .2 if fit else 0,"明确采购信号" if intent else "仅按渠道匹配推断，未确认采购",intent or (role if fit else []) or fit),
 "value":(1 if scale and role else .85 if role else .45 if scale else 0,"渠道或门店线索，不代表营业额",role+scale),
 "reach":(1 if channels else 0,"公开商务渠道，未代表许可",channels),
 "trust":(1 if trust and len(refs)>1 else .7 if len(refs)>1 else .35 if refs else 0,"来源覆盖及人工核验情况",trust or refs)}
 reasons={k:dict(points=round(weights[k]*v),weight=weights[k],why=why,evidence=ids[:6]) for k,(v,why,ids) in rules.items()}
 enough=len(set(e.excerpt for e in evidence))>=2 and any(e.category not in {"contact","social"} and len(e.excerpt)>=12 for e in evidence)
 score=sum(r["points"] for r in reasons.values()) if enough else None
 return score,grade(score) if enough else "待研究",reasons

async def qualify(db,t,c,ai=False):
 evidence=list(await db.scalars(query(db,Evidence).filter_by(task_id=t.id,company_id=c.id)))
 value,rank,why=evaluate(evidence,t.goal,t.weights)
 products=list(await db.scalars(query(db,Product).filter_by(market=c.country_code).order_by(Product.created_at.desc())))
 suggestions={}
 facts={}
 for e in evidence:facts.setdefault(e.category,[]).append(e.id)
 unknown=[k for k in ["overview","products","role","scale","audience","contact","cooperation"] if not facts.get(k)]
 hypotheses={}
 if value is not None and why["fit"]["points"]:
  hypotheses={"procurement_scenario":"可询问是否有相关品类补货或试样需求","recommendation":"先确认采购负责人及规格","uncertainty":"采购预算、时间和意向尚未确认","evidence_ids":why["fit"]["evidence"],"method":"rules"}
 if ai and value is not None and t.spent<t.budget:
  prompts=[dict(id=e.id,excerpt=e.excerpt) for e in evidence if e.category not in ("contact","social")][:12]
  catalog=[dict(id=p.id,name=p.name[:80],specs=p.specs[:80],category=p.category[:60]) for p in products[:12]]
  hints=await structured(db,t,"qualify-1.1","Give a cautious purchasing hypothesis and pitch, mark relevant evidence for the target business and propose only supported product matches. Use IDs from the excerpts and catalog. Return empty matches when unsuitable.",{"goal":t.goal,"excerpts":[dict(id=e["id"],excerpt=e["excerpt"][:320]) for e in prompts],"catalog":catalog},Inference)
  ids={e["id"] for e in prompts}
  if hints and set(hints.evidence_ids+hints.relevant_evidence)<=ids and all(x.product_id in {p["id"] for p in catalog} and set(x.evidence_ids)<=ids for x in hints.matches):
   hypotheses=hints.model_dump()|{"method":"model"}
   suggestions={x.product_id:x for x in hints.matches}
   value,rank,why=evaluate(evidence,t.goal,t.weights,hints.relevant_evidence)
 await add(db,Score,id=f"{time.time_ns():016x}"+uid()[:16],company_id=c.id,task_id=t.id,value=value,grade=rank,reasons=why,version="qualify-1.1-model" if hypotheses.get("method")=="model" else "qualify-1.0")
 intel=await db.scalar(query(db,Intel).filter_by(company_id=c.id,task_id=t.id))
 if not intel:intel=await add(db,Intel,company_id=c.id,task_id=t.id)
 intel.facts=facts
 intel.unknown={"fields":unknown}
 intel.hypotheses=hypotheses
 await db.execute(delete(Match).where(Match.tenant_id==t.tenant_id,Match.company_id==c.id,Match.task_id==t.id))
 if value is None:return
 for p in products:
  keys=terms(p.name+" "+p.category+" "+p.specs+" "+p.selling_points)
  basis=[e for e in evidence if e.category not in ("contact","social") and keys&terms(e.excerpt)]
  suggestion=suggestions.get(p.id)
  if suggestion:basis=[e for e in evidence if e.id in suggestion.evidence_ids]
  if not basis:continue
  words=sorted(set.union(*(terms(e.excerpt)&keys for e in basis)))
  await add(db,Match,task_id=t.id,company_id=c.id,product_id=p.id,confidence=min(.95,.4+.1*len(words)+value/400),reason=("AI · "+suggestion.reason) if suggestion else " / ".join(words[:6]),scenario=hypotheses.get("procurement_scenario","可询问产品适配性"),pitch=hypotheses.get("recommendation","确认规格后提供目录"),evidence_ids={"ids":[e.id for e in basis[:5]]})

async def research(db,t,c):
 await contactable(db,c.id)
 for source in await db.scalars(query(db,Source).filter_by(task_id=t.id,company_id=c.id)):
  r=source.raw
  text="\n".join([r.get("evidence",""),r.get("email",""),r.get("phone","")])
  await record(db,t,c,source.url,text,[],"provided")
 if t.research!="provided" and domain(c.website):
  if db.info["org"].demo or cfg.offline:raise ValueError("演示或离线空间未启用网站访问")
  if t.spent>=t.budget:raise ValueError("任务预算不足")
  await debit(db,"enrich",t.research)
  t.spent+=1
  async for url,text,links in pages(c.website,t.research):await record(db,t,c,url,text,links,"website")
 await qualify(db,t,c,t.plan["model"])
