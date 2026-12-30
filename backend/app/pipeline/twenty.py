"""Tenant-specific Twenty REST bridge. No direct CRM DB access."""
import uuid

import httpx

from app.core.auth import secret
from app.core.config import settings as cfg
from app.core.db import add, get, query
from app.models import Company, Contact, Event

from .governance import audit, contactable
from .models import Connection, Deal, Score, Sync

STUDIO_STAGE={"qualified":"待开发","contacted":"已联系","replied":"已回复","needs":"已询价","quoted":"已报价","negotiation":"已报价","won":"已成交","lost":"已拒绝"}
class Conflict(ValueError):
 """Manual resolution required; never blindly overwrite a remote change."""

def unpack(response):
 data=response.get("data",response)
 if isinstance(data,dict) and "id" not in data and len(data)==1:return next(iter(data.values()))
 return data

class Twenty:
 def __init__(self,connection,key):
  self.connection=connection
  self.key=key
 async def call(self,method,path,body=None,params=None,missing=False):
  async with httpx.AsyncClient(timeout=15,trust_env=False,follow_redirects=False) as client:
   r=await client.request(method,self.connection.endpoint+"/rest/"+path,json=body,params=params,headers={"Authorization":"Bearer "+self.key})
   if missing and r.status_code==404:return None
   if r.status_code in (409,412):raise Conflict("Twenty duplicate or revision conflict")
   r.raise_for_status()
   return unpack(r.json())
 async def lookup(self,kind,field,value):
  result=await self.call("GET",kind,params={"filter":field+"[eq]:"+value,"limit":2,"depth":0})
  if not isinstance(result,list):raise ValueError("Twenty list schema")
  if len(result)>1:raise Conflict("多个外部对象匹配")
  return result[0] if result else None

async def bridge(db):
 conn=await db.scalar(query(db,Connection).filter_by(active=True))
 if cfg.offline or db.info["org"].demo or not conn or conn.endpoint!=cfg.twenty_url.rstrip("/"):raise ValueError("Twenty 未启用")
 key=await secret(db,"twenty")
 if not key:raise ValueError("缺少工作区授权")
 return Twenty(conn,key)

async def ensure(db,client,c,kind,key,payload,filters=()):
 mapped=await db.scalar(query(db,Sync).filter_by(kind=kind,local_id=key))
 if mapped:return mapped
 # Stable caller-provided UUID also handles a timeout after remote creation.
 stable=str(uuid.uuid5(uuid.NAMESPACE_URL,f"studio:{c.tenant_id}/{kind}/{key}"))
 remote=await client.call("GET",kind+"/"+stable,missing=True)
 if not remote:
  for field,value in filters:
   if not value:continue
   remote=await client.lookup(kind,field,value)
   if remote:break
  if remote and kind=="companies" and str(remote.get("name","")).strip().casefold()!=c.name.strip().casefold():raise Conflict("官网已关联另一企业")
  if remote and kind=="people" and remote.get("companyId")!=payload["companyId"]:raise Conflict("联系人已关联其他企业")
  if not remote:
   remote=await client.call("POST",kind,{"id":stable,**payload})
   if not isinstance(remote,dict) or remote.get("id")!=stable:raise Conflict("请确认实例支持外部 UUID")
 if not isinstance(remote,dict) or not remote.get("id"):raise ValueError("Twenty response schema")
 other=await db.scalar(query(db,Sync).filter_by(kind=kind,external_id=remote["id"]))
 if other:raise Conflict("外部 ID 已关联另一记录")
 return await add(db,Sync,kind=kind,local_id=key,company_id=c.id,external_id=remote["id"],state="synced",remote_version=remote.get("updatedAt",""))

