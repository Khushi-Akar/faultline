from fastapi import APIRouter

from common import db
from common.models import AlertBatch
from common.states import add_event

router = APIRouter()


@router.post("/alerts")
def receive(batch: AlertBatch):
    with db.connect() as conn:
        # one request at a time, so two alerts cannot open two incidents
        conn.execute("SELECT pg_advisory_xact_lock(1)")
        row = conn.execute("""SELECT id FROM incidents
                              WHERE state NOT IN ('resolved', 'escalated')""").fetchone()
        incident_id = row["id"] if row else None
        for alert in batch.alerts:
            name = alert.labels.get("alertname", "unknown")
            if incident_id is None:
                if alert.status != "firing":
                    continue
                incident_id = conn.execute(
                    "INSERT INTO incidents (state, alert_name) VALUES ('open', %s) RETURNING id",
                    (name,)).fetchone()["id"]
                add_event(conn, incident_id, "state", "open")
            service = alert.labels.get("service_name", "")
            add_event(conn, incident_id, "alert", f"{name} {service} {alert.status}".replace("  ", " "))
    return {"incident_id": incident_id}
