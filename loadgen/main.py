import asyncio
import json
import os
import random
import time
from pathlib import Path

import httpx

URL = "http://order:8000/orders"
RATE = float(os.getenv("RATE", "2"))  # orders per second
LOAD_FILE = Path("/app/runtime/load.json")

def current_rate():
    try:
        return float(json.loads(LOAD_FILE.read_text())["rate"])
    except (OSError, ValueError, KeyError):
        return RATE

async def send(client, counts):
    try:
        response = await client.post(URL, json={"amount": random.randint(100, 5000)})
        counts["ok" if response.is_success else "failed"] += 1
    except httpx.HTTPError:
        counts["failed"] += 1

async def main():
    counts = {"ok": 0, "failed": 0}
    tasks = set()
    last = time.monotonic()
    async with httpx.AsyncClient(timeout=20) as client:
        while True:
            task = asyncio.create_task(send(client, counts))
            tasks.add(task)
            task.add_done_callback(tasks.discard)
            await asyncio.sleep(1 / current_rate())
            if time.monotonic() - last >= 10:
                print(f"last 10s: ok={counts['ok']} failed={counts['failed']}")
                counts.update(ok=0, failed=0)
                last = time.monotonic()

asyncio.run(main())
