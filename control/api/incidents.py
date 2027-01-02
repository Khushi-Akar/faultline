from fastapi import APIRouter, HTTPException

from common import db
from common.states import change_state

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
        for key, kind in (("report", "agent"), ("baseline", "baseline")):
            incident[key] = conn.execute(
                """SELECT * FROM reports WHERE incident_id = %s AND kind = %s
                   ORDER BY version DESC LIMIT 1""", (incident_id, kind)).fetchone()
    return incident


@router.post("/incidents/{incident_id}/close")
def close(incident_id: int):
    """Hands an incident to a human. The test runner uses it between runs."""
    with db.connect() as conn:
        try:
            change_state(conn, incident_id, "escalated")
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error))
    return {"state": "escalated"}
