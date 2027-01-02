from agent.tools.common import clock, since


def list_changes(snapshot, service=None, last_seconds=None):
    """Deployments and config changes. Most are harmless."""
    return {"changes": [
        {"time": clock(c["time"]), "service": c["service"], "old": c["old_value"], "new": c["new_value"]}
        for c in snapshot["changes"]
        if c["time"] >= since(snapshot, last_seconds) and (not service or c["service"] == service)]}
