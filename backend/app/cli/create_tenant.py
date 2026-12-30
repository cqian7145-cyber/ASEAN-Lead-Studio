"""Provision a separate customer workspace from the operator console."""

import argparse
import asyncio
import getpass

from sqlalchemy import select

from app.core.auth import hasher, quota
from app.core.config import PLANS
from app.core.db import Session, engine
from app.models import Account, Member, Tenant


async def create(name, email, plan):
    async with Session.begin() as db:
        account = await db.scalar(select(Account).filter_by(email=email.lower()))
        if not account:
            password = getpass.getpass("Initial owner password (14+ characters): ")
            if len(password) < 14:
                raise ValueError("Password too short")
            account = Account(email=email.lower(), password_hash=hasher.hash(password))
            db.add(account)
            await db.flush()
        tenant = Tenant(name=name, plan=plan, **quota(plan))
        db.add(tenant)
        await db.flush()
        db.add(Member(account_id=account.id, tenant_id=tenant.id, role="owner"))
        key = tenant.id
    await engine.dispose()
    print("Workspace created", key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("email")
    parser.add_argument("--plan", choices=PLANS, default="Solo")
    options = parser.parse_args()
    asyncio.run(create(**vars(options)))
