import asyncio
import hashlib
import hmac
import json
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select, update

from app.core.auth import allow, current, encrypt, hasher, quota, token, verify
from app.core.config import PLANS
from app.core.config import settings as cfg
from app.core.db import add, fields, query, session
from app.models import Account, BillingEvent, Ledger, Member, Secret, Tenant
from app.schemas import Brand, ChangeRole, Checkout, Invite, Login, Setting, Switch
from app.services.security import api

router = APIRouter()


async def login_payload(db, user, tid):
    rows = (
        await db.execute(
            select(Tenant, Member.role)
            .join(Member)
            .where(Member.account_id == user)
            .order_by(Tenant.demo, Tenant.created_at)
        )
    ).all()
    spaces = [dict(id=t.id, name=t.name, role=r) for t, r in rows]
    if not spaces:
        raise HTTPException(403, "无可用空间")
    chosen = tid or spaces[0]["id"]
    if not any(s["id"] == chosen for s in spaces):
        raise HTTPException(403, "无权限")
    return {"token": token(user, chosen), "spaces": spaces, "tenant_id": chosen}


@router.post("/login")
async def login(data: Login, db=Depends(session)):
    user = await db.scalar(select(Account).filter_by(email=data.email.lower()))
    if not user or not await asyncio.to_thread(
        verify, user.password_hash, data.password
    ):
        raise HTTPException(401, "邮箱或密码错误")
    return await login_payload(db, user.id, data.tenant_id)


@router.post("/switch")
async def switch(data: Switch, db=Depends(current)):
    return await login_payload(db, db.info["user"], data.tenant_id)


@router.get("/me")
async def me(db=Depends(current)):
    t = db.info["org"]
    return {
        **fields(t, "id name demo plan brand logo search enrich ai period"),
        "role": db.info["role"],
        "plans": PLANS,
        "offline": cfg.offline or t.demo,
        "checkout": bool(cfg.stripe_key and not cfg.offline and not t.demo),
        "features": {
            k: bool(v) and not cfg.offline and not t.demo
            for k, v in {
                "google": cfg.google_places_key,
                "serper": cfg.serper_key,
                "tavily": cfg.tavily_api_key,
                "searxng": cfg.searxng_url,
            }.items()
        },
    }


@router.get("/team")
async def members(db=Depends(current)):
    allow(db, "owner", "admin")
    return [
        dict(id=m.id, email=email, role=m.role)
        for m, email in await db.execute(
            select(Member, Account.email)
            .join(Account)
            .filter(Member.tenant_id == db.info["tenant"])
        )
    ]


@router.post("/team")
async def invite(data: Invite, db=Depends(current)):
    allow(db, "owner", "admin")
    if data.role == "admin":
        allow(db, "owner")
    t = db.info["org"]
    await db.execute(update(Tenant).where(Tenant.id == t.id).values(name=Tenant.name))
    if (
        await db.scalar(
            select(func.count()).select_from(Member).where(Member.tenant_id == t.id)
        )
        >= PLANS[t.plan]["seats"]
    ):
        raise HTTPException(402, "席位已满")
    user = await db.scalar(select(Account).filter_by(email=data.email.lower()))
    if not user:
        user = Account(
            email=data.email.lower(),
            password_hash=await asyncio.to_thread(hasher.hash, data.password),
        )
        db.add(user)
        await db.flush()
    db.add(Member(tenant_id=t.id, account_id=user.id, role=data.role))
    await db.flush()
    return {"email": user.email}


@router.patch("/team/{key}")
async def role(key: str, data: ChangeRole, db=Depends(current)):
    allow(db, "owner")
    member = await db.scalar(
        select(Member).filter_by(tenant_id=db.info["tenant"], id=key)
    )
    if not member or member.role == "owner":
        raise HTTPException(404)
    member.role = data.role
    return {"role": member.role}


