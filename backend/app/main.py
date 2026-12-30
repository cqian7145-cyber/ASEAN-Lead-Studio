import asyncio
import contextlib
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import account, actions, crm
from app.cli.migrate_v1 import bootstrap
from app.core.config import ROOT
from app.core.config import settings as cfg
from app.core.db import engine
from app.pipeline import api as pipeline
from app.services import monitors, quotes


def worker_env():
    import os
    return dict(os.environ,DATABASE_URL=cfg.database_url,PYTHONPATH=str(ROOT/'backend')+os.pathsep+str(ROOT/'.offline'))
@asynccontextmanager
async def lifespan(app):
    await bootstrap()
    worker = None
    child = None
    if not cfg.redis_url:
        worker = asyncio.create_task(monitors.worker())
        if cfg.workflow_worker:
            child=subprocess.Popen([sys.executable,'-m','app.pipeline.worker','--child'],cwd=ROOT,stdin=subprocess.PIPE,env=worker_env())
    else:
        from redis.asyncio import Redis

        app.state.redis = Redis.from_url(cfg.redis_url)
    try:
        yield
    finally:
        if child:
            child.stdin.close()
            try:await asyncio.to_thread(child.wait,10)
            except subprocess.TimeoutExpired:child.terminate();child.wait()
        if worker:
            worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await worker
        else:
            await app.state.redis.aclose()
        await engine.dispose()


app = FastAPI(
    title="ASEAN Lead Studio",
    version="2.0.0",
    lifespan=lifespan,
    docs_url=None if cfg.production else "/docs",
)
if cfg.production:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[urlsplit(cfg.public_url).hostname, "127.0.0.1", "localhost"],
    )
buckets = {}


@app.middleware("http")
async def safety(request: Request, call_next):
    if request.url.path.startswith(("/api/", "/q/", "/t/")):
        size=request.headers.get("content-length","0")
        if not size.isdecimal() or int(size)>21_000_000:return JSONResponse({"detail":"请求过大"},413)
        client = request.client.host if request.client else "local"
        key = f"limit:{client}:{int(time.time() / 60)}"
        if cfg.redis_url:
            n = await app.state.redis.incr(key)
            if n == 1:
                await app.state.redis.expire(key, 65)
        else:
            if len(buckets) > 5000:
                buckets.clear()
            buckets[key] = n = buckets.get(key, 0) + 1
        if n > cfg.rate_limit:
            return JSONResponse({"detail": "请求过于频繁"}, 429)
    response = await call_next(request)
    response.headers.update(
        {
            "X-Frame-Options": "DENY",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Permissions-Policy": "microphone=(), camera=(), geolocation=()",
        }
    )
    if not request.url.path.startswith(("/docs","/redoc","/q/")):
        response.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' data: https:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'"
    if cfg.production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)[:200]}, 422)


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    return JSONResponse(
        {
            "detail": " / ".join(
                ".".join(map(str, e["loc"])) + " " + e["msg"] for e in exc.errors()
            )
        },
        422,
    )


@app.exception_handler(IntegrityError)
async def duplicate(request, exc):
    return JSONResponse({"detail": "记录已存在或引用无效"}, 409)


@app.exception_handler(httpx.HTTPError)
@app.exception_handler(OSError)
async def provider_error(request, exc):
    return JSONResponse({"detail": "外部服务未响应，请检查配置或稍后重试"}, 502)


for router in (account.router, crm.router, actions.router, quotes.router, pipeline.router):
    app.include_router(router, prefix="/api/v1")
for router in (quotes.public, actions.public):
    app.include_router(router)


@app.get("/health")
async def health():
    from sqlalchemy import text

    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    if cfg.redis_url:
        await app.state.redis.ping()
    return {"status": "ok", "offline": cfg.offline}


static = ROOT / "frontend/dist"
if static.exists():
    app.mount("/", StaticFiles(directory=static, html=True), name="studio")
