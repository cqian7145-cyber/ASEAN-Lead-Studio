import asyncio
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import httpx


def public_ip(value):
    ip = ipaddress.ip_address(value)
    if isinstance(ip, ipaddress.IPv6Address):
        ip = ip.ipv4_mapped or ip
    if (
        not ip.is_global
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
        or getattr(ip, "is_site_local", False)
    ):
        raise ValueError("禁止访问内部网络")
    return str(ip)


async def resolve(host, port=443):
    answers = await asyncio.get_running_loop().getaddrinfo(
        host, port, type=socket.SOCK_STREAM
    )
    if not answers:
        raise ValueError("DNS 无记录")
    return [public_ip(row[4][0]) for row in answers]


async def checked(url):
    u = httpx.URL(url)
    if (
        u.scheme != "https"
        or not u.host
        or u.port not in (None, 443)
        or u.userinfo
        or "%" in u.host
        or "\\" in url
        or urlsplit(url).username is not None
    ):
        raise ValueError("仅接受公网 HTTPS 地址")
    host = u.raw_host.decode()
    addresses = await resolve(host)
    return u, public_ip(addresses[0])


async def fetch(
    url, domain="", transport=None, method="GET", payload=None, binary=False
):
    async with httpx.AsyncClient(
        transport=transport,
        limits=httpx.Limits(max_keepalive_connections=0),
        trust_env=False,
        timeout=12,
        follow_redirects=False,
    ) as client:
        for hop in range(4):
            u, ip = await checked(url)
            host = u.raw_host.decode()
            if domain and host.lower().removeprefix("www.") != domain:
                raise ValueError("非同域链接")
            pinned = u.copy_with(host=ip)
            headers = {
                "host": f"[{host}]" if ":" in host else host,
                "user-agent": "ASEANStudio/2.0",
                "accept-encoding": "identity",
            }
            async with client.stream(
                method,
                pinned,
                headers=headers,
                extensions={"sni_hostname": host},
                json=payload,
            ) as response:
                if response.status_code in (301, 302, 307, 308) and method == "GET":
                    if hop == 3:
                        raise ValueError("重定向超过三次")
                    url = urljoin(str(u), response.headers["location"])
                    continue
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes(65536):
                    data.extend(chunk)
                    if len(data) > 2_000_000:
                        raise ValueError("响应过大")
                if binary:
                    return bytes(data)
                return data.decode(response.encoding or "utf8", "replace")
    raise ValueError("未完成请求")


async def api(method, url, **kw):
    async with httpx.AsyncClient(timeout=35, trust_env=False) as c:
        res = await c.request(method, url, **kw)
        res.raise_for_status()
        return res.json()
