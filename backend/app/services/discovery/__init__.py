from urllib.parse import urlsplit

from app.core.config import settings as cfg
from app.services.security import api


async def discover(provider, q, country, offline=False):
    if offline or cfg.offline:
        if not cfg.test_providers:raise ValueError("离线环境请导入授权文件")
        return [
            {
                "name": q + " · 离线示例",
                "website": "https://supplier.example",
                "fact": "New outlet in " + country,
                "phone": "+6591234567",
            }
        ]
    key = {
        "google": cfg.google_places_key,
        "serper": cfg.serper_key,
        "tavily": cfg.tavily_api_key,
        "searxng": cfg.searxng_url,
    }[provider]
    if not key:
        raise ValueError("未启用 " + provider)
    if provider == "google":
        body = await api(
            "POST",
            "https://places.googleapis.com/v1/places:searchText",
            headers={
                "X-Goog-Api-Key": key,
                "X-Goog-FieldMask": "places.displayName,places.websiteUri,places.internationalPhoneNumber,places.formattedAddress,places.googleMapsUri,places.businessStatus",
            },
            json={"textQuery": q + " " + country, "regionCode": country},
        )
        return [
            dict(
                name=r["displayName"]["text"],
                website=r.get("websiteUri", ""),
                phone=r.get("internationalPhoneNumber", ""),
                fact=r.get("formattedAddress", ""),
                source=r.get("googleMapsUri", ""),
            )
            for r in body.get("places", [])
            if r.get("businessStatus") != "CLOSED_PERMANENTLY"
        ]
    if provider == "serper":
        data = await api(
            "POST",
            "https://google.serper.dev/search",
            headers={"X-API-KEY": key},
            json={"q": q, "gl": country.lower()},
        )
        rows = data.get("organic", [])
    elif provider == "tavily":
        data = await api(
            "POST",
            "https://api.tavily.com/search",
            headers={"Authorization": "Bearer " + key},
            json={"query": q + " " + country, "max_results": 10},
        )
        rows = data["results"]
    else:
        data = await api(
            "GET",
            key.rstrip("/") + "/search",
            params={"q": q + " " + country, "format": "json"},
        )
        rows = data["results"]
    results = []
    for r in rows[:20]:
        url = r.get("link") or r.get("url", "")
        if urlsplit(url).scheme in ("https", "http"):
            results.append(
                dict(
                    name=r.get("title", "")[:280] or urlsplit(url).hostname,
                    website=url,
                    fact=(r.get("snippet") or r.get("content", ""))[:3000],
                )
            )
    return results
