from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy import delete, update

from app.cli.migrate_v1 import migrate, parse, restore
from app.core.auth import allow, current, debit
from app.core.config import settings as cfg
from app.core.db import add, fields, get, query
from app.models import SKU, Company, Contact, Event, ImportBatch, Quote, Snapshot, Tier
from app.pipeline.governance import contactable, local_stage
from app.schemas import ContactIn, Draft, Edit, Lead, Product, Search
from app.services.discovery import discover
from app.services.enrichment import (
    domain,
    enrich,
    extract,
    phone,
    save_contacts,
    verify_mail,
)
from app.services.llm import generate
from app.services.pricing import PACKS, cash, zone
from app.services.quotes import visible

router = APIRouter()


@router.get("/funnel")
async def funnel(db=Depends(current)):
    stages = ["待开发", "已联系", "已回复", "已询价", "已报价", "已成交", "已拒绝"]
    reached = {s: set() for s in stages}
    companies = await db.execute(
        query(db, Company).with_only_columns(Company.id, Company.stage)
    )
    for key, stage in companies:
        reached["待开发"].add(key)
        if stage in reached:
            reached[stage].add(key)
    events = await db.execute(
        query(db, Event).with_only_columns(Event.company_id, Event.stage)
    )
    for key, stage in events:
        if key and stage in reached:
            reached[stage].add(key)
    quoted = await db.scalars(query(db, Quote).with_only_columns(Quote.company_id))
    reached["已报价"].update(key for key in quoted if key)
    return {stage: len(ids) for stage, ids in reached.items()}


@router.get("/packs")
async def packs(db=Depends(current)):
    return PACKS


@router.post("/discovery")
async def search(data: Search, db=Depends(current)):
    if data.provider=='google':raise HTTPException(409,'请从智能任务按 Place ID 查询')
    if (cfg.offline or db.info['org'].demo):raise HTTPException(409,'离线模式请使用授权文件')
    await debit(db, "search", data.provider)
    return await discover(data.provider, data.query, data.country, db.info["org"].demo)


@router.get("/companies")
async def companies(db=Depends(current)):
    rows = await db.scalars(
        query(db, Company).order_by(
            Company.star.desc(), Company.created_at.desc(), Company.name
        )
    )
    return [company_row(db, c) for c in rows]


def company_row(db, c):
    data = fields(c)
    if db.info["role"] == "sales":
        for k in ["website", "domain", "fact", "source", "form", "product"]:
            if "1688.com" in (data[k] or "").lower():
                data[k] = ""
    return visible(data, db.info["role"])


@router.get("/companies/{key}")
async def company(key: str, db=Depends(current)):
    c = await get(db, Company, key)
    result = company_row(db, c)
    for label, model in [
        ("contacts", Contact),
        ("snapshots", Snapshot),
        ("events", Event),
    ]:
        rows = await db.scalars(
            query(db, model)
            .where(model.company_id == key)
            .order_by(model.created_at.desc())
        )
        result[label] = [
            fields(row)
            for row in rows
            if db.info["role"] != "sales" or "1688.com" not in str(fields(row)).lower()
        ]
    return result


@router.post("/companies/capture")
@router.post("/companies")
async def capture(data: Lead, db=Depends(current)):
    org = db.info["org"]
    if org.plan == "Solo" and data.country_code not in ("SG", "MY"):
        raise HTTPException(403, "Solo 仅限新马")
    host = domain(data.website)
    if host and (
        host.endswith((".instagram.com", ".google.com", ".facebook.com"))
        or host.startswith(("shopee.", "google."))
        or host in {"instagram.com", "facebook.com", "maps.app.goo.gl"}
    ):
        host = None
    if host and await db.scalar(query(db, Company).filter_by(domain=host)):
        raise HTTPException(409, "该域名已建档")
    base = data.model_dump(
        exclude={"email", "phone", "whatsapp_e164", "language", "role"}
    )
    c = await add(
        db,
        Company,
        domain=host or None,
        shipping_zone=zone(data.country_code, data.city),
        **base,
    )
    if data.fact:
        await add(
            db,
            Snapshot,
            company_id=c.id,
            url=data.source or data.website,
            body=data.fact,
        )
    if data.email or data.phone or data.whatsapp_e164:
        await contact(
            c.id,
            ContactIn(
                **data.model_dump(
                    include={"email", "phone", "whatsapp_e164", "language", "role"}
                )
            ),
            db,
        )
    await save_contacts(db, c, extract(data.fact, c.country_code))
    return company_row(db, c)


@router.patch("/companies/{key}")
async def patch(key: str, data: Edit, db=Depends(current)):
    c = await get(db, Company, key)
    changes = data.model_dump(exclude_none=True, exclude={"revision"})
    stage_changed = data.stage and c.stage != data.stage
    if stage_changed:await local_stage(db,key)
    if c.eventDate and not changes.get("eventDate"):
        changes.pop("eventDate", None)
    stmt = update(Company).where(
        Company.tenant_id == c.tenant_id,
        Company.id == key,
        Company.revision == data.revision,
    )
    changed = await db.execute(stmt.values(revision=Company.revision + 1, **changes))
    if not changed.rowcount:
        raise HTTPException(409, "档案已更新，请刷新后合并")
    if stage_changed:
        await add(db, Event, company_id=c.id, stage=data.stage, text="阶段更新")
    await db.refresh(c)
    return company_row(db, c)


