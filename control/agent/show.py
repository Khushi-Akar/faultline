"""Prints what each tool returns for one incident: python -m agent.show [incident_id]"""
import json
import sys

from agent.snapshot import load_or_collect
from agent.tools import ToolBox
from common import db

CALLS = [
    ("query_metrics", {"metric": "error_ratio"}),
    ("query_metrics", {"metric": "p95_latency_seconds"}),
    ("search_logs", {"errors_only": True}),
    ("get_traces", {"only": "errors"}),
    ("list_changes", {}),
    ("get_service_status", {"service": "payment"}),
    ("get_service_status", {"service": "postgres"}),
]


def main():
    if len(sys.argv) > 1:
        incident_id = int(sys.argv[1])
    else:
        with db.connect() as conn:
            incident_id = conn.execute("SELECT max(id) AS id FROM incidents").fetchone()["id"]
    tools = ToolBox(incident_id, load_or_collect(incident_id))
    print(f"incident {incident_id}")
    for name, arguments in CALLS:
        print(f"\n=== {name} {arguments}")
        print(json.dumps(tools.call(name, **arguments))[:900])


if __name__ == "__main__":
    main()
