from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase


def uid():
    return uuid4().hex


def now():
    return int(datetime.now(timezone.utc).timestamp())


def month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def txt(default=""):
    return Column(Text, nullable=False, default=default)


def num(default=0):
    return Column(Numeric(22, 8), nullable=False, default=default)


def integer(default=0):
    return Column(Integer, nullable=False, default=default)


def flag(default=False):
    return Column(Boolean, nullable=False, default=default)


def ref(tab, optional=False):
    return Column(
        String(32),
        ForeignKey(tab + ".id", ondelete="CASCADE"),
        nullable=optional,
        index=True,
    )


class Base(DeclarativeBase):
    id = Column(String(32), primary_key=True, default=uid)
    created_at = Column(BigInteger, default=now, nullable=False)


class Tenant(Base):
    __tablename__ = "tenants"
    name = txt()
    brand = txt("ASEAN Lead Studio")
    logo = txt()
    plan = txt()
    period = txt(month)
    search = integer()
    enrich = integer()
    ai = integer()
    demo = flag()
    budget = num()
    customer = txt()
    __table_args__ = (CheckConstraint("search>=0 and enrich>=0 and ai>=0"),)


class Account(Base):
    __tablename__ = "accounts"
    email = Column(String(255), unique=True, nullable=False)
    password_hash = txt()


class Member(Base):
    __tablename__ = "members"
    tenant_id = ref("tenants")
    account_id = ref("accounts")
    role = txt()
    __table_args__ = (UniqueConstraint("tenant_id", "account_id"),)


class Handle(Base):
    """Public capability to tenant lookup, contains no business data."""

    __tablename__ = "handles"
    token = Column(String(96), unique=True, nullable=False)
    tenant_id = ref("tenants")
    kind = txt()
    target = txt()


class Owned:
    tenant_id = ref("tenants")


class Secret(Owned, Base):
    __tablename__ = "secrets"
    name = txt()
    ciphertext = txt()
    __table_args__ = (UniqueConstraint("tenant_id", "name"),)


class Ledger(Owned, Base):
    __tablename__ = "credit_ledgers"
    kind = txt()
    delta = integer()
    balance = integer()
    provider = txt()
    prompt_tokens = integer()
    completion_tokens = integer()
    cost_usd = num()
    status = txt("ok")


class Company(Owned, Base):
    __tablename__ = "companies"
    name = txt()
    domain = Column(String(255))
    country_code = txt()
    shipping_zone = txt()
    city = txt()
    industry = txt()
    type = txt()
    uen_or_ssm = txt()
    tags = txt()
    stores = integer()
    website = txt()
    form = txt()
    signal = txt("待核实")
    eventDate = txt()
    fact = txt()
    source = txt()
    via = txt()
    product = txt()
    due = txt()
    stage = txt("待开发")
    verified = flag()
    star = flag()
    created = txt()
    revision = integer(1)
    __table_args__ = (UniqueConstraint("tenant_id", "domain"),)


class Contact(Owned, Base):
    __tablename__ = "contacts"
    company_id = ref("companies")
    name = txt()
    role = txt()
    email = txt()
    phone = txt()
    whatsapp_e164 = txt()
    wa_link = txt()
    language = txt("en")
    verify_status = txt("unknown")
    confidence = num()


class Snapshot(Owned, Base):
    __tablename__ = "snapshots"
    company_id = ref("companies")
    url = txt()
    body = txt()


class Event(Owned, Base):
    __tablename__ = "events"
    company_id = ref("companies", True)
    date = txt()
    stage = txt()
    text = txt()
    template = txt()
    product = txt()
    reason = txt()


class SKU(Owned, Base):
    __tablename__ = "sourcing_skus"
    name = txt()
    supplier = txt()
    material = txt()
    image = txt()
    unit_cost = num()
    factory_source_url = txt()
    moq = integer(1)
    weight_kg = num()
    length = num()
    width = num()
    height = num()
    carton = integer(1)
    inbound = num()
    custom = num()
    setup = num()
    market = num()
    days = integer()
    note = txt()


class Tier(Owned, Base):
    __tablename__ = "price_tiers"
    sku_id = ref("sourcing_skus")
    qty = integer()
    unit_cost = num()
    __table_args__ = (UniqueConstraint("sku_id", "qty"),)


class Quote(Owned, Base):
    __tablename__ = "quotes"
    company_id = ref("companies", True)
    buyer = txt()
    brand = txt()
    logo = txt()
    number = txt()
    date = txt()
    zone = txt()
    mode = txt()
    currency = txt()
    fx = num()
    terms = txt()
    status = txt("已报价")
    total = num()
    revenue = num()
    actual = num()
    volume = num()
    volumetric = num()
    air = num()
    sea = num()
    freight = num()
    procurement = num()
    tax = num()
    clearance = num()
    losses = num()
    profit = num()
    floor_price = num()
    health = txt()
    received = num()
    paid = num()
    share_token = txt()
    first_read = integer()
    last_read = integer()
    seconds = integer()


class Item(Owned, Base):
    __tablename__ = "quote_items"
    quote_id = ref("quotes")
    sku_id = ref("sourcing_skus", True)
    name = txt()
    image = txt()
    material = txt()
    qty = integer()
    price = num()
    unit_cost = num()


class Visit(Owned, Base):
    __tablename__ = "visits"
    quote_id = ref("quotes")
    seconds = integer()
    notified = flag()


class Message(Owned, Base):
    __tablename__ = "messages"
    company_id = ref("companies")
    contact_id = ref("contacts")
    channel = txt()
    draft = txt()
    due = integer()
    step = integer()
    status = txt("pending")
    opened = integer()
    token = txt()


class Monitor(Owned, Base):
    __tablename__ = "monitors"
    url = txt()
    keyword = txt()
    provider = txt()
    hours = integer(24)
    active = flag(True)
    next_run = integer(now)
    last = integer()
    status = txt("待检查")
    previous = txt()
    digest = txt()
    attempts = integer()


class Alert(Owned, Base):
    __tablename__ = "alerts"
    monitor_id = ref("monitors", True)
    text = txt()


class ImportBatch(Owned, Base):
    __tablename__ = "import_batches"
    digest = txt()
    space = txt()
    __table_args__ = (UniqueConstraint("tenant_id", "digest"),)


class Original(Owned, Base):
    """Lossless extensions and original field types, never exposed through CRM views."""

    __tablename__ = "original_fields"
    batch_id = ref("import_batches")
    path = txt()
    value = txt()


class BillingEvent(Base):
    __tablename__ = "billing_events"
    external_id = Column(String(255), nullable=False, unique=True)
    tenant_id = ref("tenants")
