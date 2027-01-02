"""python -m agent.worker <incident_id>   investigate one incident
python -m agent.worker --watch         investigate every new incident"""
import sys
import time
from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from agent import baseline, llm
from agent.graph import investigate
from agent.snapshot import load_or_collect
from agent.tools import ToolBox
from common import db
from common.states import add_event, change_state

DATA_DELAY = 60  # give telemetry time to arrive after the first alert


def move(incident_id, state):
    with db.connect() as conn:
        change_state(conn, incident_id, state)


def save(conn, incident_id, kind, report, tokens, seconds):
    conn.execute("""INSERT INTO reports (incident_id, version, kind, verdict, service, cause,
                                         claims, action, target, model, tokens, seconds)
                    VALUES (%s, (SELECT count(*) + 1 FROM reports
                                 WHERE incident_id = %s AND kind = %s),
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                 (incident_id, incident_id, kind, kind, report["verdict"], report["service"],
                  report["category"], Jsonb(report["claims"]), report["action"],
                  report["target"], llm.MODEL, tokens, round(seconds)))


def run_baseline(incident_id, alerts):
    began = time.monotonic()
    try:
        report, tokens = baseline.diagnose(load_or_collect(incident_id), alerts)
        if report is None:
            raise llm.LLMError("no valid report")
        with db.connect() as conn:
            save(conn, incident_id, "baseline", report, tokens, time.monotonic() - began)
        print(f"baseline: {report['verdict']}: {report['service']} / {report['category']} -> "
              f"{report['action']} {report['target']} ({tokens} tokens)")
    except Exception as error:
        with db.connect() as conn:
            add_event(conn, incident_id, "baseline", f"failed: {error}"[:500])
        print(f"incident {incident_id}: baseline failed: {error}")


def run(incident_id):
    with db.connect() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE id = %s", (incident_id,)).fetchone()
        if incident is None:
            sys.exit(f"no incident {incident_id}")
        saved = conn.execute("SELECT 1 FROM snapshots WHERE incident_id = %s",
                             (incident_id,)).fetchone()
        events = conn.execute("""SELECT detail FROM incident_events
                                 WHERE incident_id = %s AND type = 'alert' ORDER BY id""",
                              (incident_id,)).fetchall()
    alerts = sorted({e["detail"] for e in events}) or [incident["alert_name"]]
    live = incident["state"] == "open"
    if not live and not saved:
        sys.exit("this incident is closed and has no saved data")
    if live:
        move(incident_id, "investigating")
    try:
        if not saved:
            age = (datetime.now(timezone.utc) - incident["started_at"]).total_seconds()
            time.sleep(max(0, DATA_DELAY - age))
        tools = ToolBox(incident_id, load_or_collect(incident_id))
        began = time.monotonic()
        result = investigate(tools, alerts)
        report = result["report"]
        if report is None:
            raise llm.LLMError(f"no valid report: {result['problems']}")
        with db.connect() as conn:
            save(conn, incident_id, "agent", report, result["tokens"], time.monotonic() - began)
            if live:
                fixable = report["verdict"] == "diagnosed" and report["action"] != "none"
                change_state(conn, incident_id, "awaiting_approval" if fixable else "escalated")
        print(f"incident {incident_id}: {result['turns']} model requests, "
              f"{tools.calls} tool calls, {result['tokens']} tokens")
        print(f"{report['verdict']}: {report['service']} / {report['category']} -> "
              f"{report['action']} {report['target']}")
        for claim in report["claims"]:
            print(f"  - {claim['text']} {claim['evidence_ids']}")
    except Exception as error:
        with db.connect() as conn:
            add_event(conn, incident_id, "agent", f"failed: {error}"[:500])
            if live:
                change_state(conn, incident_id, "escalated")
        print(f"incident {incident_id}: agent failed: {error}")
    run_baseline(incident_id, alerts)  # runs even if the agent failed, to keep the comparison fair


def watch():
    print("waiting for incidents...", flush=True)
    while True:
        with db.connect() as conn:
            row = conn.execute("SELECT id FROM incidents WHERE state = 'open' LIMIT 1").fetchone()
        if row:
            run(row["id"])
        time.sleep(5)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    watch() if sys.argv[1] == "--watch" else run(int(sys.argv[1]))
