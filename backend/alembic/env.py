import asyncio

from alembic import context
from app.core.db import engine
from app.models import Base
from app.pipeline import models as pipeline_models  # noqa: F401


def run(conn):
    context.configure(connection=conn, target_metadata=Base.metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def migrate():
    async with engine.connect() as conn:
        await conn.run_sync(run)
    await engine.dispose()


asyncio.run(migrate())
