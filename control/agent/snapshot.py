"""Collects the data around one incident, once. The tools and the baseline both read this copy."""
import socket
import time
from datetime import timedelta

import httpx
from psycopg.types.json import Jsonb

from common import db

PROMETHEUS, LOKI, TEMPO = "http://prometheus:9090", "http://loki:3100", "http://tempo:3200"
# Short on purpose: a longer window would include the previous test run
BEFORE_INCIDENT = timedelta(minutes=2)
SERVICES = ["order", "payment", "notification"]
ORDER_TRACE = 'resource.service.name="order" && name="POST /orders"'

METRICS = {
    "request_rate": "sum by (service_name) (rate(http_request_duration_seconds_count[1m]))",
    "error_ratio": 'sum by (service_name) (rate(http_request_duration_seconds_count{status=~"5.."}[1m]))'
                   " / sum by (service_name) (rate(http_request_duration_seconds_count[1m]))",
    "p95_latency_seconds": "histogram_quantile(0.95, sum by (le, service_name)"
                           " (rate(http_request_duration_seconds_bucket[1m])))",
    "consumer_lag": "max by (service_name) (notification_consumer_lag)",
    "send_failure_ratio": "sum by (service_name) (rate(notification_send_failures_total[1m]))"
                          " / sum by (service_name) (rate(notification_send_attempts_total[1m]))",
}


def get(url, **params):
    response = httpx.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def metrics(start, end):
    result = {}
    for name, query in METRICS.items():
        data = get(f"{PROMETHEUS}/api/v1/query_range", query=query, start=start, end=end, step=15)
        result[name] = [
            {"service": series["metric"].get("service_name", "unknown"),
             "points": [[int(t), round(float(v), 3)] for t, v in series["values"] if v != "NaN"]}
            for series in data["data"]["result"]]
    return result


def logs(start, end):
    lines = []
    for service in SERVICES:
        data = get(f"{LOKI}/loki/api/v1/query_range", query=f'{{service_name="{service}"}}',
                   start=int(start * 1e9), end=int(end * 1e9), limit=500, direction="backward")
        for stream in data["data"]["result"]:
            level = stream["stream"].get("severity_text") or stream["stream"].get("detected_level", "")
            lines += [{"time": int(ns) / 1e9, "service": service, "level": level.upper(),
                       "text": text[:300]} for ns, text in stream["values"]]
    return sorted(lines, key=lambda line: line["time"])


def read_trace(trace_id):
    spans = []
    for batch in get(f"{TEMPO}/api/traces/{trace_id}").get("batches", []):
        attributes = {a["key"]: a["value"] for a in batch["resource"]["attributes"]}
        service = attributes["service.name"]["stringValue"]
        for scope in batch.get("scopeSpans", []):
            for span in scope["spans"]:
                if span["name"].startswith("fastapi."):
                    continue  # framework internals, not useful evidence
                begin = int(span["startTimeUnixNano"])
                spans.append({"service": service, "name": span["name"], "begin": begin,
                              "ms": round((int(span["endTimeUnixNano"]) - begin) / 1e6),
                              "error": span.get("status", {}).get("code") in (2, "STATUS_CODE_ERROR")})
    return sorted(spans, key=lambda s: s["begin"])


def traces(start, end):
    # Only order requests: other requests include the test harness's own calls
    wanted = {}
    for extra, limit in ((" && status=error", 5), (" && duration>2s", 5), ("", 5)):
        found = get(f"{TEMPO}/api/search", q="{" + ORDER_TRACE + extra + "}",
                    start=int(start), end=int(end), limit=limit)
        for item in found.get("traces") or []:
            wanted[item["traceID"]] = int(item["startTimeUnixNano"]) / 1e9
    return [{"time": when, "spans": read_trace(trace_id)} for trace_id, when in wanted.items()]


def changes(start, end):
    with db.connect() as conn:
        rows = conn.execute("""SELECT service, old_value, new_value,
                                      extract(epoch FROM time)::float AS time
                               FROM changes WHERE time BETWEEN to_timestamp(%s) AND to_timestamp(%s)
                               ORDER BY time""", (start, end)).fetchall()
    return rows


def check_http(url):
    began = time.monotonic()
    try:
        up = httpx.get(url, timeout=3).status_code == 200
    except httpx.HTTPError:
        up = False
    return {"up": up, "response_ms": round((time.monotonic() - began) * 1000)}


def check_port(host, port):
    began = time.monotonic()
    try:
        socket.create_connection((host, port), timeout=3).close()
        up = True
    except OSError:
        up = False
    return {"up": up, "response_ms": round((time.monotonic() - began) * 1000)}


def status():
    result = {name: check_http(f"http://{name}:8000/health") for name in SERVICES}
    result["postgres"] = check_port("postgres", 5432)
    result["redis"] = check_port("redis", 6379)
    result["payment_provider"] = check_http("http://payment-provider:8001/health")
    result["notification_provider"] = check_http("http://notification-provider:8003/health")
    return result


def collect(incident):
    start = (incident["started_at"] - BEFORE_INCIDENT).timestamp()
    end = time.time()
    return {"window": [start, end], "metrics": metrics(start, end), "logs": logs(start, end),
            "traces": traces(start, end), "changes": changes(start, end), "status": status()}


def load_or_collect(incident_id):
    with db.connect() as conn:
        saved = conn.execute("SELECT data FROM snapshots WHERE incident_id = %s",
                             (incident_id,)).fetchone()
        if saved:
            return saved["data"]
        incident = conn.execute("SELECT * FROM incidents WHERE id = %s", (incident_id,)).fetchone()
    if incident is None:
        raise ValueError(f"no incident {incident_id}")
    data = collect(incident)
    with db.connect() as conn:
        conn.execute("INSERT INTO snapshots (incident_id, data) VALUES (%s, %s)",
                     (incident_id, Jsonb(data)))
    return data
