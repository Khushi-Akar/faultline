import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from common.telemetry import setup_telemetry

setup_telemetry()

from app import consumer  # imported after setup so its metrics are exported

@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=consumer.run, daemon=True).start()
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}