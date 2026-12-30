from decimal import ROUND_CEILING, ROUND_HALF_UP
from decimal import Decimal as D
from math import ceil

from app.core.config import settings


def pack(currency, channel, route, compliance, payment, tax, template, zones, modes):
    return dict(
        currency=currency,
        channel=channel,
        route=route,
        compliance=compliance,
        payment=payment,
        tax=tax,
        template=template,
        zones=zones,
        modes=modes,
    )


PACKS = {
    "HK": pack("HKD","WhatsApp","深港陆运专线","商业登记 / 进口管制核查","FPS", None,"您好，可以发一份产品目录给贵司吗？",["HK"],["road","air"]),
    "SG": pack(
        "SGD",
        "WhatsApp",
        "新加坡专线 · CBD 附加费",
        "ACRA UEN / HSA / Halal",
        "PayNow",
        0.09,
        "Hello, may I send a sample kit?",
        ["SG"],
        ["air", "sea"],
    ),
    "MY": pack(
        "MYR",
        "WhatsApp",
        "西马及东马分区",
        "SSM / NPRA / JAKIM Halal",
        "DuitNow",
        0.10,
        "Salam, boleh saya kongsikan sampel?",
        ["MY_WEST", "MY_EAST"],
        ["air", "sea"],
    ),
    "VN": pack(
        "VND",
        "Zalo",
        "凭祥 / 东兴陆运",
        "进口许可 / 越文标签",
        "Bank transfer",
        None,
        "Xin chào, tôi có thể gửi bộ mẫu để anh/chị tham khảo không?",
        ["VN"],
        ["road"],
    ),
    "TH": pack(
        "THB",
        "LINE OA",
        "中泰陆海专线",
        "Thai FDA / TISI",
        "Bank transfer",
        None,
        "สวัสดีค่ะ ขอส่งตัวอย่างสินค้าให้พิจารณาได้ไหมคะ",
        ["TH"],
        ["road", "sea"],
    ),
    "ID": pack(
        "IDR",
        "WhatsApp",
        "海运 · 红灯期附加费需确认",
        "SNI / BPOM / 进口配额预警",
        "Bank transfer",
        None,
        "Halo, boleh saya kirim contoh produk?",
        ["ID"],
        ["sea"],
    ),
    "PH": pack(
        "PHP",
        "Viber / Messenger",
        "马尼拉海空运",
        "进口许可证核查",
        "Bank transfer",
        None,
        "May I share a sample kit?",
        ["PH"],
        ["air", "sea"],
    ),
}


def zone(country, city):
    if country != "MY":
        return country
    return (
        "MY_EAST"
        if any(
            x in city.lower()
            for x in (
                "古晋",
                "亚庇",
                "沙巴",
                "砂拉越",
                "沙捞越",
                "kuching",
                "kota kinabalu",
                "sabah",
                "sarawak",
                "miri",
                "美里",
                "山打根",
                "斗湖",
            )
        )
        else "MY_WEST"
    )


def rate(kg, cbm, delivery, clearance=0, cbd=0):
    return dict(
        kg=kg,
        cbm=cbm,
        delivery=delivery,
        clearance=clearance,
        cbd=cbd,
        min_cbm=0.5,
        inclusive_multiplier=1.25,
    )


RATES = {
    "HK":rate(8,360,60),
    "SG": rate(22, 820, 122, 150, 85),
    "MY_WEST": rate(16, 590, 80, 90),
    "MY_EAST": rate(34, 1250, 170, 110),
    "VN": rate(9, 520, 70),
    "TH": rate(13, 710, 95),
    "ID": rate(30, 1380, 180),
    "PH": rate(21, 950, 130),
}


def cash(x):
    return D(x).quantize(D(".01"), rounding=ROUND_HALF_UP)


def unit(sku, tiers, qty):
    return max(
        (t for t in tiers if t.qty <= max(qty, sku.moq)),
        key=lambda t: t.qty,
        default=sku,
    ).unit_cost


def calculate(order, products):
    pack = PACKS[order.zone[:2]]
    if order.mode not in pack["modes"]:
        raise ValueError("不支持该运输方式")
    rates = {
        k: D(str(v))
        for k, v in (RATES[order.zone] | settings.rates.get(order.zone, {})).items()
    }
    volume = actual = total = D(0)
    procurement = D(order.consolidation)
    for line in order.items:
        s, tiers = products[line.sku_id]
        if min(s.weight_kg, s.length, s.width, s.height, s.carton) <= 0:
            raise ValueError(s.name + " 缺少重量或箱规，请先补全")
        actual += s.weight_kg * line.qty
        volume += ceil(line.qty / s.carton) * s.length * s.width * s.height / D(1000000)
        total += line.qty * line.price
        procurement += (
            max(s.moq, line.qty) * (unit(s, tiers, line.qty) + s.custom)
            + s.inbound
            + s.setup
        )
    volumetric = volume * D("166.67")
    air = max(actual, volumetric)
    sea = max(rates["min_cbm"], volume, actual / 500)
    base = sea * rates["cbm"] if order.mode == "sea" else ceil(air) * rates["kg"]
    inclusive = order.tax_mode == "inclusive"
    freight = cash(
        base * (rates["inclusive_multiplier"] if inclusive else 1)
        + rates["delivery"]
        + rates["cbd"] * order.cbd
    )
    revenue = cash(total * order.fx)
    rate = D(0) if inclusive else order.sst if order.tax_mode == "sst" else pack["tax"]
    if rate is None:
        raise ValueError("预置市场须明确税率或选择包税渠道")
    rate = D(str(rate))
    clearance = D(0) if inclusive else rates["clearance"]
    tax = cash((order.cif or revenue) * rate)
    losses = cash(revenue * (order.damage + order.fee))
    fixed = cash(procurement) + freight + clearance
    profit = cash(revenue - fixed - tax - losses)
    floor = (
        (fixed + (tax if order.cif else 0))
        / (1 - order.damage - order.fee - (0 if order.cif else rate))
        / order.fx
    ).quantize(D(".01"), rounding=ROUND_CEILING)
    return dict(
        total=cash(total),
        actual=actual,
        volume=volume,
        volumetric=volumetric,
        air=air,
        sea=sea,
        freight=freight,
        procurement=cash(procurement),
        revenue=revenue,
        tax=tax,
        clearance=clearance,
        losses=losses,
        profit=profit,
        floor_price=floor,
        health="亏损"
        if profit < 0
        else "达标"
        if profit >= revenue * D(".2")
        else "偏低",
    )
