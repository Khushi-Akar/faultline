from agent.tools.common import clock, since


def get_traces(snapshot, only="all", last_seconds=None):
    """only: all, errors or slow (over 2 s). Returns up to 4 order requests."""
    found = []
    for trace in sorted(snapshot["traces"], key=lambda t: -t["time"]):
        spans = trace["spans"]
        if not spans or trace["time"] < since(snapshot, last_seconds):
            continue
        if only == "errors" and not any(s["error"] for s in spans):
            continue
        if only == "slow" and max(s["ms"] for s in spans) <= 2000:
            continue
        found.append({"time": clock(trace["time"]),
                      "spans": [{k: s[k] for k in ("service", "name", "ms", "error")} for s in spans]})
    return {"matching_traces": len(found), "traces": found[:4]}
