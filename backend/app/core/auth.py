import base64
import os
import time

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update

from app.core.config import PLANS, settings
from app.core.db import add, bind, query, session
from app.models import Ledger, Member, Secret, Tenant, month

hasher = PasswordHasher()


def verify(digest, password):
    try:
        return hasher.verify(digest, password)
    except VerificationError:
        return False


def token(account, tid):
    return jwt.encode(
        {"sub": account, "tid": tid, "exp": int(time.time()) + 43200, "iss": "studio"},
        settings.jwt_secret,
        algorithm="HS256",
    )


async def current(
    cred: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False)),
    db=Depends(session),
):
    try:
        if not cred:
            raise jwt.InvalidTokenError()
        data = jwt.decode(
            cred.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer="studio",
            options={"require": ["exp", "sub", "tid"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "请重新登录")
    await bind(db, data["tid"])
    member = await db.scalar(
        select(Member).filter_by(tenant_id=data["tid"], account_id=data["sub"])
    )
    if not member:
        raise HTTPException(403, "无权访问该空间")
    db.info.update(role=member.role, user=member.account_id)
    t = await db.get(Tenant, member.tenant_id)
    await renew(db, t)
    db.info["org"] = t
    return db


async def renew(db, t):
    if t.period != month():
        await db.execute(
            update(Tenant)
            .where(Tenant.id == t.id, Tenant.period != month())
            .values(period=month(), **quota(t.plan))
        )
        await db.refresh(t)


def allow(db, *roles):
    if db.info["role"] not in roles:
        raise HTTPException(403, "当前角色无权执行此操作")


def quota(plan):
    return {k: PLANS[plan][k] for k in ("ai", "search", "enrich")}


async def debit(db, kind, provider, free=False, amount=1):
    cost = 0 if free else amount
    col = getattr(Tenant, kind)
    balance = await db.scalar(
        update(Tenant)
        .where(Tenant.id == db.info["tenant"], col >= cost)
        .values({kind: col - cost})
        .returning(col)
    )
    if balance is None:
        raise HTTPException(402, f"{kind} 积分不足，请升级套餐")
    return await add(
        db, Ledger, kind=kind, delta=-cost, balance=balance, provider=provider
    )


def encrypt(tid, name, value):
    nonce = os.urandom(12)
    data = AESGCM(bytes.fromhex(settings.encryption_key)).encrypt(
        nonce, value.encode(), f"{tid}:{name}".encode()
    )
    return base64.b64encode(nonce + data).decode()


async def secret(db, name):
    obj = await db.scalar(query(db, Secret).where(Secret.name == name))
    if not obj:
        return ""
    buf = base64.b64decode(obj.ciphertext)
    return (
        AESGCM(bytes.fromhex(settings.encryption_key))
        .decrypt(buf[:12], buf[12:], f"{db.info['tenant']}:{name}".encode())
        .decode()
    )
