import re

from agent.tools.common import clock, since

IDS = re.compile(r"[0-9a-f]{8}-[0-9a-f-]{27}")


def search_logs(snapshot, service=None, contains=None, errors_only=False, last_seconds=None):
    """Groups similar lines, so thousands of lines become a short list with counts."""
    groups = {}
    for line in snapshot["logs"]:
        if (line["time"] < since(snapshot, last_seconds)
                or (service and line["service"] != service)
                or (contains and contains.lower() not in line["text"].lower())
                or (errors_only and line["level"] not in ("ERROR", "CRITICAL"))):
            continue
        key = (line["service"], line["level"], IDS.sub("<id>", line["text"]))
        group = groups.setdefault(key, {"count": 0, "first": line["time"]})
        group["count"] += 1
        group["last"] = line["time"]
    # errors first, then the most frequent
    ranked = sorted(groups.items(), key=lambda g: (g[0][1] != "ERROR", -g[1]["count"]))[:8]
    return {"matched_lines": sum(g["count"] for g in groups.values()),
            "groups": [{"service": s, "level": level, "message": text, "count": g["count"],
                        "first": clock(g["first"]), "last": clock(g["last"])}
                       for (s, level, text), g in ranked]}
