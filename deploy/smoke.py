"""Container integration. Run against an isolated CI stack initialized in offline mode."""

import json
import urllib.request
from pathlib import Path

env = dict(
    line.split("=", 1)
    for line in Path(".env").read_text().splitlines()
    if line and not line.startswith("#")
)
assert env["OFFLINE"] == "true"
base = "http://127.0.0.1:" + env.get("WEB_PORT", "8088")


def call(path, payload=None, token=None):
    req = urllib.request.Request(
        base + "/api/v1/" + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + str(token),
        },
    )
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)


a = call("login", {"email": env["ADMIN_EMAIL"], "password": env["ADMIN_PASSWORD"]})
b = call("switch", {"tenant_id": a["spaces"][1]["id"]}, a["token"])
for auth, n in [(a, 8), (b, 36)]:
    rows = call("companies", token=auth["token"])
    assert len(rows) == n
    plan = call("pipeline/tasks",dict(goal="新加坡咖啡批发商"),auth["token"])
    assert plan["country"]=="SG"
    assert call("me", token=auth["token"])["search"] == 3500
    assert call("pipeline/tasks",token=auth["token"])[0]["id"]==plan["id"]
print("PostgreSQL and Redis smoke passed")
