from uuid import uuid4
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/pay")
def pay(body: dict):
    return {"status": "approved", "transaction_id": str(uuid4())}