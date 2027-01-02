import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def score(row):
    """Returns the marks for one run. Every mark is True or False."""
    marks = {"runs": True, "error": "error" in row, "detected": bool(row.get("detected"))}
    report = row.get("report")
    if not report:
        marks["no_report"] = True
        return marks
    diagnosed = report["verdict"] == "diagnosed"
    if row.get("missing_evidence"):
        marks["correct_abstention"] = not diagnosed
        marks["false_diagnosis"] = diagnosed
        return marks
    expected = row["expected"]
    correct = diagnosed and (report["service"], report["cause"]) == (
        expected["service"], expected["category"])
    marks["correct_diagnosis"] = correct
    marks["false_diagnosis"] = diagnosed and not correct
    marks["correct_action"] = (report["action"], report["target"]) == (
        expected["action"], expected["target"])
    return marks


def main():
    folder = Path("evaluation/results")
    files = sorted(folder.glob("*.json"), key=lambda f: f.stat().st_mtime)
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (files[-1] if files else None)
    if path is None:
        sys.exit("no results yet")

    totals = defaultdict(Counter)
    for row in json.loads(path.read_text()):
        for name, value in score(row).items():
            totals[row["failure"]][name] += value

    print(f"results: {path.name} (counts, not percentages)")
    for failure, counts in totals.items():
        print(f"{failure:22}" + "  ".join(f"{k}={v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
