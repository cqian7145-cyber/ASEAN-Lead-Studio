import asyncio
import re
import smtplib
from urllib.parse import urljoin, urlsplit

import dns.asyncresolver
import dns.exception
import dns.resolver
from bs4 import BeautifulSoup

from app.core.config import settings as cfg
from app.core.db import add, query
from app.models import Contact, Snapshot
from app.services.security import api, checked, fetch, resolve

try:
    import phonenumbers as pn
except ImportError:
    if not cfg.offline:
        raise
    pn = None


def phone(value, region):
    raw = re.sub(r"[^\d+]", "", value)
    if not raw:
        return ""
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    if raw.startswith(("60", "65")) and len(raw) >= 10:
        raw = "+" + raw
    if pn:
        try:
            num = pn.parse(raw, region)
            if pn.is_valid_number(num):
                return pn.format_number(num, pn.PhoneNumberFormat.E164)
        except pn.NumberParseException:
            return ""
        return ""
    # Minimal SG/MY rules for disconnected installations lacking libphonenumber metadata.
    if raw.startswith("0") and region == "MY":
        raw = "+60" + raw[1:]
    if len(raw) == 8 and region == "SG":
        raw = "+65" + raw
    return (
        raw
        if re.fullmatch(r"\+65[3689]\d{7}|\+60(?:1\d{8,9}|[3-9]\d{7,8})", raw)
        else ""
    )


