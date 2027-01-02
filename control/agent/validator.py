from common import db
from common.policy import ALLOWED_ACTIONS, CATEGORIES, SERVICES


def known_evidence(incident_id):
    with db.connect() as conn:
        rows = conn.execute("SELECT ref FROM evidence WHERE incident_id = %s", (incident_id,))
        return {row["ref"] for row in rows.fetchall()}


def check(report, evidence):
    """Returns a list of problems. An empty list means the report is acceptable.
    It proves that cited evidence exists, not that the claim is true."""
    problems = []
    verdict, cause = report.get("verdict"), report.get("category")
    service, action, target = report.get("service"), report.get("action"), report.get("target")
    claims = report.get("claims") or []
    if verdict not in ("diagnosed", "insufficient_evidence"):
        problems.append("verdict must be diagnosed or insufficient_evidence")
    if cause not in CATEGORIES:
        problems.append("unknown category")
    if not claims:
        problems.append("give at least one claim")
    for claim in claims:
        cited = claim.get("evidence_ids") or []
        if not cited or not set(cited) <= evidence:
            problems.append(f"claim cites missing evidence: {cited}")
    if verdict == "diagnosed":
        if service not in SERVICES or cause == "unknown":
            problems.append("a diagnosis needs a real service and category")
        if (action, target) != ("none", "none") and target not in ALLOWED_ACTIONS.get(action, ()):
            problems.append(f"action {action} on {target} is not allowed")
    elif (cause, service, action, target) != ("unknown", "none", "none", "none"):
        problems.append('with insufficient_evidence use category "unknown" and "none" elsewhere')
    return problems
