import io
import secrets
from datetime import date
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import HTMLResponse
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen.canvas import Canvas
from sqlalchemy import delete, select, update

from app.core.auth import allow, current
from app.core.config import settings as cfg
from app.core.db import add, bind, fields, get, query, session
from app.models import (
    SKU,
    Company,
    Contact,
    Handle,
    Item,
    Quote,
    Tenant,
    Tier,
    Visit,
    now,
    uid,
)
from app.schemas import Order, Reading
from app.services.outreach import link, push
from app.services.pricing import PACKS, calculate, unit
from app.services.security import fetch

router = APIRouter()
public = APIRouter()


def visible(data, role):
    if role == "sales":
        return {
            k: ("" if isinstance(v, str) and "1688.com" in v.lower() else v)
            for k, v in data.items()
            if k
            not in {
                "procurement",
                "profit",
                "paid",
                "unit_cost",
                "factory_source_url",
                "inbound",
                "custom",
                "setup",
                "supplier",
                "tiers",
                "note",
            }
        }
    return data


async def price(db, order):
    c = await get(db, Company, order.company_id)
    if c.country_code != order.zone[:2]:
        raise ValueError("配送区域与客户国家不符")
    products = {}
    for l in order.items:
        s = await get(db, SKU, l.sku_id)
        products[s.id] = (
            s,
            (await db.scalars(query(db, Tier).filter_by(sku_id=s.id))).all(),
        )
    return c, products, calculate(order, products)


@router.post("/quotes/preview")
async def preview(order: Order, db=Depends(current)):
    _, products, result = await price(db, order)
    role = db.info["role"]
    tiers = []
    for qty in (100, 500, 1000):
        lines = [l.model_copy(update={"qty": qty}) for l in order.items]
        calc = calculate(
            order.model_copy(update={"items": lines, "cif": None}), products
        )
        tiers.append({"qty": qty, **visible(calc, role)})
    return {**visible(result, role), "comparison": tiers}


@router.post("/quotes")
async def create(order: Order, db=Depends(current)):
    allow(db, "admin", "owner", "sales")
    c, products, result = await price(db, order)
    if db.info["role"] == "sales" and result["profit"] < 0:
        raise HTTPException(403, "低于保本价，需管理员审批")
    org = db.info["org"]
    cap = secrets.token_urlsafe(24)
    q = await add(
        db,
        Quote,
        company_id=c.id,
        buyer=c.name,
        brand=org.brand,
        logo=org.logo,
        number="PI-" + uid()[:10].upper(),
        date=date.today().isoformat(),
        zone=order.zone,
        mode=order.mode,
        currency=order.currency,
        fx=order.fx,
        terms=order.terms or PACKS[c.country_code]["payment"],
        share_token=cap,
        **result,
    )
    db.add(Handle(token=cap, tenant_id=org.id, kind="quote", target=q.id))
    for l in order.items:
        s, t = products[l.sku_id]
        await add(
            db,
            Item,
            quote_id=q.id,
            name=s.name,
            image=s.image if "1688.com" not in s.image.lower() else "",
            material=s.material,
            unit_cost=unit(s, t, l.qty),
            **l.model_dump(),
        )
    from app.pipeline.models import Deal
    deal=await db.scalar(query(db,Deal).filter_by(company_id=c.id))
    if not deal or (deal.origin!='twenty' and deal.stage not in ('won','lost','negotiation')):
        c.stage = '已报价'
        if deal:deal.stage="quoted"
    c.revision += 1
    return visible(fields(q), db.info["role"])


@router.get("/quotes")
async def quotes(db=Depends(current)):
    rows = await db.scalars(query(db, Quote).order_by(Quote.created_at.desc()))
    return [visible(fields(q), db.info["role"]) for q in rows]


@router.get("/quotes/{key}")
async def detail(key: str, db=Depends(current)):
    q = await get(db, Quote, key)
    items = await db.scalars(query(db, Item).filter_by(quote_id=q.id))
    role = db.info["role"]
    return {
        **visible(fields(q), role),
        "items": [visible(fields(i), role) for i in items],
    }


@router.delete("/quotes/{key}/share")
async def revoke(key: str, db=Depends(current)):
    allow(db, "owner", "admin", "sales")
    q = await get(db, Quote, key)
    await db.execute(
        delete(Handle).filter_by(tenant_id=q.tenant_id, token=q.share_token)
    )
    q.share_token = ""
    return {"revoked": True}


async def capability(db, token, kind):
    h = await db.scalar(select(Handle).filter_by(token=token, kind=kind))
    if not h:
        raise HTTPException(404, "链接失效")
    await bind(db, h.tenant_id)
    db.info["org"] = await db.get(Tenant, h.tenant_id)
    return h.target


async def shared(db, token):
    q = await get(db, Quote, await capability(db, token, "quote"))
    rows = list(await db.scalars(query(db, Item).filter_by(quote_id=q.id)))
    return q, rows


def img(url):
    return (
        '<img alt="" width="54" src="' + escape(url) + '">'
        if url.startswith("https://")
        else ""
    )


