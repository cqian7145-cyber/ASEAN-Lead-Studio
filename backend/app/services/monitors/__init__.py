import asyncio
import hashlib
import logging
import re
from difflib import SequenceMatcher

from sqlalchemy import select, update

from app.core.auth import debit, renew
from app.core.config import settings as cfg
from app.core.db import Session, add, bind, query
from app.models import Alert, Monitor, Tenant, now
from app.services.discovery import discover
from app.services.enrichment import clean, read
from app.services.outreach import push


def simhash(text):
    weights = [0] * 64
    for word in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower()):
        bits = int.from_bytes(
            hashlib.blake2b(word.encode(), digest_size=8).digest(), "big"
        )
        for i in range(64):
            weights[i] += 1 if (bits >> i) & 1 else -1
    return sum(1 << i for i, x in enumerate(weights) if x > 0)


SIGNAL = re.compile(
    r"\b(?:new (?:branch|outlet|store|product|collection)|grand opening|opening soon|tender|rfq|seeking distributors|pembukaan|cawangan baharu)\b|新店|开业|招标|新品|新增分店|采购公告",
    re.I,
)


def changes(old, new):
    if not old or old == new:
        return []
    prior = old.splitlines()
    results = []
    for line in dict.fromkeys(new.splitlines()):
        if line in prior or not SIGNAL.search(line):
            continue
        if any(
            SIGNAL.search(p)
            and (simhash(p) ^ simhash(line)).bit_count() <= 3
            and SequenceMatcher(None, p, line).ratio() > 0.94
            for p in prior[:200]
        ):
            continue
        results.append(line[:300])
    return results


async def check(db, m, clock=now):
    if not m.url and m.provider=="google":
        m.active=False
        m.status="请使用授权来源进行监测"
        return
    if (cfg.offline or db.info["org"].demo) and not cfg.test_providers:
        m.status="等待在线环境"
        m.next_run=clock()+600
        return
    try:
        async with db.begin_nested():
            await debit(db, "enrich" if m.url else "search", "monitor")
            demo = db.info["org"].demo
            if m.url:
                content = clean(await read(m.url, offline=demo))[0]
            else:
                content = "\n".join(
                    sorted(
                        r["name"] + " " + r["fact"]
                        for r in await discover(m.provider, m.keyword, "SG", demo)
                    )
                )
            if not content:
                raise ValueError("empty")
            diff = changes(m.previous, content)
            if diff:
                await push(db, (m.url or m.keyword) + " · " + "\n".join(diff[:5]))
            m.status = (
                "发现商机" if diff else "无新增信号" if m.previous else "已建快照"
            )
            m.previous = content
            m.digest = str(simhash(content))
            m.last = clock()
            m.next_run = m.last + m.hours * 3600
            m.attempts = 0
    except Exception as e:
        m.attempts += 1
        m.status = f"失败 {m.attempts} · {type(e).__name__}"
        if m.attempts <= 3:
            m.next_run = clock() + 60 * 2 ** (m.attempts - 1)
        else:
            m.active = False
            await add(
                db,
                Alert,
                monitor_id=m.id,
                text="监测连续失败，已暂停 " + (m.url or m.keyword),
            )


class Queue:
    def __init__(self):
        self.local = asyncio.Queue()
        self.redis = None
        if cfg.redis_url:
            from redis.asyncio import Redis

            self.redis = Redis.from_url(cfg.redis_url, decode_responses=True)

    async def put(self, key):
        if self.redis:
            await self.redis.rpush("studio:jobs", key)
        else:
            await self.local.put(key)

    async def take(self):
        if self.redis:
            result = await self.redis.blpop("studio:jobs", timeout=2)
            return result[1] if result else None
        return await self.local.get()


async def schedule(queue):
    async with Session.begin() as db:
        ids = list(await db.scalars(select(Tenant.id)))
    for tid in ids:
        async with Session.begin() as db:
            await bind(db, tid)
            rows = await db.scalars(
                update(Monitor)
                .where(
                    Monitor.tenant_id == tid,
                    Monitor.active.is_(True),
                    Monitor.next_run <= now(),
                )
                .values(next_run=now() + 180)
                .returning(Monitor.id)
            )
            jobs = [tid + ":" + key for key in rows]
        for job in jobs:
            await queue.put(job)


async def consume(queue):
    key = await queue.take()
    if not key:
        return
    tid, mid = key.split(":")
    async with Session.begin() as db:
        await bind(db, tid)
        db.info["org"] = await db.get(Tenant, tid)
        m = await db.scalar(
            query(db, Monitor).filter_by(id=mid, active=True).with_for_update()
        )
        if m:
            await renew(db, db.info["org"])
            await check(db, m)


async def loop(fn, q, delay):
    while True:
        try:
            await fn(q)
            await asyncio.sleep(delay)
        except Exception:
            logging.exception("monitor queue failed")
            await asyncio.sleep(5)


async def worker():
    q = Queue()
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(loop(schedule, q, 5))
            group.create_task(loop(consume, q, 0))
    finally:
        if q.redis:
            await q.redis.aclose()


if __name__ == "__main__":
    asyncio.run(worker())
