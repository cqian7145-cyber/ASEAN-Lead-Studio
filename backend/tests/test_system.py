import asyncio
import json
import re
import sqlite3
from decimal import Decimal as D
from types import SimpleNamespace

import httpx
import pytest
from app.cli.migrate_v1 import migrate, parse, read_source, restore
from app.core.auth import debit
from app.core.config import settings as cfg
from app.core.db import Session, add, bind, engine, query
from app.models import (
    Company,
    Contact,
    ImportBatch,
    Item,
    Ledger,
    Monitor,
    Quote,
    Tenant,
)
from app.schemas import Order
from app.services import enrichment, llm, monitors, outreach, security
from app.services.pricing import calculate
from conftest import Api
from fastapi import HTTPException
from sqlalchemy import update

product = dict(
    name="Custom acrylic",
    supplier="Factory X",
    factory_source_url="https://detail.1688.com/offer/123.html",
    moq=50,
    unit_cost=14,
    custom=2,
    weight_kg=0.09,
    carton=50,
    length=52,
    width=42,
    height=38,
    inbound=320,
    market=40,
    setup=0,
)


def order(cid, sid):
    return dict(
        company_id=cid,
        items=[dict(sku_id=sid, qty=500, price=6.8)],
        currency="SGD",
        zone="SG",
        fx=5.38,
    )


def calc(**kw):
    s = SimpleNamespace(
        **{k: D(str(v)) if type(v) in (int, float) else v for k, v in product.items()}
    )
    return calculate(Order(**(order("c", "s") | kw)), {"s": (s, [])})


def test_report():
    r = calc()
    assert r["actual"] == 45 and r["volume"] == D(".82992")
    assert r["volumetric"] == r["air"] == D(".82992") * D("166.67")
    assert r["freight"] == 3180 and r["procurement"] == 8320
    assert r["tax"] == D("1646.28") and r["clearance"] == 150
    assert r["revenue"] == 18292 and r["losses"] == D("548.76")
    assert r["profit"] == D("4446.96")
    assert r["profit"] + r["tax"] - round(r["tax"]) == D("4447.24")


def test_malaysia():
    w, e = [
        calc(zone=z, currency="MYR", fx=1.6, mode="sea") for z in ("MY_WEST", "MY_EAST")
    ]
    assert e["freight"] > w["freight"] * D("1.8")
    assert w["tax"] == 544 and w["sea"] == D(".82992")
    assert calc(zone="MY_EAST", tax_mode="inclusive")["tax"] == 0
    assert calc(zone="MY_WEST", tax_mode="sst", sst=0.06, cif=1000)["tax"] == 60
    assert calc(cbd=True)["freight"] == 3265
    with pytest.raises(ValueError):
        calc(fx=1)


def test_tiers_and_bundle():
    s = SimpleNamespace(**(product | dict(weight_kg=D(".09"), moq=1000, setup=400)))
    r = calculate(
        Order(
            **(
                order("c", "s")
                | {"items": [dict(sku_id=k, qty=51, price=30) for k in ("s", "b")]}
            )
        ),
        {k: (s, [SimpleNamespace(qty=800, unit_cost=10)]) for k in ("s", "b")},
    )
    assert r["procurement"] == 25440 and r["volume"] == D(".331968")
    assert r["sea"] == D(".5")


@pytest.mark.parametrize(
    "host",
    [
        "127.0.0.1",
        "[::1]",
        "[::ffff:127.0.0.1]",
        "10.0.0.1",
        "192.168.1.1",
        "169.254.169.254",
        "[fc00::1]",
        "224.0.0.1",
    ],
)
def test_ssrf(host):
    with pytest.raises(ValueError):
        asyncio.run(security.checked("https://" + host))


