ALLOWED = {
    "open": {"investigating", "escalated"},
    "investigating": {"awaiting_approval", "escalated"},
    "awaiting_approval": {"fixing", "escalated"},
    "fixing": {"verifying", "escalated"},
    "verifying": {"resolved", "escalated"},
    "resolved": set(),
    "escalated": set(),
}


def add_event(conn, incident_id, type, detail):
    conn.execute("INSERT INTO incident_events (incident_id, type, detail) VALUES (%s, %s, %s)",
                 (incident_id, type, detail))


def change_state(conn, incident_id, new_state):
    row = conn.execute("SELECT state FROM incidents WHERE id = %s FOR UPDATE",
                       (incident_id,)).fetchone()
    if row is None or new_state not in ALLOWED[row["state"]]:
        raise ValueError(f"cannot move incident {incident_id} to {new_state}")
    conn.execute("""UPDATE incidents SET state = %s,
                    resolved_at = CASE WHEN %s = 'resolved' THEN now() END
                    WHERE id = %s""", (new_state, new_state, incident_id))
    add_event(conn, incident_id, "state", f"{row['state']} -> {new_state}")
