import asyncio
import json
import re
import smtplib
import ssl
from email.message import EmailMessage
from html import escape
from urllib.parse import urlencode, urlsplit

from app.core.auth import secret
from app.core.config import settings as cfg
from app.core.db import add
from app.models import Alert
from app.services.security import api, fetch


def link(number, text):
    return "https://web.whatsapp.com/send?" + urlencode(
        {"phone": number.lstrip("+"), "text": text}
    )


async def push(db, text):
    await add(db, Alert, text=text)
    if cfg.offline or db.info["org"].demo:
        return
    for name in ("feishu", "wecom", "telegram"):
        value = await secret(db, name)
        if not value:
            continue
        try:
            if name == "telegram":
                bot, chat = value.rsplit("|", 1)
                result = await api(
                    "POST",
                    f"https://api.telegram.org/bot{bot}/sendMessage",
                    json={"chat_id": chat, "text": text},
                )
                if not result.get("ok"):
                    raise ValueError("telegram")
            else:
                if urlsplit(value).hostname != (
                    "open.feishu.cn" if name == "feishu" else "qyapi.weixin.qq.com"
                ):
                    raise ValueError("Webhook host")
                body = (
                    {"msg_type": "text", "content": {"text": text}}
                    if name == "feishu"
                    else {"msgtype": "text", "text": {"content": text}}
                )
                result = json.loads(await fetch(value, method="POST", payload=body))
                if result.get("code", result.get("errcode", 0)) != 0:
                    raise ValueError(name)
        except Exception:
            await add(db, Alert, text=name + " 通知失败，请检查配置")


async def send(db, msg, contact):
    if cfg.offline or db.info["org"].demo:
        return "simulated"

    message = EmailMessage()
    message["Subject"] = "Custom samples & quotation"
    message["To"] = contact.email
    message["From"] = cfg.smtp_sender
    message.set_content(msg.draft)
    pixel = cfg.public_url + "/t/" + msg.token
    html = escape(msg.draft).replace("\n", "<br>")
    html = re.sub(
        re.escape(cfg.public_url) + r"/q/[\w-]+",
        lambda m: '<a style="display:block;padding:16px;background:#086859;color:white" href="'
        + m[0]
        + '">View quotation · Proforma Invoice</a>',
        html,
    )
    message.add_alternative(
        "<p>" + html + f'</p><img width="1" height="1" alt="" src="{escape(pixel)}">',
        subtype="html",
    )
    creds = await secret(db, "smtp")
    user, password = (
        creds.split("|", 1) if creds else (cfg.smtp_user, cfg.smtp_password)
    )
    if not cfg.smtp_host or not user or not password:
        raise ValueError("未配置 SMTP")
    if creds:
        message.replace_header("From", user)

    def deliver():
        context = ssl.create_default_context()
        with (
            smtplib.SMTP_SSL(cfg.smtp_host, 465, timeout=15, context=context)
            if cfg.smtp_port == 465
            else smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=15)
        ) as smtp:
            if cfg.smtp_port != 465:
                smtp.starttls(context=context)
            smtp.login(user, password)
            smtp.send_message(message)

    await asyncio.to_thread(deliver)
    return "sent"
