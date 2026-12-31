import asyncio
import os
import random
import time

import httpx

URL = "http://order:8000/orders"
RATE = float(os.getenv("RATE", "2"))  # orders per second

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
            await asyncio.sleep(1 / RATE)
            if time.monotonic() - last >= 10:
                print(f"last 10s: ok={counts['ok']} failed={counts['failed']}")
                counts.update(ok=0, failed=0)
                last = time.monotonic()

asyncio.run(main())