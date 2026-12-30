from fastapi import HTTPException

from app.core.db import add, query

from .models import Audit, Deal, Preference


async def suppressed(db,cid):
 pref=await db.scalar(query(db,Preference).filter_by(company_id=cid))
 return bool(pref and pref.status!="allowed")
async def contactable(db,cid):
 if await suppressed(db,cid):raise HTTPException(409,"企业已退订、拒绝联系或被禁止联系")
async def audit(db,action,target,detail=""):
 return await add(db,Audit,actor=db.info.get("user","worker"),action=action,target=target,detail=detail)
async def local_stage(db,cid):
 if await db.scalar(query(db,Deal).filter_by(company_id=cid)):raise HTTPException(409,"该商机已入库，请从销售漏斗修改阶段")
