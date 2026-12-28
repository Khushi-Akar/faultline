import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app import provider_client

app = FastAPI()

class Charge(BaseModel):
    order_id: str
    amount: int = Field(gt=0)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/charge")
async def charge(body: Charge):
    try:
        return await provider_client.pay(body.order_id, body.amount)
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="payment provider error")