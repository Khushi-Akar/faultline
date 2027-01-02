from fastapi import APIRouter
from pydantic import BaseModel

from common import db

router = APIRouter()


class Change(BaseModel):
    service: str
    old_value: str
    new_value: str


@router.post("/changes")
def record(change: Change):
    with db.connect() as conn:
        conn.execute("INSERT INTO changes (service, old_value, new_value) VALUES (%s, %s, %s)",
                     (change.service, change.old_value, change.new_value))
    return {"status": "recorded"}


@router.get("/changes")
def list_changes():
    with db.connect() as conn:
        return conn.execute("SELECT * FROM changes ORDER BY id DESC LIMIT 50").fetchall()
