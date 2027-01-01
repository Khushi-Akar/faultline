from fastapi import APIRouter, HTTPException

from common import db

router = APIRouter()


@router.get("/incidents")
def list_incidents():
    with db.connect() as conn:
        return conn.execute("SELECT * FROM incidents ORDER BY id DESC").fetchall()


@router.get("/incidents/{incident_id}")
def get_incident(incident_id: int):
    with db.connect() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE id = %s", (incident_id,)).fetchone()
        if incident is None:
            raise HTTPException(status_code=404, detail="incident not found")
        incident["timeline"] = conn.execute(
            "SELECT type, detail, time FROM incident_events WHERE incident_id = %s ORDER BY id",
            (incident_id,)).fetchall()
    return incident