async def synchronize(db,cid,pull=False):
 await contactable(db,cid)
 client=await bridge(db)
 c=await get(db,Company,cid)
 deal=await db.scalar(query(db,Deal).filter_by(company_id=cid))
 if not deal:raise ValueError("未审核的企业")
 config=client.connection
 if pull:
  opp=await db.scalar(query(db,Sync).filter_by(kind="opportunities",local_id=deal.id))
  company=await db.scalar(query(db,Sync).filter_by(kind="companies",local_id=cid))
  if not opp or not company:raise Conflict("尚未建立映射")
  remote=await client.call("GET","opportunities/"+opp.external_id)
  reverse={v:k for k,v in config.stages.items()}
  if remote.get("companyId")!=company.external_id or remote.get("stage") not in reverse or not remote.get("updatedAt"):raise Conflict("远端商机字段与映射不符")
  if remote["updatedAt"]!=opp.remote_version or deal.proposed:
   previous=deal.stage
   opp.remote_version=remote["updatedAt"]
   deal.stage=reverse[remote["stage"]]
   deal.proposed=""
   c.stage=STUDIO_STAGE[deal.stage]
   c.revision+=1
   if previous!=deal.stage:await add(db,Event,company_id=cid,stage=c.stage,text="Twenty · "+deal.stage)
   await audit(db,"twenty.pull",cid,deal.stage)
  return deal.stage
 score=await db.scalar(query(db,Score).filter_by(task_id=deal.task_id,company_id=cid).order_by(Score.created_at.desc(),Score.id.desc()))
 attributes={"country":c.country_code,"city":c.city,"industry":c.industry,"studioId":cid,"score":score.value if score else None}
 body={"name":c.name,**{field:attributes[k] for k,field in config.mapping.items()}}
 if c.domain:body["domainName"]={"primaryLinkLabel":c.name,"primaryLinkUrl":c.domain}
 company=await ensure(db,client,c,"companies",cid,body,[("domainName.primaryLinkUrl",c.domain),("domainName.primaryLinkUrl","https://"+c.domain if c.domain else "")])
 for person in await db.scalars(query(db,Contact).filter_by(company_id=cid)):
  if not person.email and not person.phone and not person.whatsapp_e164:continue
  fields={"companyId":company.external_id}
  if person.name:fields["name"]={"firstName":person.name,"lastName":""}
  if person.email:fields["emails"]={"primaryEmail":person.email,"additionalEmails":[]}
  if person.phone or person.whatsapp_e164:
   value=person.phone or person.whatsapp_e164
   prefix=next((p for p in ("+852","+65","+60","+66","+84","+62","+63") if value.startswith(p)),"")
   if prefix:fields["phones"]={"primaryPhoneNumber":value[len(prefix):],"primaryPhoneCallingCode":prefix,"primaryPhoneCountryCode":c.country_code}
  if len(fields)>1:await ensure(db,client,c,"people",person.id,fields,[("emails.primaryEmail",person.email)])
 opp=await ensure(db,client,c,"opportunities",deal.id,{"companyId":company.external_id,"name":c.name+" · "+c.country_code,"stage":config.stages[deal.stage]})
 path="opportunities/"+opp.external_id
 remote=await client.call("GET",path)
 if remote.get("companyId") and remote["companyId"]!=company.external_id:raise Conflict("商机所属企业变化")
 reverse={v:k for k,v in config.stages.items()}
 if remote.get("stage") not in reverse:raise Conflict("阶段不在映射中")
 if deal.proposed and not pull:
  if opp.remote_version and opp.remote_version!=remote.get("updatedAt") and remote["stage"]!=config.stages[deal.proposed]:raise Conflict("远端已变更，请先拉取")
  if remote["stage"]!=config.stages[deal.proposed]:
   remote=await client.call("PATCH",path,{"stage":config.stages[deal.proposed]})
  if remote.get("stage")!=config.stages[deal.proposed]:raise Conflict("远端未确认阶段")
 if not remote.get("updatedAt"):raise Conflict("缺少远程版本")
 old=deal.stage
 deal.origin="twenty"
 deal.stage=reverse[remote["stage"]]
 deal.proposed=""
 opp.remote_version=remote["updatedAt"]
 c.stage=STUDIO_STAGE[deal.stage]
 c.revision+=1
 if old!=deal.stage:await add(db,Event,company_id=cid,stage=c.stage,text="Twenty · "+deal.stage)
 for event in await db.scalars(query(db,Event).filter_by(company_id=cid)):
  if not event.text or event.text.startswith("Twenty ·") or "simulated" in event.text:continue
  note=await ensure(db,client,c,"notes",event.id,{"title":"Studio · "+event.stage,"bodyV2":{"markdown":event.text[:5000]}})
  await ensure(db,client,c,"noteTargets",event.id,{"noteId":note.external_id,"targetOpportunityId":opp.external_id})
 await audit(db,"twenty.pull" if pull else "twenty.sync",cid,deal.stage)
 return deal.stage
