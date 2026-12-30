import base64
import secrets

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select, update

from app.core.auth import allow, current
from app.core.config import PLANS
from app.core.config import settings as cfg
from app.core.db import add, fields, get, query, session
from app.models import (
    Alert,
    Company,
    Contact,
    Event,
    Handle,
    Message,
    Monitor,
    Quote,
    Tenant,
    now,
)
from app.pipeline.governance import contactable
from app.schemas import EditMessage, Sequence, Watch
from app.services.enrichment import verify_mail
from app.services.outreach import link, send
from app.services.pricing import PACKS
from app.services.quotes import capability

router = APIRouter()
public = APIRouter()


@router.post("/sequences")
async def sequence(data: Sequence, db=Depends(current)):
    allow(db, "owner", "admin", "sales")
    p = await get(db, Contact, data.contact_id)
    await contactable(db,p.company_id)
    c = await get(db, Company, p.company_id)
    pack = PACKS[c.country_code]
    url = ""
    if data.quote_id:
        q = await get(db, Quote, data.quote_id)
        if q.company_id != c.id or not q.share_token:
            raise ValueError("请选择该客户有效的报价")
        url = cfg.public_url + "/q/" + q.share_token
    messages = []
    for step, (day, channel, text) in enumerate(
        [
            (0, "email", data.draft or "May I share our custom kit with you?"),
            (1, pack["channel"], pack["template"]),
            (4, "email", "Would you like to review a branded sample before ordering?"),
            (9, pack["channel"], "When would delivery work best for you?"),
        ],
        1,
    ):
        cap = secrets.token_urlsafe(24)
        msg = await add(
            db,
            Message,
            token=cap,
            company_id=c.id,
            contact_id=p.id,
            step=step,
            channel=channel,
            draft=(text + " " + url).strip(),
            due=now() + day * 86400,
        )
        db.add(Handle(token=cap, kind="mail", tenant_id=c.tenant_id, target=msg.id))
        messages.append(fields(msg))
    return messages


@router.get("/messages")
async def messages(db=Depends(current)):
    out = []
    stmt = (
        query(db, Message)
        .add_columns(Contact)
        .join(Contact, Message.contact_id == Contact.id)
        .where(Contact.tenant_id == db.info["tenant"])
        .order_by(Message.due)
    )
    for msg, p in await db.execute(stmt):
        if msg.status=="blocked":continue
        tel = p.whatsapp_e164 or p.phone
        out.append(
            {
                **fields(msg),
                "email": p.email,
                "verify_status": p.verify_status,
                "phone": tel,
                "wa_url": link(tel, msg.draft)
                if tel and msg.channel == "WhatsApp"
                else p.wa_link,
            }
        )
    return out


@router.patch("/messages/{key}")
async def revise(key: str, data: EditMessage, db=Depends(current)):
    allow(db, "owner", "admin", "sales")
    msg = await get(db, Message, key)
    await contactable(db,msg.company_id)
    if msg.status != "pending":
        raise HTTPException(409)
    msg.draft = data.draft
    return fields(msg)


@router.post("/messages/{key}/approve")
async def approve(key: str, db=Depends(current)):
    allow(db, "owner", "admin", "sales")
    msg = await get(db, Message, key)
    await contactable(db,msg.company_id)
    p = await get(db, Contact, msg.contact_id)
    if msg.channel == "email":
        if p.verify_status != "deliverable" or not p.email:
            raise HTTPException(409, "须先验活邮箱")
        if (
            not cfg.offline
            and not db.info["org"].demo
            and await verify_mail(p.email) != "deliverable"
        ):
            raise HTTPException(409, "发信前复核未通过")
    locked = await db.execute(
        update(Message)
        .where(
            Message.id == key,
            Message.tenant_id == msg.tenant_id,
            Message.status == "pending",
        )
        .values(status="sending")
    )
    if not locked.rowcount:
        raise HTTPException(409, "请勿重复发送")
    msg.status = await send(db, msg, p) if msg.channel == "email" else "confirmed"
    c = await get(db, Company, msg.company_id)
    from app.pipeline.models import Deal
    deal=await db.scalar(query(db,Deal).filter_by(company_id=c.id))
    if c.stage == "待开发" and msg.status != "simulated" and not (deal and deal.origin=="twenty"):
        if deal and deal.stage=="qualified":deal.stage="contacted"
        c.stage = "已联系"
        c.revision += 1
    await add(
        db,
        Event,
        company_id=c.id,
        stage=c.stage,
        text=msg.channel + " · " + msg.status + " · " + msg.draft,
    )
    return fields(msg)


@public.get("/t/{token}")
async def pixel(token: str, db=Depends(session)):
    msg = await get(db, Message, await capability(db, token, "mail"))
    msg.opened = now()
    return Response(
        base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=="),
        media_type="image/gif",
        headers={"Cache-Control": "no-store"},
    )


@router.get("/alerts")
async def alerts(db=Depends(current)):
    return [
        fields(a)
        for a in await db.scalars(
            query(db, Alert).order_by(Alert.created_at.desc()).limit(100)
        )
    ]


@router.get("/monitors")
async def monitors(db=Depends(current)):
    return [
        fields(m, "id url keyword hours next_run last attempts status active")
        for m in await db.scalars(query(db, Monitor))
    ]


@router.post("/monitors")
async def watch(data: Watch, db=Depends(current)):
    if data.keyword and data.provider=="google":raise HTTPException(409,"请选择授权监测来源")
    org = db.info["org"]
    await db.execute(update(Tenant).where(Tenant.id == org.id).values(name=Tenant.name))
    count = await db.scalar(
        select(func.count()).select_from(query(db, Monitor).subquery())
    )
    if count >= PLANS[org.plan]["monitors"]:
        raise HTTPException(402, "监测配额不足")
    return fields(await add(db, Monitor, **data.model_dump()))


@router.patch("/monitors/{key}")
async def toggle(key: str, db=Depends(current)):
    m = await get(db, Monitor, key)
    m.active = not m.active
    m.next_run = now()
    m.attempts = 0
    return fields(m)


@router.delete("/monitors/{key}")
async def remove(key: str, db=Depends(current)):
    await db.delete(await get(db, Monitor, key))
    return {"deleted": True}
