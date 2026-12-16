"""Test de charge simple : débit et latences (P50/P95/P99) sous concurrence.

Lancer (API démarrée) :
    python scripts/loadtest.py --base http://backend:8000 --requests 200 --concurrency 10
"""

import argparse
import asyncio
import json
import statistics
import time
import uuid
from pathlib import Path

import httpx


def pct(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(p * (len(ordered) - 1))))]


async def hammer(
    client: httpx.AsyncClient, method: str, path: str, n: int, conc: int, **kw: object
) -> dict[str, object]:
    sem = asyncio.Semaphore(conc)
    latencies: list[float] = []
    errors = 0

    async def one() -> None:
        nonlocal errors
        async with sem:
            t0 = time.perf_counter()
            try:
                r = await client.request(method, path, **kw)  # type: ignore[arg-type]
                if r.status_code >= 400:
                    errors += 1
            except httpx.HTTPError:
                errors += 1
            latencies.append((time.perf_counter() - t0) * 1000)

    start = time.perf_counter()
    await asyncio.gather(*(one() for _ in range(n)))
    wall = time.perf_counter() - start
    return {
        "endpoint": f"{method} {path}",
        "requests": n,
        "concurrency": conc,
        "errors": errors,
        "rps": round(n / wall, 1),
        "p50_ms": round(statistics.median(latencies), 1),
        "p95_ms": round(pct(latencies, 0.95), 1),
        "p99_ms": round(pct(latencies, 0.99), 1),
    }


async def main(base: str, n: int, conc: int) -> None:
    async with httpx.AsyncClient(base_url=base, timeout=120) as c:
        email = f"load-{uuid.uuid4().hex[:8]}@example.com"
        await c.post("/auth/register", json={"email": email, "password": "motdepasse1"})
        tok = await c.post("/auth/login", data={"username": email, "password": "motdepasse1"})
        headers = {"Authorization": f"Bearer {tok.json()['access_token']}"}
        faq = "Livraison en 3 jours ouvrés. Les frais de port sont offerts dès 50 euros d'achat."
        await c.post("/documents", files={"file": ("faq.txt", faq.encode())}, headers=headers)
        results = [
            await hammer(c, "GET", "/health", n, conc),
            await hammer(c, "GET", "/tickets", n, conc, headers=headers),
            await hammer(
                c,
                "POST",
                "/rag/ask",
                n,
                conc,
                headers=headers,
                json={"question": "Quels sont les frais de port ?"},
            ),
        ]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    out = Path(__file__).resolve().parents[1] / "artifacts" / "loadtest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "conditions": "API en mode développement (1 worker), Docker limité à 4 Go",
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--requests", type=int, default=200)
    ap.add_argument("--concurrency", type=int, default=10)
    a = ap.parse_args()
    asyncio.run(main(a.base, a.requests, a.concurrency))
