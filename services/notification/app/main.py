import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import consumer
from common.telemetry import setup_logging

setup_logging()

@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=consumer.run, daemon=True).start()
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/health")
def health():
    return {"status": "ok"}