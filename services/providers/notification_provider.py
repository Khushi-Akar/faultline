from fastapi import FastAPI, HTTPException

app = FastAPI()
state = {"fail": False}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/send")
def send(body: dict):
    if state["fail"]:
        raise HTTPException(status_code=500, detail="provider error")
    return {"status": "sent"}

@app.post("/admin/fail")
def set_fail(on: bool):
    state["fail"] = on
    return state