"""Discovery only identifies candidates. It never grants CRM or marketing permissions."""
import csv
import hashlib
import io
import json
import re
import unicodedata
from urllib.parse import urlsplit

from app.core.config import settings as cfg
from app.core.db import add, query
from app.models import Company, Contact
from app.services.discovery import discover
from app.services.enrichment import domain, phone
from app.services.pricing import zone
from app.services.security import api

from .agents import COUNTRIES
from .governance import suppressed
from .models import Research, Source


def normal(v):
 return re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",str(v)).casefold())

def safe_url(v):
 v=str(v or "").strip()
 if not v:return ""
 if "://" not in v:v="https://"+v
 parsed=urlsplit(v)
 if parsed.scheme not in {"https","http"} or not parsed.hostname or parsed.username or len(v)>2048 or "\\" in v:raise ValueError("网址格式错误")
 return v

def read_rows(raw):
 s=raw.decode("utf-8-sig").strip()
 if s.startswith("["):rows=json.loads(s)
 elif s.startswith("{"):
  rows=[]
  for line in s.splitlines():
   obj=json.loads(line)
   if "results" in obj:rows.extend(obj["results"])
   else:rows.append(obj)
 else:rows=list(csv.DictReader(io.StringIO(s,newline="")))
 if not rows or any(not isinstance(r,dict) for r in rows):raise ValueError("需要含表头 CSV 或 JSON 对象列表")
 return rows

def canonical(row,t):
 def val(*keys):return next((str(row[k]).strip()[:3500] for k in keys if row.get(k)),"")
 website=safe_url(val("website","web_site","官网"))
 source=safe_url(val("source_url","source","link","来源") or website)
 name=val("name","title","企业名称")[:280]
 code=val("country","国家","country_code") or t.country
 if code.casefold() not in {t.country.casefold(),*(s.casefold() for s in COUNTRIES[t.country])}:raise ValueError("市场与文件国家不符")
 if "1688.com" in (source+website).lower():raise ValueError("采购来源仅可录入选品池")
 if not name or not source:raise ValueError("缺少企业名或可追溯来源 URL")
 if t.provider in ("gosom","google") and not website:raise ValueError("需要独立的企业网址")
 addr=val("address","地址")
 tel=phone(val("phone","商务电话"),t.country)
 return dict(name=name,city=val("city","城市") or t.city,website=website,source_url=source,industry=val("industry","category","行业"),type=val("type","企业类型"),address=addr,phone=tel,source_id=val("source_id","place_id","cid","id"),rating=val("rating","review_rating"),evidence=val("evidence","fact","经营事实","description"),email=val("email","商务邮箱"))

async def stage(db,t,rows):
 existing=set(await db.scalars(query(db,Source).filter_by(task_id=t.id).with_only_columns(Source.source_key)))
 before=len(existing)
 for r in rows:
  row=canonical(r,t)
  key=hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
  if key in existing:continue
  if len(existing)>=t.max_results:break
  await add(db,Source,task_id=t.id,source_key=key,provider=t.provider,url=row["source_url"],external_id=row["source_id"],name=row["name"],address=row["address"],rating=row["rating"],telephone=row["phone"],raw=row)
  existing.add(key)
 return len(existing)-before

async def identify(db,t,src):
 row=src.raw
 host=domain(row["website"])
 if host in ("facebook.com","instagram.com","linkedin.com","google.com","shopee.sg","shopee.com.my"):host=""
 candidates=set()
 if src.external_id:
  ids=await db.scalars(query(db,Source).filter_by(provider=src.provider,external_id=src.external_id).with_only_columns(Source.company_id))
  candidates.update(i for i in ids if i)
 if host:
  match=await db.scalar(query(db,Company).filter_by(domain=host))
  if match:candidates.add(match.id)
 numbers=set(await db.scalars(query(db,Contact).filter_by(phone=src.telephone).with_only_columns(Contact.company_id))) if src.telephone else set()
 addresses=set()
 if src.address:
  for previous in await db.scalars(query(db,Source).where(Source.company_id.is_not(None))):
   if normal(previous.address)==normal(src.address):addresses.add(previous.company_id)
 for c in await db.scalars(query(db,Company).filter_by(country_code=t.country)):
  if normal(c.name)!=normal(src.name) or (c.city and row["city"] and normal(c.city)!=normal(row["city"])):continue
  if c.id in numbers or c.id in addresses:candidates.add(c.id)
 if len(candidates)>1:raise ValueError("企业标识冲突，需人工核对")
 if candidates:
  c=await db.scalar(query(db,Company).filter_by(id=next(iter(candidates))))
  if not c or c.country_code!=t.country or (host and c.domain and host!=c.domain):raise ValueError("来源冲突，请核实官网与市场")
 else:
  c=await add(db,Company,name=src.name,city=row["city"],country_code=t.country,shipping_zone=zone(t.country,row["city"]),industry=row["industry"],type=row["type"],source=src.url,via=t.provider,website=row["website"],domain=host or None)
 src.company_id=c.id
 research=await db.scalar(query(db,Research).filter_by(task_id=t.id,company_id=c.id))
 if not research:
  research=await add(db,Research,task_id=t.id,company_id=c.id)
 if await suppressed(db,c.id):research.state="suppressed"
 return c

async def search(db,t):
 if cfg.offline or db.info["org"].demo:raise ValueError("在线发现未启用，请使用授权文件")
 text=" ".join([t.city,t.plan["area"],t.plan["industry"],t.plan["persona"],t.plan["keywords"][0],t.plan["local_keywords"][0]])
 if t.provider=="directory":
  if not cfg.directory_url:raise ValueError("请配置授权名录服务")
  data=await api("GET",cfg.directory_url,params={"q":text,"country":t.country,"city":t.city,"industry":t.plan["industry"],"region":t.plan["area"],"type":t.plan["persona"],"limit":t.max_results})
  return await stage(db,t,data if isinstance(data,list) else data["results"])
 if t.provider=="google":
  # Places content is not materialized as CRM facts. Store only permitted IDs.
  if not cfg.google_places_key:raise ValueError("未配置 Places")
  res=await api("POST","https://places.googleapis.com/v1/places:searchText",headers={"X-Goog-Api-Key":cfg.google_places_key,"X-Goog-FieldMask":"places.id"},json={"textQuery":text,"regionCode":t.country,"pageSize":min(t.max_results,20)})
  for p in res.get("places",[]):
   pid=p["id"]
   if not await db.scalar(query(db,Source).filter_by(task_id=t.id,source_key=pid)):
    await add(db,Source,task_id=t.id,provider="google",source_key=pid,external_id=pid,url="https://www.google.com/maps/search/?api=1&query=place&query_place_id="+pid)
  return len(res.get("places",[]))
 return await stage(db,t,await discover(t.provider,text,t.country))

def export_csv(records):
 out=io.StringIO(newline="")
 writer=csv.writer(out)
 keys=["id","name","country_code","city","industry","website","address","phone","source_url","grade","score"]
 writer.writerow(keys)
 for row in records:
  cells=[str(row.get(k) if row.get(k) is not None else "") for k in keys]
  writer.writerow(["'"+x if x.lstrip().startswith(("=","+","-","@")) else x for x in cells])
 return out.getvalue().encode("utf-8-sig")
