"""One-command development launcher. Does not write to the legacy database."""

import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import venv
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
parser = argparse.ArgumentParser()
parser.add_argument("--configure", action="store_true")
parser.add_argument("--port", type=int, default=8000)
parser.add_argument("--check", action="store_true")
parser.add_argument(
    "--e2e",
    action="store_true",
    help="Run browser checks with a fresh temporary database",
)
args = parser.parse_args()
if args.e2e:
    args.check = True
if args.configure:
    env = Path(".env")
    if not env.exists():
        template = Path(".env.example").read_text(encoding="utf8")
        for name in (
            "ADMIN_PASSWORD",
            "JWT_SECRET",
            "ENCRYPTION_KEY",
            "STUDIO_PASSWORD",
            "POSTGRES_PASSWORD",
        ):
            template = template.replace(
                name + "=\n", name + "=" + secrets.token_hex(32) + "\n"
            )
        with os.fdopen(
            os.open(env, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
        ) as f:
            f.write(template)
        print(
            "Created .env. Retrieve ADMIN_PASSWORD there. Set PRODUCTION, OFFLINE and PUBLIC_URL for public hosting."
        )
    else:
        print("Existing .env preserved")
    sys.exit(0)
npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
if not npm:
    raise SystemExit("Install Node 24 first")
python = sys.executable
os.environ["PYTHONPATH"] = str(root / "backend")
if (root / ".offline/aiosqlite").exists():
    os.environ["PYTHONPATH"] += os.pathsep + str(root / ".offline")
else:
    env = root / ".venv-studio"
    python = str(env / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
    if not Path(python).exists():
        venv.create(env, with_pip=True)
    subprocess.run(
        [python, "-m", "pip", "install", "-r", "backend/dev.txt"], check=True
    )


def py(*args):
    subprocess.run([python, "-m", *args], check=True)


def web(*args):
    subprocess.run([npm, *args], cwd="frontend", check=True)


if not Path("frontend/node_modules/typescript").exists():
    web("install")
web("run", "build")
py("alembic", "-c", "backend/alembic.ini", "upgrade", "head")
if args.check:
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    py("compileall", "-q", "backend")
    py("pytest", "backend", "-q")
    web("test")
    web("run", "extension")
    if args.e2e:
        with tempfile.TemporaryDirectory() as temp:
            testdb = Path(temp, "browser.db")
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", 0))
                port = probe.getsockname()[1]
            url = f"http://127.0.0.1:{port}"
            os.environ.update(
                DATABASE_URL="sqlite+aiosqlite:///" + testdb.as_posix(),
                LEGACY_PATH=str(Path(temp, "none")),
                REDIS_URL="",
                PRODUCTION="false",
                OFFLINE="true",
                ADMIN_EMAIL="owner@studio.local",
                ADMIN_PASSWORD="Local-Studio-2026",
                PLAN="Team",
                PUBLIC_URL=url,
                STUDIO_WRITE_TEST="1",
                STUDIO_URL=url,
            )
            py("alembic", "-c", "backend/alembic.ini", "upgrade", "head")
            server = subprocess.Popen(
                [
                    python,
                    "-m",
                    "app.local_server",str(port),temp,
                ]
            )
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                for _ in range(60):
                    if server.poll() is not None:
                        raise RuntimeError("Test server exited")
                    try:
                        with opener.open(url + "/health", timeout=2) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise TimeoutError("Test server unavailable")
                web("run", "e2e")
            finally:
                pid=Path(temp,".studio.pid.local")
                if pid.exists():
                    Path(temp,".studio.stop.local").write_bytes(pid.read_bytes())
                else:
                    server.terminate()
                server.wait(timeout=30)
else:
    py("app.local_server",str(args.port))
