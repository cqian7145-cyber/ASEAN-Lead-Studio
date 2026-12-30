import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

tmp = tempfile.TemporaryDirectory()
root = Path(__file__).resolve().parents[1]
os.environ.update(
    DATABASE_URL="sqlite+aiosqlite:///" + Path(tmp.name, "test.db").as_posix(),
    LEGACY_PATH=str(Path(tmp.name, "missing")),
    OFFLINE="true",
    TEST_PROVIDERS="true",
    PRODUCTION="false",
    ADMIN_EMAIL="test@studio.local",
    ADMIN_PASSWORD="Testing-Only",
    REDIS_URL="",
    RATE_LIMIT="100000",
    PLAN="Team",
)
import asyncio

from app.cli.migrate_v1 import bootstrap
from app.core.db import engine
from app.main import app


@pytest.fixture(scope="session")
def client():
    subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(root / "alembic.ini"),
            "upgrade",
            "head",
        ],
        check=True,
    )

    async def seed():
        await bootstrap()
        await bootstrap()
        await engine.dispose()

    asyncio.run(seed())
    yield TestClient(app)
    asyncio.run(engine.dispose())


class Api:
    def __init__(self, c, login):
        self.c = c
        self.login = login
        self.headers = {"Authorization": "Bearer " + login["token"]}

    def __call__(self, path, body=None, code=200, method=None):
        res = self.c.request(
            method or ("GET" if body is None else "POST"),
            "/api/v1/" + path,
            headers=self.headers,
            json=body,
        )
        assert res.status_code == code, (path, res.text)
        return res.json()


@pytest.fixture(scope="session")
def a(client):
    return Api(
        client,
        client.post(
            "/api/v1/login",
            json=dict(email="test@studio.local", password="Testing-Only"),
        ).json(),
    )


@pytest.fixture(scope="session")
def b(client, a):
    return Api(client, a("switch", dict(tenant_id=a.login["spaces"][1]["id"])))
