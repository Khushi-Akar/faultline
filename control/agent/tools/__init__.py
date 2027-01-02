from psycopg.types.json import Jsonb

from agent.tools.changes import list_changes
from agent.tools.logs import search_logs
from agent.tools.metrics import query_metrics
from agent.tools.status import get_service_status
from agent.tools.traces import get_traces
from common import db

TOOLS = {f.__name__: f for f in (query_metrics, search_logs, get_traces, list_changes,
                                 get_service_status)}
MAX_CALLS = 12


class ToolBox:
    """Runs tools for one investigation and records every result as evidence."""

    def __init__(self, incident_id, snapshot):
        self.incident_id, self.snapshot, self.calls = incident_id, snapshot, 0

    def call(self, name, **arguments):
        if self.calls >= MAX_CALLS:
            return {"error": "tool call limit reached; write the report now"}
        self.calls += 1
        try:
            result = TOOLS[name](self.snapshot, **arguments)
        except (KeyError, TypeError) as error:
            return {"error": f"bad tool call: {error}"}  # the model can correct itself
        with db.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(2)")
            number = conn.execute("SELECT count(*) AS n FROM evidence WHERE incident_id = %s",
                                  (self.incident_id,)).fetchone()["n"] + 1
            ref = f"E{number}"
            conn.execute("""INSERT INTO evidence (incident_id, ref, source, query, result)
                            VALUES (%s, %s, %s, %s, %s)""",
                         (self.incident_id, ref, name, Jsonb(arguments), Jsonb(result)))
        return {"evidence_id": ref, **result}
