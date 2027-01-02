from agent.tools.common import clock, since


def query_metrics(snapshot, metric, service=None, last_seconds=None):
    """metric: request_rate, error_ratio, p95_latency_seconds, consumer_lag or send_failure_ratio."""
    if metric not in snapshot["metrics"]:
        return {"error": "unknown metric", "available": list(snapshot["metrics"])}
    rows = []
    for series in snapshot["metrics"][metric]:
        points = [p for p in series["points"] if p[0] >= since(snapshot, last_seconds)]
        if not points or (service and series["service"] != service):
            continue
        values = [v for _, v in points]
        step = max(1, len(points) // 8)
        row = {"service": series["service"], "first": values[0], "last": values[-1],
                     "min": min(values), "max": max(values),
                     "samples": [[clock(t), v] for t, v in points[::step]]}
        if snapshot["window"][1] - points[-1][0] > 30:
            row["no_data_since"] = clock(points[-1][0])
        rows.append(row)
    return {"metric": metric, "series": rows} if rows else {"metric": metric, "note": "no data"}
