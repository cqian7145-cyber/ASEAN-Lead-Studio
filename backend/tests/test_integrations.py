import asyncio
import hashlib
import hmac
import json
import time

import pytest
from app.cli.migrate_v1 import read_source
from app.core.auth import secret
from app.core.config import settings as cfg
from app.core.db import Session, bind, engine, query
from app.models import Secret
from app.services import discovery, enrichment, security
from app.services.outreach import link
from app.services.pricing import zone


@pytest.mark.parametrize("provider", ["google", "tavily", "serper", "searxng"])
def test_discovery_contract(provider, monkeypatch):
    async def call(method, url, **kw):
        if provider == "google":
            assert (
                kw["headers"]["X-Goog-Api-Key"] == "secret"
                and kw["json"]["regionCode"] == "MY"
            )
            return {
                "places": [
                    {
                        "displayName": {"text": "Coffee"},
                        "websiteUri": "https://coffee.example",
                    }
                ]
            }
        if provider == "serper":
            assert kw["json"]["gl"] == "my"
            return {"organic": [{"title": "Coffee", "link": "https://coffee.example"}]}
        if provider == "tavily":
            assert kw["headers"]["Authorization"] == "Bearer secret"
        if provider == "searxng":
            assert method == "GET" and kw["params"]["format"] == "json"
        return {"results": [{"title": "Coffee", "url": "https://coffee.example"}]}

    monkeypatch.setattr(cfg, "offline", False)
    for name in ["google_places_key", "serper_key", "tavily_api_key", "searxng_url"]:
        monkeypatch.setattr(cfg, name, "secret")
    monkeypatch.setattr(discovery, "api", call)
    rows = asyncio.run(discovery.discover(provider, "coffee", "MY"))
    assert rows[0]["website"] == "https://coffee.example"


@pytest.mark.parametrize("provider", ["jina", "firecrawl"])
def test_reader(provider, monkeypatch):
    async def call(method, url, **kw):
        if provider == "jina":
            assert url == "https://r.jina.ai/https://example.org"
        else:
            assert kw["json"]["onlyMainContent"]
        return {"data": {"html": "Body", "content": "Body"}}

    async def public(host):
        return ["1.1.1.1"]

    monkeypatch.setattr(security, "resolve", public)
    monkeypatch.setattr(cfg, "offline", False)
    monkeypatch.setattr(cfg, "reader", provider)
    monkeypatch.setattr(cfg, "firecrawl_api_key", "key")
    monkeypatch.setattr(enrichment, "api", call)
    assert asyncio.run(enrichment.read("https://example.org")) == "Body"


def test_packs(a):
    packs = a("packs")
    assert len(packs) == 7
    assert packs["VN"]["channel"] == "Zalo" and "东兴" in packs["VN"]["route"]
    assert packs["TH"]["channel"] == "LINE OA"
    assert "BPOM" in packs["ID"]["compliance"]
    assert "Viber" in packs["PH"]["channel"]
    assert zone("MY", "Kota Kinabalu") == "MY_EAST"
    assert zone("MY", "Kuala Lumpur") == "MY_WEST"


def test_address_links():
    assert "phone=6591234567&text=A%26B" in link("+6591234567", "A&B")
    entries = enrichment.extract(
        "012-345 6789 +65 9123 4567\nwa.me/60123456789\nwa.link/ctacode\n2025-04-15",
        "MY",
    )
    assert len(entries) == 3
    assert {x.get("phone") for x in entries} == {None, "+60123456789", "+6591234567"}
    assert not enrichment.extract("UEN: 202521234A 2026-12-12", "SG")


def test_byok_context(a, b):
    a("settings", dict(name="gemini", value="credential"))

    async def check():
        async with Session.begin() as db:
            await bind(db, a.login["tenant_id"])
            assert await secret(db, "gemini") == "credential"
            s = await db.scalar(query(db, Secret).filter_by(name="gemini"))
            assert "credential" not in s.ciphertext
            await bind(db, b.login["tenant_id"])
            assert await secret(db, "gemini") == ""
        await engine.dispose()

    asyncio.run(check())
    a("settings", dict(name="gemini", value=""))


def test_billing_replay(a, client, monkeypatch):
    monkeypatch.setattr(cfg, "stripe_prices", {"Team": "price1"})
    monkeypatch.setattr(cfg, "stripe_webhook_secret", "webhook")
    payload = json.dumps(
        dict(
            id="evt_1",
            type="customer.subscription.created",
            data={
                "object": {
                    "metadata": {"tenant": a.login["tenant_id"]},
                    "status": "active",
                    "customer": "c_1",
                    "items": {"data": [{"price": {"id": "price1"}}]},
                }
            },
        )
    ).encode()
    ts = str(int(time.time()))
    digest = hmac.new(
        b"webhook", ts.encode() + b"." + payload, hashlib.sha256
    ).hexdigest()

    def send(sig):
        return client.post(
            "/api/v1/stripe",
            content=payload,
            headers={"stripe-signature": "t=" + ts + ",v1=" + sig},
        )

    assert send("abc").status_code == 400
    assert send(digest).json()["plan"] == "Team"
    assert send(digest).json()["ignored"]


def test_v1_jobs(tmp_path):
    import sqlite3

    db = tmp_path / "studio.sqlite3"
    with sqlite3.connect(db) as c:
        c.executescript("""create table workspaces(space text,body text,version integer);
  create table jobs(id integer,space text,data text,active int,next int,status text,last int);
  create table inbox(job int,created int,result text);
  insert into workspaces values ('live','{"leads":[]}',4);
  insert into jobs values(1,'live','{"q":"RFQ"}',1,200,'首次快照',50);
  insert into inbox values(1,50,'snapshot');""")
    d = read_source(db)["live"]
    assert d["jobs"][0]["inbox"][0]["result"] == "snapshot" and d["_version"] == 4
