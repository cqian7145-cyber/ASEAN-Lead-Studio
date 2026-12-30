"""Read-only V1 extraction, transactional import and lossless field archive."""

import argparse
import asyncio
import csv
import hashlib
import io
import json
import sqlite3
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from app.core.auth import hasher, quota, verify
from app.core.config import settings as cfg
from app.core.db import Session, add, bind, engine, query
from app.models import (
    SKU,
    Account,
    Alert,
    Company,
    Contact,
    Event,
    ImportBatch,
    Item,
    Member,
    Monitor,
    Original,
    Quote,
    Snapshot,
    Tenant,
)
from app.services.enrichment import domain, phone
from app.services.pricing import zone

HEADERS = dict(
    zip(
        "企业名称 国家 城市 行业 企业类型 官网 商务邮箱 商务电话 WhatsApp 联系表单 产品 来源 经营事实 经营信号 事件日期 渠道 阶段 跟进日期 核验 评分".split(),
        "name country city industry type website email phone whatsapp form product source fact signal eventDate via stage due verified score".split(),
    )
)


def parse(data, suffix, space="live"):
    raw = data.decode("utf-8-sig")
    if suffix.lower() == ".csv":
        leads = []
        for row in csv.DictReader(io.StringIO(raw, newline="")):
            leads.append({HEADERS.get(k, k): v for k, v in row.items()})
        return {space: dict(leads=leads)}
    doc = json.loads(raw)
    if isinstance(doc, list):
        return {space: {"leads": doc}}
    if any(k in doc for k in ["live", "demo"]):
        return {k: v.get("data", v) for k, v in doc.items() if k in ("live", "demo")}
    return {doc.get("space", space): doc.get("data", doc)}


def read_source(path, space="live"):
    path = Path(path).resolve()
    if path.suffix.lower() in (".json", ".csv"):
        return parse(path.read_bytes(), path.suffix, space)
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        tables = {
            r[0]
            for r in conn.execute("select name from sqlite_master where type='table'")
        }
        spaces = {}
        for row in conn.execute("select * from workspaces"):
            doc = json.loads(row["body"])
            key = row["space"] if "space" in row.keys() else doc.get("space", space)
            spaces[key] = doc.get("data", doc)
            if "version" in row.keys():
                spaces[key]["_version"] = row["version"]
        if "jobs" in tables:
            for job in conn.execute("select * from jobs"):
                d = dict(job)
                d["data"] = json.loads(d["data"])
                if "inbox" in tables:
                    d["inbox"] = [
                        dict(r)
                        for r in conn.execute(
                            "select * from inbox where job=?", (job["id"],)
                        )
                    ]
                spaces.setdefault(job["space"], {"leads": []}).setdefault(
                    "jobs", []
                ).append(d)
        return spaces
    finally:
        conn.close()


def flatten(value, path=()):
    if isinstance(value, (list, dict)) and value:
        for k, v in enumerate(value) if isinstance(value, list) else value.items():
            yield from flatten(v, path + (k,))
    else:
        yield (
            json.dumps(path, ensure_ascii=False),
            json.dumps(value, ensure_ascii=False),
        )


async def restore(db, batch):
    result = {}
    for row in await db.scalars(query(db, Original).filter_by(batch_id=batch)):
        path = json.loads(row.path)
        node = result
        for i, key in enumerate(path):
            if isinstance(node, list):
                while len(node) <= key:
                    node.append(None)
            if i == len(path) - 1:
                node[key] = json.loads(row.value)
            else:
                missing = (
                    (key not in node) if isinstance(node, dict) else node[key] is None
                )
                if missing:
                    node[key] = [] if isinstance(path[i + 1], int) else {}
                node = node[key]
    return result


def pick(row, keys):
    return {k: row[k] for k in keys.split() if row.get(k) is not None}


def number(row, k, default=0):
    return Decimal(str(row.get(k) or default))


def unpack(v):
    return str(v or "").removeprefix("'").strip()