@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_redirect(monkeypatch, status):
    async def dns(host):
        return ["93.184.216.34"] if host != "private.test" else ["10.1.1.1"]

    monkeypatch.setattr(security, "resolve", dns)

    def handler(request):
        assert request.url.host == "93.184.216.34"
        assert request.headers["host"] == request.extensions["sni_hostname"]
        if request.url.path == "/ok":
            return httpx.Response(200, text="ok")
        return httpx.Response(
            status,
            headers={
                "Location": {"/bad": "https://private.test", "/loop": "/loop"}.get(
                    request.url.path, "https://next.test/ok"
                )
            },
        )

    for path in ("/", "/bad", "/loop"):
        req = security.fetch(
            "https://a.test" + path, transport=httpx.MockTransport(handler)
        )
        if path == "/":
            assert asyncio.run(req) == "ok"
        else:
            with pytest.raises(ValueError):
                asyncio.run(req)


def test_auth_isolation(a, b, client):
    assert client.get("/api/v1/companies").status_code == 401
    assert len([c for c in a("companies") if c["via"].startswith("官网调研")]) == 8
    assert len(b("companies")) == 36
    assert b("funnel")["待开发"] == 36
    assert b("funnel")["已报价"] >= 4
    a("switch", dict(tenant_id="absent"), 403)
    c = b("companies")[0]["id"]
    p = b(f"companies/{c}/contacts", dict(email="p@test.example"))
    m = b("monitors", dict(keyword="tender"))
    for path in ("companies/" + c, "contacts/" + p["id"]):
        a(path, code=404)
    a("companies/" + c, dict(revision=1, star=True), 404, "PATCH")
    a("companies/" + c + "/contacts", dict(email="a@b.cc"), 404)
    a("contacts/" + p["id"] + "/verify", {}, 404)
    a("monitors/" + m["id"], {}, 404, "PATCH")
    q = b("quotes")[0]
    a("quotes/" + q["id"], code=404)
    a("quotes/" + q["id"] + "/share", code=404, method="DELETE")
    assert q["id"] not in str(a("quotes"))
    assert m["id"] not in str(a("monitors"))
    assert c not in str(a("companies"))


def setup_order(a):
    c = a("companies", dict(name="SG Coffee", country_code="SG"))
    s = a("sourcing/skus", product)
    return order(c["id"], s["id"])


def test_sales(a, client):
    login = dict(email="sales@example.com", password="SalesSecret1")
    a("team", dict(**login, role="sales"))
    sale = Api(client, client.post("/api/v1/login", json=login).json())
    sale("switch", dict(tenant_id=a.login["spaces"][1]["id"]), 403)
    data = setup_order(a)
    result = sale("quotes", data)
    for res in (
        sale("companies"),
        sale("sourcing/skus"),
        sale("quotes"),
        sale("quotes/" + result["id"]),
        sale("quotes/preview", data),
    ):
        for word in [
            "unit_cost",
            "factory_source_url",
            "1688.com",
            "procurement",
            "Factory X",
        ]:
            assert word not in str(res)
    assert "floor_price" in result and result["health"] == "达标"
    sale("sourcing/skus", product, 403)
    sale("imports", code=403)
    sale("team", code=403)


def test_receipt(a, client, monkeypatch):
    data = setup_order(a)
    q = a("quotes", data)
    url = "/q/" + q["share_token"]
    html = client.get(url).text
    assert "Proforma Invoice" in html and "1688" not in html
    assert client.get(url + "/pdf").content.startswith(b"%PDF")
    visit = re.search("visit_id:'(.*?)'", html)[1]
    a(
        "settings",
        dict(name="feishu", value="https://open.feishu.cn/open-apis/bot/v2/hook/abcd"),
    )
    a("settings", dict(name="telegram", value="123:abc|77"))
    calls = []

    async def telegram(*args, **kw):
        calls.append(args[1])
        return {"ok": True}

    async def feishu(url, **kw):
        calls.append(url)
        return '{"code":0}'

    monkeypatch.setattr(outreach, "api", telegram)
    monkeypatch.setattr(outreach, "fetch", feishu)
    monkeypatch.setattr(cfg, "offline", False)
    for t in (5, 16, 16, 9, 20):
        assert (
            client.post(url + "/read", json=dict(visit_id=visit, seconds=t)).status_code
            == 200
        )
    assert len(calls) == 2 and "feishu" in calls[0] and "telegram" in calls[1]
    assert a("quotes/" + q["id"])["seconds"] == 20
    a("quotes/" + q["id"] + "/share", method="DELETE")
    assert client.get(url).status_code == 404


