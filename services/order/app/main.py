import logging
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
import psycopg
import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import db, events, payment_client
from common.telemetry import record_requests, setup_telemetry

setup_telemetry()
log = logging.getLogger("uvicorn.error")

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield

app = FastAPI(lifespan=lifespan)
record_requests(app)

class Order(BaseModel):
    amount: int = Field(gt=0)

@app.exception_handler(psycopg.Error)
def database_error(request, exc):
    log.error("database error: %s", exc)
    return JSONResponse(status_code=503, content={"detail": "database error"})

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/orders")
def create(body: Order):
    order_id = uuid4()
    db.create_order(order_id, body.amount)
    try:
        payment_client.charge(str(order_id), body.amount)
    except httpx.HTTPError as error:
        log.error("payment failed order_id=%s error=%r", order_id, error)
        db.set_status(order_id, "failed")
        raise HTTPException(status_code=502, detail="payment failed")
    db.set_status(order_id, "paid")
    try:
        events.publish(str(order_id), body.amount)
    except redis.RedisError as error:
        log.error("event not published order_id=%s error=%s", order_id, error)
    log.info("order paid order_id=%s", order_id)
    return {"order_id": order_id, "status": "paid"}