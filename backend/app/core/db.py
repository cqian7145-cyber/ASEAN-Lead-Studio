from fastapi import HTTPException
from sqlalchemy import event, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models import Owned

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    **(
        {"connect_args": {"timeout": 30}}
        if settings.database_url.startswith("sqlite")
        else {}
    ),
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine.sync_engine, "connect")
    def configure(db, record):
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=30000")


Session = async_sessionmaker(engine, expire_on_commit=False)


async def session():
    async with Session.begin() as db:
        yield db


async def bind(db, tid):
    if db.get_bind().dialect.name == "postgresql":
        await db.execute(
            text("select set_config('studio.tenant',:tenant,true)"), {"tenant": tid}
        )
    db.info["tenant"] = tid


def query(db, model):
    if not issubclass(model, Owned):
        raise TypeError(model)
    return select(model).where(model.tenant_id == db.info["tenant"])


async def get(db, model, key):
    row = await db.scalar(query(db, model).where(model.id == key))
    if row is None:
        raise HTTPException(404, "记录不存在")
    return row


async def add(db, entity, **kw):
    obj = entity(tenant_id=db.info["tenant"], **kw)
    db.add(obj)
    await db.flush()
    return obj


def fields(obj, keys=None):
    return {
        k: getattr(obj, k)
        for k in (keys.split() if keys else obj.__table__.columns.keys())
        if k != "tenant_id"
    }