def test_enrichment(a, monkeypatch):
    visited = []

    async def read(url, *args):
        visited.append(url)
        if url.endswith("contact"):
            return "<p>buyer@hello.my</p><a href='https://api.whatsapp.com/send?phone=60123456789'>hi</a><a href='https://wa.link/abc'>WA</a>"
        return "<p>New outlet opening soon</p><p>office@hello.my</p><a href='/contact'>Contact</a><a href='https://foreign.com/about'>X</a>"

    monkeypatch.setattr(enrichment, "read", read)
    c = a(
        "companies",
        dict(
            name="Tea",
            country_code="MY",
            city="古晋",
            website="https://tea.example",
            eventDate="2026-01-01",
        ),
    )
    k = "companies/" + c["id"]
    a(k + "/enrich", {})
    info = a(k)
    assert info["shipping_zone"] == "MY_EAST" and info["eventDate"] == "2026-01-01"
    assert len(visited) == 4 and all(
        x.startswith("https://tea.example") for x in visited
    )
    assert len(info["snapshots"]) == 4
    assert {"buyer@hello.my", "office@hello.my"} <= {
        p["email"] for p in info["contacts"]
    }
    assert "+60123456789" in str(info) and "wa.link/abc" in str(info)
    assert enrichment.phone("012-345 6789", "MY") == "+60123456789"
    assert enrichment.phone("9123 4567", "SG") == "+6591234567"
    assert "+60123456789" in str(enrichment.extract("012-345 6789", "MY"))
    a(k, dict(star=True, revision=1), 409, "PATCH")


def test_sequence(a):
    c = a("companies", dict(name="Sample"))
    k = "companies/" + c["id"] + "/contacts"
    p = a(k, dict(email="sales@sample.com", whatsapp_e164="+6591234567"))
    seq = a("sequences", dict(contact_id=p["id"]))
    assert len(seq) == 4 and seq[-1]["due"] - seq[0]["due"] == 9 * 86400
    path = "messages/" + seq[0]["id"] + "/approve"
    a(path, {}, 409)
    a("contacts/" + p["id"] + "/verify", {})
    assert a(path, {})["status"] == "simulated"
    a(path, {}, 409)
    assert "web.whatsapp.com" in str(a("messages"))


def test_credits(a):
    tid = a.login["tenant_id"]

    async def runner():
        async with Session.begin() as db:
            await bind(db, tid)
            await db.execute(update(Tenant).where(Tenant.id == tid).values(search=3))

        async def one():
            try:
                async with Session.begin() as db:
                    await bind(db, tid)
                    await debit(db, "search", "concurrency")
                return 1
            except HTTPException as e:
                assert e.status_code == 402
                return 0

        assert sum(await asyncio.gather(*(one() for _ in range(9)))) == 3
        async with Session.begin() as db:
            await bind(db, tid)
            assert (await db.get(Tenant, tid)).search == 0
            assert (
                len(
                    list(
                        await db.scalars(
                            query(db, Ledger).filter_by(provider="concurrency")
                        )
                    )
                )
                == 3
            )
            await db.execute(update(Tenant).where(Tenant.id == tid).values(search=3500))
        await engine.dispose()

    asyncio.run(runner())


