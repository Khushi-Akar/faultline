from contextlib import asynccontextmanager

from fastapi import FastAPI

from api import alerts, changes, incidents
from common import db


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield


app = FastAPI(title="FaultLine", lifespan=lifespan)
app.include_router(alerts.router)
app.include_router(incidents.router)
app.include_router(changes.router)


@app.get("/health")
def health():
    return {"status": "ok"}
