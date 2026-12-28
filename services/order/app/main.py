from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import db, payment_client

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield

app = FastAPI(lifespan=lifespan)

class Order(BaseModel):
    amount: int = Field(gt=0)

@app.exception_handler(psycopg.Error)
def database_error(request, exc):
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
    except httpx.HTTPError:
        db.set_status(order_id, "failed")
        raise HTTPException(status_code=502, detail="payment failed")
    db.set_status(order_id, "paid")
    return {"order_id": order_id, "status": "paid"}