async def migrate(db, data, space):
    if not any(
        k in data for k in ("leads", "events", "suppliers", "quotes", "jobs", "budget")
    ):
        raise ValueError("缺少旧版数据字段")
    digest = hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    if await db.scalar(query(db, ImportBatch).filter_by(digest=digest)):
        return 0
    batch = await add(db, ImportBatch, digest=digest, space=space)
    tid = db.info["tenant"]
    if "budget" in data:
        (await db.get(Tenant, tid)).budget = number(data, "budget")
    ids = {}
    domains = set(
        (await db.scalars(select(Company.domain).where(Company.tenant_id == tid))).all()
    )
    for i, r in enumerate(data.get("leads", [])):
        country = {
            "新加坡": "SG",
            "马来西亚": "MY",
            "Singapore": "SG",
            "Malaysia": "MY",
        }.get(r.get("country"), r.get("country_code") or r.get("country") or "MY")
        url = r.get("website") or ""
        try:
            host = domain(url) or None
        except ValueError:
            host = None
        c = await add(
            db,
            Company,
            country_code=country,
            shipping_zone=zone(country, r.get("city") or ""),
            domain=host if host not in domains else None,
            verified=str(r.get("verified")).lower() in ("已核验", "true", "1"),
            **pick(
                r,
                "name city industry type website form signal eventDate fact source via product due stage star created uen_or_ssm tags",
            ),
        )
        domains.add(host)
        ids[r.get("id", i)] = c.id
        for p in [r] + r.get("contacts", []):
            mail = unpack(p.get("email"))
            tel = unpack(p.get("phone"))
            wa = unpack(p.get("whatsapp") or p.get("whatsapp_e164"))
            if mail or tel or wa or p is not r:
                await add(
                    db,
                    Contact,
                    company_id=c.id,
                    name=p.get("name", "") if p is not r else "",
                    role=p.get("role", "Office"),
                    email=mail,
                    phone=phone(tel, country) or tel,
                    whatsapp_e164=phone(wa, country),
                    wa_link=wa if wa.startswith("https://") else "",
                )
        if r.get("fact"):
            await add(
                db,
                Snapshot,
                company_id=c.id,
                url=r.get("source") or url,
                body=r["fact"],
            )
        for s in r.get("snapshots", []):
            await add(
                db,
                Snapshot,
                company_id=c.id,
                url=s.get("url", url),
                body=s.get("body", s.get("text", "")),
            )
    for r in data.get("events", []):
        await add(
            db,
            Event,
            company_id=ids.get(r.get("lead")),
            **pick(r, "date stage text template product reason"),
        )
    from app.pipeline.suppliers import link
    for r in data.get("suppliers", []):
        sku=await add(
            db,
            SKU,
            name=r.get("product") or r.get("name", ""),
            supplier=r.get("name", ""),
            factory_source_url=r.get("source", ""),
            unit_cost=number(r, "unit"),
            inbound=number(r, "freight"),
            moq=max(1, int(number(r, "moq", 1))),
            **pick(r, "market custom days note"),
        )
        await link(db,sku)
    for r in data.get("quotes", []):
        qty = int(number(r, "qty", 1))
        price = number(r, "price")
        co = await db.get(Company, ids[r["lead"]]) if r.get("lead") in ids else None
        q = await add(
            db,
            Quote,
            company_id=co.id if co else None,
            buyer=co.name if co else "",
            number=str(r.get("id", "V1")),
            mode="legacy",
            total=qty * price,
            revenue=qty * price * number(r, "fx"),
            **pick(r, "date currency fx status received paid"),
        )
        await add(
            db,
            Item,
            quote_id=q.id,
            name=r.get("product", ""),
            qty=qty,
            price=price,
            unit_cost=number(r, "unit"),
        )
    for j in data.get("jobs", []):
        d = j["data"]
        m = await add(
            db,
            Monitor,
            url=d.get("url", ""),
            keyword=d.get("q") or d.get("query", ""),
            provider=d.get("provider") or "tavily",
            hours=d.get("hours", 24),
            next_run=j["next"],
            last=j["last"],
            active=bool(j["active"]),
            status=j["status"],
        )
        for msg in j.get("inbox", []):
            await add(
                db,
                Alert,
                monitor_id=m.id,
                text=msg["result"],
                created_at=msg["created"],
            )
    db.add_all(
        Original(tenant_id=tid, batch_id=batch.id, path=k, value=v)
        for k, v in flatten(data)
    )
    await db.flush()
    return len(data.get("leads", []))


async def bootstrap(source=None, space="live"):
    path = Path(source or cfg.legacy_path)
    raw = read_source(path, space) if source or path.is_file() else {}
    async with Session.begin() as db:
        owner = await db.scalar(
            select(Account).filter_by(email=cfg.admin_email.lower())
        )
        if not owner:
            owner = Account(
                email=cfg.admin_email.lower(),
                password_hash=hasher.hash(cfg.admin_password),
            )
            db.add(owner)
            await db.flush()
        elif cfg.production and verify(owner.password_hash, "Local-Studio-2026"):
            raise ValueError("生产环境不可沿用本地初始密码")
        for key in dict.fromkeys(["live", "demo", *raw]):
            name = {"live": "实战空间", "demo": "演示空间"}.get(key, key)
            org = await db.scalar(
                select(Tenant)
                .join(Member)
                .where(
                    Member.account_id == owner.id,
                    Tenant.name == name,
                    Member.role == "owner",
                )
            )
            if not org:
                org = Tenant(
                    name=name, demo=key == "demo", plan=cfg.plan, **quota(cfg.plan)
                )
                db.add(org)
                await db.flush()
                db.add(Member(account_id=owner.id, tenant_id=org.id, role="owner"))
            await bind(db, org.id)
            from app.pipeline.suppliers import reconcile
            await reconcile(db)
            if key in raw:
                await migrate(db, raw[key], key)
            elif not await db.scalar(query(db, ImportBatch)):
                await migrate(
                    db,
                    json.loads(
                        Path(__file__)
                        .with_name(key + ".json")
                        .read_text(encoding="utf8")
                    ),
                    key,
                )


async def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("path", nargs="?")
    parser.add_argument("--space", default="live")
    args = parser.parse_args()
    await bootstrap(args.path, args.space)
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(run())