@router.post("/companies/{key}/contacts")
async def contact(key: str, data: ContactIn, db=Depends(current)):
    c = await get(db, Company, key)
    value = data.model_dump()
    for k in ("phone", "whatsapp_e164"):
        if value[k]:
            value[k] = phone(value[k], c.country_code)
            if not value[k]:
                raise ValueError("号码无效，请使用国际区号")
    return fields(await add(db, Contact, company_id=c.id, **value))


@router.get("/contacts/{key}")
async def contact_info(key: str, db=Depends(current)):
    return fields(await get(db, Contact, key))


@router.post("/contacts/{key}/verify")
async def verify(key: str, db=Depends(current)):
    p = await get(db, Contact, key)
    await contactable(db,p.company_id)
    if not p.email:
        raise ValueError("联系人没有邮箱")
    await debit(db, "enrich", "verify")
    p.verify_status = await verify_mail(p.email, db.info["org"].demo)
    return fields(p)


@router.post("/companies/{key}/enrich")
async def complete(key: str, db=Depends(current)):
    c = await get(db, Company, key)
    await contactable(db,c.id)
    await debit(db, "enrich", "crawl")
    return {"pages": await enrich(db, c)}


@router.post("/import")
async def upload(file: UploadFile, db=Depends(current)):
    allow(db, "owner", "admin")
    space = "demo" if db.info["org"].demo else "live"
    data=await file.read(20_000_001)
    if len(data)>20_000_000:raise HTTPException(413)
    docs = parse(data, "." + str(file.filename).split(".")[-1], space)
    if space not in docs:
        raise ValueError("备份空间不符")
    return {"added": await migrate(db, docs[space], space)}


@router.get("/imports")
async def batches(db=Depends(current)):
    allow(db, "owner", "admin")
    return [fields(b) for b in await db.scalars(query(db, ImportBatch))]


@router.get("/imports/{key}")
async def original(key: str, db=Depends(current)):
    allow(db, "owner", "admin")
    b = await get(db, ImportBatch, key)
    return {"space": b.space, "format": 1, "data": await restore(db, b.id)}


async def sku_row(db, s):
    if db.info["role"] == "sales":
        result = fields(
            s, "id name material moq weight_kg length width height carton market"
        )
        floor = cash(s.unit_cost + s.custom + (s.inbound + s.setup) / s.moq)
        return {
            **visible(result, "sales"),
            "floor_price": floor,
            "health": "达标" if s.market and s.market * 8 / 10 >= floor else "待核价",
        }
    tiers = await db.scalars(query(db, Tier).filter_by(sku_id=s.id).order_by(Tier.qty))
    return {**fields(s), "tiers": [fields(t, "qty unit_cost") for t in tiers]}


@router.get("/sourcing/skus")
async def skus(db=Depends(current)):
    return [
        await sku_row(db, s)
        for s in await db.scalars(query(db, SKU).order_by(SKU.created_at.desc()))
    ]


@router.post("/sourcing/skus")
async def create_sku(data: Product, db=Depends(current)):
    return await save_sku("", data, db)


@router.put("/sourcing/skus/{key}")
async def save_sku(key: str, data: Product, db=Depends(current)):
    allow(db, "owner", "procurement", "admin")
    body = data.model_dump(exclude={"tiers"})
    if key:
        s = await get(db, SKU, key)
        for k, v in body.items():
            setattr(s, k, v)
        await db.execute(
            delete(Tier).where(Tier.tenant_id == s.tenant_id, Tier.sku_id == key)
        )
    else:
        s = await add(db, SKU, **body)
    from app.pipeline.suppliers import link
    await link(db,s)
    for t in data.tiers:
        await add(db, Tier, sku_id=s.id, **t.model_dump())
    return await sku_row(db, s)


@router.post("/negotiate")
async def negotiate(data: Draft, db=Depends(current)):
    c = await get(db, Company, data.company_id)
    await contactable(db,c.id)
    prompt = f"Write a concise {data.language} buyer reply for {c.name} via {PACKS[c.country_code]['channel']}. Do not invent prices. Context: {data.context}"
    result = await generate(db, prompt, data.provider)
    return result or JSONResponse({"detail": "模型不可用或结构校验失败"}, 502)


@router.post("/probe/{provider}")
async def probe(provider: str, db=Depends(current)):
    allow(db, "admin", "owner")
    if provider not in ("deepseek", "gemini"):
        raise ValueError("不支持的模型")
    result = await generate(db, "Reply to: Can I get samples?", provider, True)
    return result or JSONResponse({"detail": "探针失败，请检查配置"}, 502)
