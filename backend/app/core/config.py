import os
import secrets
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    database_url: str = "sqlite+aiosqlite:///./studio_v2.db"
    redis_url: str = ""
    production: bool = False
    offline: bool = True
    test_providers: bool = False
    public_url: str = "http://127.0.0.1:8000"
    admin_email: str = "owner@studio.local"
    admin_password: str = ""
    jwt_secret: str = ""
    encryption_key: str = ""
    legacy_path: str = str(ROOT / "studio.sqlite3")
    google_places_key: str = ""
    serper_key: str = ""
    tavily_api_key: str = ""
    searxng_url: str = ""
    reader: Literal["direct", "firecrawl", "jina"] = "direct"
    firecrawl_api_key: str = ""
    jina_api_key: str = ""
    deepseek_api_key: str = ""
    gemini_api_key: str = ""
    deepseek_model: str = "deepseek-chat"
    gemini_model: str = "gemini-2.5-flash"
    deepseek_in_usd: float = 0.28
    deepseek_out_usd: float = 0.42
    gemini_in_usd: float = 0.30
    gemini_out_usd: float = 2.5
    reacher_url: str = ""
    reacher_key: str = ""
    smtp_probe: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_sender: str = ""
    stripe_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_prices: dict[str, str] = {}
    rates: dict[str, dict] = {}
    crawl4ai_url:str=""
    crawl4ai_token:str=""
    crawl4ai_isolated:bool=False
    twenty_url:str=""
    directory_url:str=""
    compatible_url:str=""
    compatible_api_key:str=""
    compatible_model:str=""
    compatible_in_usd:float=0
    compatible_out_usd:float=0
    ai_providers:str="deepseek,gemini,compatible"
    r2_endpoint:str=""
    r2_bucket:str=""
    r2_key:str=""
    r2_secret:str=""
    workflow_worker:bool=True
    rate_limit: int = 180
    plan: Literal["Solo", "Pro", "Team"] = "Team"

    def model_post_init(self, context):
        if self.production:
            if self.admin_password == "Local-Studio-2026":
                raise ValueError("必须更改初始密码")
            if (
                len(self.jwt_secret) < 32
                or len(self.encryption_key) != 64
                or len(self.admin_password) < 14
                or not self.public_url.startswith("https://")
                or self.test_providers
                or self.offline
            ):
                raise ValueError(
                    "生产环境须设置 JWT_SECRET / ENCRYPTION_KEY / ADMIN_PASSWORD / HTTPS PUBLIC_URL 并关闭 OFFLINE"
                )
            bytes.fromhex(self.encryption_key)
        else:
            keyfile = ROOT / ".secret.local"
            if not self.encryption_key or not self.jwt_secret:
                if not keyfile.exists():
                    with os.fdopen(
                        os.open(keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                        "w",
                    ) as f:
                        f.write(secrets.token_hex(64))
                key = keyfile.read_text().strip()
                self.jwt_secret = self.jwt_secret or key[:64]
                self.encryption_key = self.encryption_key or key[64:]
            self.admin_password = self.admin_password or "Local-Studio-2026"


settings = Settings()
PLANS = {
    "Solo": dict(search=300, enrich=200, ai=500, seats=1, monitors=0, monthly=199),
    "Pro": dict(search=1200, enrich=800, ai=2000, seats=2, monitors=20, monthly=499),
    "Team": dict(
        search=3500, enrich=2500, ai=5000, seats=10, monitors=100, monthly=1299
    ),
}