@public.get("/q/{token}", response_class=HTMLResponse)
async def page(token: str, db=Depends(session)):
    q, rows = await shared(db, token)
    visit = await add(db, Visit, quote_id=q.id)
    await db.execute(
        update(Quote)
        .where(Quote.id == q.id, Quote.tenant_id == q.tenant_id, Quote.first_read == 0)
        .values(first_read=now())
    )
    q.last_read = now()
    html = "".join(
        f"<tr><td>{img(i.image)} {escape(i.name)}<br><small>{escape(i.material)}</small></td><td>{i.qty}</td><td>{i.price:,.2f}</td><td>{i.qty * i.price:,.2f}</td></tr>"
        for i in rows
    )
    return f"""<!doctype html><meta name="viewport" content="width=device-width"><meta name="referrer" content="no-referrer">
 <title>{q.number} · Proforma Invoice</title><style>body{{font:16px/1.6 system-ui;color:#132f37;max-width:850px;margin:6vh auto;padding:3vw;border-top:8px solid #00856e}}header{{display:flex;justify-content:space-between}}th,td{{padding:14px 6px;text-align:right;border-bottom:1px solid #cbdad8}}td:first-child,th:first-child{{text-align:left}}table{{width:100%}}h2{{text-align:right}}@media print{{nav{{display:none}}}}</style>
 <header><b>{img(q.logo)} {escape(q.brand)}</b>{q.date} · {q.number}</header>
 <h1>Proforma Invoice</h1><p>Bill to · {escape(q.buyer)}</p>
 <table><tr><th>Item</th><th>Qty</th><th>Unit</th><th>Amount</th></tr>{html}</table>
 <h2>Total {q.currency} {q.total:,.2f}</h2><p>DDP · {q.zone} / {q.mode}<br>{escape(q.terms)}</p>
 <nav><button onclick="print()">Print</button> <a href="/q/{token}/pdf">Download PDF</a><p>Visible reading time is shared with the seller.</p></nav>
 <script>let elapsed=0,prev=performance.now();function ping(){{navigator.sendBeacon(location.pathname+'/read',new Blob([JSON.stringify({{visit_id:'{visit.id}',seconds:Math.floor(elapsed/1000)}})],{{type:'application/json'}}))}}
 function tick(){{const t=performance.now();if(!document.hidden)elapsed+=Math.min(1500,t-prev);prev=t}}
 setInterval(tick,500);setInterval(()=>{{if(!document.hidden)ping()}},5000);document.addEventListener('visibilitychange',ping);addEventListener('pagehide',ping)</script>"""


@public.post("/q/{token}/read")
async def receipt(token: str, data: Reading, db=Depends(session)):
    q = await get(db, Quote, await capability(db, token, "quote"))
    v = await db.scalar(
        query(db, Visit).filter_by(quote_id=q.id, id=data.visit_id).with_for_update()
    )
    if not v:
        raise HTTPException(404)
    before = v.seconds
    if data.seconds > before:
        updated = await db.execute(
            update(Visit)
            .where(
                Visit.id == v.id,
                Visit.tenant_id == q.tenant_id,
                Visit.seconds == before,
            )
            .values(seconds=data.seconds)
        )
        if updated.rowcount:
            await db.execute(
                update(Quote)
                .where(Quote.id == q.id, Quote.tenant_id == q.tenant_id)
                .values(seconds=Quote.seconds + data.seconds - before, last_read=now())
            )
            if before < 15 <= data.seconds and not v.notified:
                v.notified = True
                contact = await db.scalar(
                    query(db, Contact)
                    .filter_by(company_id=q.company_id)
                    .where(Contact.whatsapp_e164 != "")
                )
                await push(
                    db,
                    f"{q.buyer} 已阅读 {q.number} {data.seconds} 秒 "
                    + (
                        link(contact.whatsapp_e164, "Any questions on our quotation?")
                        if contact
                        else ""
                    ),
                )
    return {"ok": True}


pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


async def draw_image(pdf, url, x, y):
    if cfg.offline or not url.startswith("https://"):
        return
    try:
        data = await fetch(url, binary=True)
        with Image.open(io.BytesIO(data)) as pic:
            if pic.width * pic.height > 8000000:
                return
            pic.thumbnail((240, 240))
            pdf.drawImage(
                ImageReader(pic.convert("RGB")), x, y, 40, 40, preserveAspectRatio=True
            )
    except Exception:
        return


@public.get("/q/{token}/pdf")
async def pdf(token: str, db=Depends(session)):
    q, rows = await shared(db, token)
    stream = io.BytesIO()
    p = Canvas(stream, pagesize=(595, 842))
    p.setTitle(q.number)

    def line(x, y, s, size=11):
        p.setFont("STSong-Light", size)
        p.drawString(x, y, str(s))

    def heading():
        p.setFillColorRGB(0.03, 0.32, 0.29)
        p.rect(0, 825, 595, 17, fill=1, stroke=0)
        line(85, 775, q.brand[:35], 17)
        line(390, 775, q.number)
        line(38, 726, "PROFORMA INVOICE", 23)
        line(38, 694, q.buyer[:45], 13)
        line(447, 694, q.date)
        line(38, 656, "Description")
        line(316, 656, "Qty")
        line(380, 656, "Unit")
        line(473, 656, "Amount")
        p.line(38, 650, 555, 650)

    heading()
    if not db.info["org"].demo:
        await draw_image(p, q.logo, 35, 759)
    y = 610
    for i in rows:
        if y < 145:
            p.showPage()
            heading()
            y = 610
        if not db.info["org"].demo:
            await draw_image(p, i.image, 36, y - 14)
        line(87, y, i.name[:20])
        line(87, y - 16, i.material[:30], 9)
        line(316, y, i.qty)
        line(380, y, f"{i.price:,.2f}")
        line(473, y, f"{i.qty * i.price:,.2f}")
        y -= 56
    line(300, y, f"Total     {q.currency}   {q.total:,.2f}", 16)
    line(38, y, f"DDP   {q.zone}    {q.mode}")
    for index in range(0, len(q.terms), 45):
        y -= 18
        if y < 35:
            p.showPage()
            y = 780
        line(38, y, q.terms[index : index + 45])
    p.save()
    return Response(
        stream.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{q.number}.pdf"'},
    )