def test_llm(a, monkeypatch):
    c = a("companies")[0]
    a("settings", dict(name="deepseek", value="tenant-secret"))
    old = a("me")["ai"]
    a("negotiate", dict(company_id=c["id"], context="Hello"))
    assert a("me")["ai"] == old
    assert "tenant-secret" not in str(a("settings"))
    monkeypatch.setattr(cfg, "offline", False)
    monkeypatch.setattr(cfg, "gemini_api_key", "key")

    async def mock(method, url, **kwargs):
        if "deepseek" in url:
            return {
                "usage": {"prompt_tokens": 12, "completion_tokens": 4},
                "choices": [{"message": {"content": "invalid {}"}}],
            }
        return dict(
            usageMetadata=dict(promptTokenCount=7, totalTokenCount=15),
            candidates=[
                dict(
                    content=dict(
                        parts=[
                            dict(
                                text=json.dumps(
                                    dict(
                                        summary="ok",
                                        reply="hello",
                                        intent="high",
                                        next_action="call",
                                    )
                                )
                            )
                        ]
                    )
                )
            ],
        )

    monkeypatch.setattr(llm, "api", mock)
    assert (
        a("negotiate", dict(company_id=c["id"], context="hi"))["model"]
        == "gemini-2.5-flash"
    )
    assert a("me")["ai"] == old - 1
    assert any(x["completion_tokens"] == 8 for x in a("ledger"))


def test_noise():
    x = enrichment.clean("<p>Sales</p><footer>new branch A</footer>")[0]
    y = enrichment.clean("<p>Sales</p><footer>new branch B</footer>")[0]
    assert not monitors.changes(x, y)
    assert monitors.changes(x, y + "\nNew branch Singapore")


def test_retry(a, monkeypatch):
    async def fail(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(monitors, "read", fail)

    async def run():
        async with Session.begin() as db:
            await bind(db, a.login["tenant_id"])
            db.info["org"] = await db.get(Tenant, db.info["tenant"])
            m = await add(db, Monitor, url="https://example.com")
            for d in [60, 120, 240]:
                await monitors.check(db, m, lambda: 150)
                assert m.next_run == 150 + d
            await monitors.check(db, m, lambda: 400)
            assert not m.active
        await engine.dispose()

    asyncio.run(run())


def test_migrate(tmp_path, a):
    path = tmp_path / "studio.sqlite3"
    data = dict(
        leads=[
            dict(
                id="a",
                name="Migrated",
                email="buyer@example.com",
                eventDate="2025-12-01",
                customField=[{"a": 0}],
            )
        ],
        quotes=[dict(lead="a", qty=500, price=10, unit=6)],
        events=[dict(lead="a", text="offer")],
        suppliers=[dict(name="Factory", product="Cards", unit=5)],
        budget=55,
    )
    with sqlite3.connect(path) as conn:
        conn.execute("create table workspaces(space text,body text)")
        conn.execute("insert into workspaces values('live',?)", (json.dumps(data),))
    assert (
        parse(
            json.dumps({"format": 1, "space": "live", "data": data}).encode(), ".json"
        )["live"]
        == read_source(path)["live"]
    )
    csv = parse("企业名称,国家,商务电话\nSample,新加坡,'+6591234567".encode(), ".csv")[
        "live"
    ]

    async def run():
        async with Session.begin() as db:
            await bind(db, a.login["tenant_id"])
            assert await migrate(db, read_source(path)["live"], "legacy") == 1
            assert await migrate(db, data, "legacy") == 0
            batch = await db.scalar(query(db, ImportBatch).filter_by(space="legacy"))
            assert await restore(db, batch.id) == data
            c = await db.scalar(query(db, Company).filter_by(name="Migrated"))
            assert (
                await db.scalar(query(db, Contact).filter_by(company_id=c.id))
            ).email == "buyer@example.com"
            q = await db.scalar(query(db, Quote).filter_by(company_id=c.id))
            assert (
                await db.scalar(query(db, Item).filter_by(quote_id=q.id))
            ).qty == 500
            assert await migrate(db, csv, "csv") == 1
        await engine.dispose()

    asyncio.run(run())