def extract(text, region):
    emails = sorted(set(re.findall(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}", text.lower())))
    out = []
    for mail in emails:

        out.append(
            dict(
                email=mail,
                role="Public mailbox",
                confidence=0.7,
            )
        )
    numbers = {}
    if pn and region not in ("SG","MY"):
        for match in pn.PhoneNumberMatcher(text,region):
            numbers[pn.format_number(match.number,pn.PhoneNumberFormat.E164)]=False
    for m in re.finditer(
        r"(?:wa\.me/|wa\.link/|api\.whatsapp\.com/\S*?phone=)(\+?\d{8,15})", text, re.I
    ):
        if n := phone(m[1], region):
            numbers[n] = True
    for m in re.finditer(
        r"(?<![\w-])(?:(?:\+?60[ -]?|0)(?:1\d[ -]?\d{3,4}[ -]?\d{4}|[3-9][ -]?\d{3,4}[ -]?\d{4})|(?:\+?65[ -]?)?[3689]\d{3}[ -]?\d{4})(?!\d)",
        text,
    ):
        if n := phone(m[0], region):
            numbers.setdefault(n, False)
    for n, wa in numbers.items():
        out.append(
            dict(
                phone=n,
                whatsapp_e164=n if wa else "",
                role="WhatsApp" if wa else "Office",
                confidence=0.95 if wa else 0.75,
            )
        )
    for code in sorted(set(re.findall(r"wa\.link/([a-zA-Z0-9_-]+)", text))):
        if not code.isdigit():
            out.append(
                dict(wa_link="https://wa.link/" + code, role="WhatsApp", confidence=0.8)
            )
    return out


def clean(html):
    soup = BeautifulSoup(html, "html.parser")
    links = [a.get("href", "") for a in soup.select("a[href]")]
    for el in soup.select(
        "nav,footer,script,style,aside,header,noscript,form,iframe,.ads,.cookie,[hidden],[role=contentinfo]"
    ):
        el.decompose()
    lines = [" ".join(x.split()) for x in soup.get_text("\n").splitlines()]
    return "\n".join(
        dict.fromkeys(
            x
            for x in lines
            if x
            and not re.search(r"copyright|©|csrf|last updated|cookie policy", x, re.I)
        )
    ), links


async def read(url, domain="", offline=False):
    if offline or cfg.offline:
        if not cfg.test_providers:raise ValueError("离线模式无法核实网站或邮箱")
        return (
            '<main>New branch in Singapore<p>buyer@studio.example</p><a href="/contact">Contact</a></main>'
            if not url.endswith("/contact")
            else "hello@studio.example +65 9123 4567"
        )
    if cfg.reader == "direct":
        return await fetch(url, domain)
    await checked(url)
    if cfg.reader == "firecrawl":
        if not cfg.firecrawl_api_key:
            raise ValueError("未配置 Firecrawl")
        data = await api(
            "POST",
            "https://api.firecrawl.dev/v2/scrape",
            headers={"Authorization": "Bearer " + cfg.firecrawl_api_key},
            json={"url": url, "formats": ["html"], "onlyMainContent": True},
        )
        return data["data"]["html"]
    data = await api(
        "GET",
        "https://r.jina.ai/" + url,
        headers={
            "Accept": "application/json",
            **(
                {"Authorization": "Bearer " + cfg.jina_api_key}
                if cfg.jina_api_key
                else {}
            ),
        },
    )
    return data["data"]["content"]


async def verify_mail(mail, offline=False):
    if not re.fullmatch(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}", mail):
        return "invalid"
    if offline or cfg.offline:
        if not cfg.test_providers:raise ValueError("离线模式无法核实网站或邮箱")
        return (
            "invalid"
            if mail.startswith("invalid")
            else "risky"
            if mail.startswith("risk")
            else "deliverable"
        )
    try:
        mx = sorted(
            await dns.asyncresolver.resolve(mail.split("@")[1], "MX", lifetime=5),
            key=lambda m: m.preference,
        )
        if not mx or str(mx[0].exchange) == ".":
            return "invalid"
        if cfg.reacher_url:
            result = await api(
                "POST",
                cfg.reacher_url.rstrip("/") + "/v0/check_email",
                headers={"x-reacher-secret": cfg.reacher_key},
                json={"to_email": mail},
            )
            return {"safe": "deliverable", "invalid": "invalid"}.get(
                result.get("is_reachable"), "risky"
            )
        if cfg.smtp_probe and cfg.smtp_sender:
            ip = (await resolve(str(mx[0].exchange), 25))[0]

            def probe():
                with smtplib.SMTP(ip, 25, timeout=7) as s:
                    s.ehlo()
                    if s.mail(cfg.smtp_sender)[0] != 250:
                        return "risky"
                    code = s.rcpt(mail)[0]
                    return (
                        "deliverable"
                        if code in (250, 251)
                        else "invalid"
                        if code == 550
                        else "risky"
                    )

            return await asyncio.to_thread(probe)
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return "invalid"
    except (OSError, dns.exception.DNSException):
        return "risky"
    return "risky"


def domain(url):
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    return host.encode("idna").decode() if host else ""


async def save_contacts(db, c, rows, verify=False):
    existing = (await db.scalars(query(db, Contact).filter_by(company_id=c.id))).all()
    keys = {x.email or x.phone or x.wa_link: x for x in existing}
    for row in rows:
        key = row.get("email") or row.get("phone") or row.get("wa_link")
        contact = keys.get(key)
        if not contact:
            contact = await add(db, Contact, company_id=c.id, **row)
            keys[key] = contact
        elif row.get("whatsapp_e164"):
            contact.whatsapp_e164 = row["whatsapp_e164"]
        if verify and contact.email and contact.verify_status == "unknown":
            contact.verify_status = await verify_mail(
                contact.email, db.info["org"].demo
            )


async def enrich(db, c):
    host = domain(c.website)
    if not host:
        raise ValueError("请先填写官网")
    root = "https://" + urlsplit(c.website).netloc + "/"
    urls = [root]
    paths = ["contact", "about", "wholesale", "outlets"]
    pages = 0
    for url in urls:
        if pages >= 4:
            break
        try:
            html = await read(url, host, db.info["org"].demo)
        except Exception:
            if url == root:
                raise
            continue
        text, links = clean(html)
        if url == root:
            for link in links:
                u = urljoin(root, link).split("#")[0]
                if (
                    u.startswith("https://")
                    and domain(u) == host
                    and any(k in urlsplit(u).path.lower() for k in paths)
                    and u not in urls
                ):
                    urls.append(u)
            for path in paths:
                if root + path not in urls:
                    urls.append(root + path)
            del urls[4:]
        await add(db, Snapshot, company_id=c.id, url=url, body=text)
        detail = BeautifulSoup(html, "html.parser")
        for tag in detail.select("script,style"):
            tag.decompose()
        contacts = extract(
            detail.get_text("\n") + "\n" + "\n".join(links), c.country_code
        )
        await save_contacts(db, c, contacts, True)
        if re.search("new (branch|outlet)|新店|开业|tender", text, re.I):
            c.signal = "扩张 / 采购"
        pages += 1
    c.revision += 1
    return pages
