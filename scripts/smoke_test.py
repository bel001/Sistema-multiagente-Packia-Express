"""Prueba funcional básica contra una instancia PackIA levantada."""
from __future__ import annotations

import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import json

BASE = os.getenv("PACKIA_API_URL", "http://localhost:8000")


def request(path: str, method: str = "GET", data: bytes | None = None, token: str | None = None, content_type: str = "application/json"):
    headers = {"Content-Type": content_type}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE}{path}", data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as response:
        raw = response.read().decode()
        return response.status, json.loads(raw) if raw else None


def main() -> int:
    for _ in range(20):
        try:
            status, health = request("/health")
            if status == 200:
                break
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2)
    else:
        print("ERROR: backend no disponible", file=sys.stderr)
        return 1

    form = urllib.parse.urlencode({"username": "cliente@packia.com", "password": "Cliente123*"}).encode()
    _, login = request("/auth/login", "POST", form, content_type="application/x-www-form-urlencoded")
    token = login["access_token"]
    _, packages = request("/packages/my", token=token)
    _, quote = request(
        "/packages/quote",
        "POST",
        json.dumps({"origin_city":"Lima","destination_city":"Trujillo","weight":2.5,"length":20,"width":15,"height":10,"priority":"normal"}).encode(),
        token=token,
    )
    assert isinstance(packages, list)
    assert quote["total_pen"] > 0
    print(f"OK PackIA {health['version']}: {len(packages)} paquetes; cotización S/ {quote['total_pen']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
