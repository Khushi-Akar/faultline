"""The comparison: same model, same saved data, one raw dump, no investigation tools.
python -m agent.baseline <incident_id>"""
import json
import sys

from agent import llm, validator
from agent.graph import DECLARATIONS, calls_in, reply
from agent.prompts import BASELINE_SYSTEM
from agent.snapshot import load_or_collect
from common import db

# Size limit in characters for each section. Freeze these with the prompts.
LIMITS = {"metrics": 12000, "logs": 24000, "traces": 18000, "changes": 3000, "status": 2000}
SECTIONS = {f"S{number}": name for number, name in enumerate(LIMITS, 1)}


def fit(items, limit):
    """Keeps whole items, in the given order, until the limit is reached."""
    kept, size = [], 0
    for item in items:
        line = json.dumps(item, separators=(",", ":"))
        if size + len(line) > limit:
            break
        kept.append(line)
        size += len(line) + 1
    return "\n".join(kept)


def dump(snapshot):
    items = {
        "metrics": [{"metric": name, **series} for name, all_series in snapshot["metrics"].items()
                    for series in all_series],
        # errors first, then newest first, so the key lines are not cut off
        "logs": sorted(snapshot["logs"], key=lambda l: (l["level"] != "ERROR", -l["time"])),
        "traces": [{"time": t["time"],
                    "spans": [{k: s[k] for k in ("service", "name", "ms", "error")} for s in t["spans"]]}
                   for t in sorted(snapshot["traces"], key=lambda t: -t["time"])],
        "changes": snapshot["changes"],
        "status": [{"service": name, **value} for name, value in snapshot["status"].items()],
    }
    return "\n\n".join(f"[{ref}] {name}\n{fit(items[name], LIMITS[name])}"
                       for ref, name in SECTIONS.items())


def diagnose(snapshot, alerts):
    """Returns (report or None, tokens used)."""
    contents = [{"role": "user", "parts": [{"text": "Alerts: " + "; ".join(alerts)
                                            + "\n\n" + dump(snapshot)}]}]
    tokens = 0
    for _ in range(2):  # one retry if the report is rejected, as the agent also gets
        message, used = llm.generate(BASELINE_SYSTEM, contents, [DECLARATIONS[-1]],
                                     must_call="submit_report")
        tokens += used
        calls = calls_in(message)
        if not calls:
            break
        problems = validator.check(calls[0].get("args", {}), set(SECTIONS))
        if not problems:
            return calls[0]["args"], tokens
        contents += [message, {"role": "user",
                               "parts": [reply(c, {"rejected": problems}) for c in calls]}]
    return None, tokens


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    incident_id = int(sys.argv[1])
    with db.connect() as conn:
        rows = conn.execute("""SELECT detail FROM incident_events
                               WHERE incident_id = %s AND type = 'alert'""", (incident_id,)).fetchall()
    report, tokens = diagnose(load_or_collect(incident_id), sorted({r["detail"] for r in rows}))
    print(f"baseline, {tokens} tokens")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
