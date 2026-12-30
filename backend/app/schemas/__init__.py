import re
from decimal import Decimal
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Money = Annotated[Decimal, Field(ge=0, le=100000000, decimal_places=6)]
Positive = Annotated[Decimal, Field(gt=0, le=100000000, decimal_places=8)]
Count = Annotated[int, Field(gt=0, le=10000000)]
Country = Literal["SG", "MY", "VN", "TH", "ID", "PH", "HK"]
Provider = Literal["google", "tavily", "serper", "searxng"]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        validate_default=True,
        str_strip_whitespace=True,
        str_max_length=50000,
        allow_inf_nan=False,
    )


class Login(Input):
    email: str = Field(min_length=4, max_length=255)
    password: str = Field(min_length=8, max_length=256)
    tenant_id: str = ""


class Invite(Login):
    role: Literal["admin", "procurement", "sales"]


class ChangeRole(Input):
    role: Literal["admin", "procurement", "sales"]


class Switch(Input):
    tenant_id: str


class ContactIn(Input):
    name: str = ""
    role: str = ""
    email: str = ""
    phone: str = ""
    whatsapp_e164: str = ""
    language: str = "en"

    @field_validator("email")
    @classmethod
    def email_valid(cls, v):
        if v and not re.fullmatch(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}", v):
            raise ValueError("邮箱格式不正确")
        return v


class Lead(ContactIn):
    name: str = Field(min_length=1, max_length=300)
    country_code: Country = "SG"
    website: str = ""
    city: str = ""
    industry: str = ""
    type: str = ""
    uen_or_ssm: str = ""
    tags: str = ""
    stores: int = Field(default=0, ge=0)
    signal: str = "待核实"
    fact: str = ""
    source: str = ""
    via: str = "手工录入"
    eventDate: str = ""
    product: str = ""

    @field_validator("website")
    @classmethod
    def website_ok(cls, v):
        if v and (
            urlsplit(v).scheme not in ("http", "https") or not urlsplit(v).hostname
        ):
            raise ValueError("无效网址")
        return v


class Edit(Input):
    revision: int
    stage: (
        Literal["待开发", "已联系", "已回复", "已询价", "已报价", "已成交", "已拒绝"]
        | None
    ) = None
    eventDate: str | None = None
    verified: bool | None = None
    star: bool | None = None
    fact: str | None = None
    due: str | None = None
    tags: str | None = None
    uen_or_ssm: str | None = None
    stores: int | None = Field(None, ge=0)


class TierIn(Input):
    qty: Count
    unit_cost: Positive


class Product(Input):
    name: str = Field(min_length=1, max_length=300)
    supplier: str = ""
    factory_source_url: str = ""
    image: str = ""
    material: str = ""
    moq: Count = 1
    unit_cost: Positive
    weight_kg: Positive
    length: Positive
    width: Positive
    height: Positive
    carton: Count
    inbound: Money = 0
    setup: Money = 0
    custom: Money = 0
    market: Money = 0
    note: str = ""
    tiers: list[TierIn] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def unique(self):
        if len({t.qty for t in self.tiers}) != len(self.tiers):
            raise ValueError("阶梯数量重复")
        if self.image and not self.image.startswith("https://"):
            raise ValueError("图片须使用 HTTPS")
        return self


class Line(Input):
    sku_id: str
    qty: Count
    price: Positive


class Order(Input):
    company_id: str
    items: list[Line] = Field(min_length=1, max_length=60)
    zone: Literal["SG", "MY_WEST", "MY_EAST", "VN", "TH", "ID", "PH", "HK"]
    mode: Literal["air", "sea", "road"] = "air"
    currency: Literal["CNY", "SGD", "MYR", "USD", "VND", "THB", "IDR", "PHP", "HKD"]
    fx: Positive
    cif: Positive | None = None
    cbd: bool = False
    tax_mode: Literal["auto", "sst", "inclusive"] = "auto"
    sst: Decimal | None = Field(None, ge=0, le=0.5)
    damage: Decimal = Field(Decimal(".01"), ge=0, le=0.20)
    fee: Decimal = Field(Decimal(".02"), ge=0, le=0.20)
    consolidation: Money = 0
    terms: str = Field("", max_length=1000)

    @model_validator(mode="after")
    def validate_order(self):
        if (
            self.currency != "CNY"
            and self.fx == 1
            or self.currency == "CNY"
            and self.fx != 1
        ):
            raise ValueError("请填写有效的人民币结汇价")
        if self.tax_mode == "sst" and self.sst is None:
            raise ValueError("须核定 SST")
        if self.zone == "SG" and self.tax_mode != "auto":
            raise ValueError("新加坡需计 GST")
        if len({l.sku_id for l in self.items}) != len(self.items):
            raise ValueError("请合并重复 SKU")
        return self


class Search(Input):
    query: str = Field(min_length=2, max_length=300)
    country: Country
    provider: Provider


class Watch(Input):
    url: str = ""
    keyword: str = ""
    provider: Provider = "serper"
    hours: int = Field(24, ge=1, le=720)

    @model_validator(mode="after")
    def target(self):
        if bool(self.keyword) == bool(self.url):
            raise ValueError("请选择一种监测对象")
        return self


class Draft(Input):
    company_id: str
    context: str = Field(min_length=1, max_length=8000)
    language: str = "English"
    provider: Literal["deepseek", "gemini"] = "deepseek"


class Advice(Input):
    summary: str
    intent: Literal["high", "medium", "low"]
    reply: str = Field(min_length=1)
    next_action: str


class Sequence(Input):
    contact_id: str
    quote_id: str = ""
    draft: str = Field("", max_length=5000)


class EditMessage(Input):
    draft: str = Field(min_length=1, max_length=5000)


class Reading(Input):
    visit_id: str
    seconds: int = Field(ge=0, le=86400)


class Setting(Input):
    name: Literal["deepseek", "gemini", "feishu", "wecom", "telegram", "smtp"]
    value: str = Field(max_length=2048)


class Brand(Input):
    brand: str = Field(min_length=1, max_length=100)
    logo: str = ""


class Checkout(Input):
    plan: Literal["Solo", "Pro", "Team"]