@router.post("/brand")
async def brand(data: Brand, db=Depends(current)):
    allow(db, "owner", "admin")
    if data.logo and not data.logo.startswith("https://"):
        raise ValueError("Logo 仅支持 HTTPS")
    t = db.info["org"]
    t.brand, t.logo = data.brand, data.logo
    return data


@router.get("/settings")
async def configured(db=Depends(current)):
    allow(db, "owner", "admin")
    return [s.name for s in await db.scalars(query(db, Secret))]


@router.post("/settings")
async def configure(data: Setting, db=Depends(current)):
    allow(db, "owner", "admin")
    if data.name in ("deepseek", "gemini") and db.info["org"].plan != "Team":
        raise HTTPException(403, "Team 支持 BYOK")
    s = await db.scalar(query(db, Secret).filter_by(name=data.name))
    if data.value:
        if data.name in ("telegram", "smtp") and "|" not in data.value:
            raise ValueError("请用 | 分隔两个字段")
        value = encrypt(db.info["tenant"], data.name, data.value)
        if s:
            s.ciphertext = value
        else:
            await add(db, Secret, name=data.name, ciphertext=value)
    elif s:
        await db.delete(s)
    return {"configured": bool(data.value)}


@router.get("/ledger")
async def ledger(db=Depends(current)):
    allow(db, "owner", "admin")
    return [
        fields(row)
        for row in await db.scalars(
            query(db, Ledger).order_by(Ledger.created_at.desc()).limit(100)
        )
    ]


@router.post("/checkout")
async def checkout(data: Checkout, db=Depends(current)):
    allow(db, "owner")
    if (
        not cfg.stripe_key
        or not cfg.stripe_webhook_secret
        or data.plan not in cfg.stripe_prices
        or cfg.offline
        or db.info["org"].demo
    ):
        raise HTTPException(503, "未启用订阅")
    payload = {
        "mode": "subscription",
        "line_items[0][price]": cfg.stripe_prices[data.plan],
        "line_items[0][quantity]": "1",
        "subscription_data[metadata][tenant]": db.info["tenant"],
        "client_reference_id": db.info["tenant"],
        "success_url": cfg.public_url,
        "cancel_url": cfg.public_url,
    }
    result = await api(
        "POST",
        "https://api.stripe.com/v1/checkout/sessions",
        headers={"Authorization": "Bearer " + cfg.stripe_key},
        data=payload,
    )
    return {"url": result["url"]}


@router.post("/stripe")
async def stripe(request: Request, db=Depends(session)):
    body = await request.body()
    parts = [
        x.split("=", 1)
        for x in request.headers.get("stripe-signature", "").split(",")
        if "=" in x
    ]
    stamp = dict(parts).get("t", "0")
    mac = hmac.new(
        cfg.stripe_webhook_secret.encode(), stamp.encode() + b"." + body, hashlib.sha256
    ).hexdigest()
    if (
        not cfg.stripe_webhook_secret
        or abs(time.time() - int(stamp)) > 300
        or not any(k == "v1" and hmac.compare_digest(v, mac) for k, v in parts)
    ):
        raise HTTPException(400, "无效签名")
    event = json.loads(body)
    if event["type"] not in {
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    }:
        return {"ignored": True}
    sub = event["data"]["object"]
    tid = sub.get("metadata", {}).get("tenant")
    org = await db.get(Tenant, tid, with_for_update=True) if tid else None
    if not org or await db.scalar(
        select(BillingEvent).filter_by(external_id=event["id"])
    ):
        return {"ignored": True}
    plan = next(
        (
            p
            for p, k in cfg.stripe_prices.items()
            if k == sub["items"]["data"][0]["price"]["id"]
        ),
        None,
    )
    if plan not in PLANS:
        raise ValueError("未知价格")
    if sub["status"] not in ("active", "trialing"):
        plan = "Solo"
    db.add(BillingEvent(external_id=event["id"], tenant_id=tid))
    if org.plan != plan:
        org.plan = plan
        for k, v in quota(plan).items():
            setattr(org, k, v)
    org.customer = sub["customer"]
    return {"plan": org.plan}
