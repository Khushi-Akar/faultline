import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
import yaml

from injector import truth
from injector.cli import inject
from injector.reset import reset

API = "http://api:8000"
PROMETHEUS = "http://prometheus:9090"
SCENARIOS = Path("evaluation/scenarios.yaml")
RESULTS = Path("evaluation/results")
DETECT_TIMEOUT = 180
SETTLE_SECONDS = 60


def get(url):
    response = httpx.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def wait_for(check, timeout, every=5):
    end = time.monotonic() + timeout
    while True:
        result = check()
        if result or time.monotonic() >= end:
            return result
        time.sleep(every)


def prepare():
    """A run may only start from a healthy system with no old alerts or incidents."""
    reset()
    quiet = wait_for(lambda: not get(f"{PROMETHEUS}/api/v1/alerts")["data"]["alerts"], 420)
    if not quiet:
        raise RuntimeError("old alerts did not clear")
    time.sleep(SETTLE_SECONDS)  # let Alertmanager finish sending "resolved"
    for incident in get(f"{API}/incidents"):
        if incident["state"] not in ("resolved", "escalated"):
            httpx.post(f"{API}/incidents/{incident['id']}/close", timeout=10).raise_for_status()


def run_one(failure, report_timeout):
    prepare()
    last_id = max([i["id"] for i in get(f"{API}/incidents")], default=0)
    run_id = inject(failure)
    injected = time.monotonic()
    new = wait_for(lambda: [i for i in get(f"{API}/incidents") if i["id"] > last_id],
                   DETECT_TIMEOUT)
    result = {"truth_run_id": run_id, "detected": bool(new), "incident_id": None,
              "detection_seconds": None, "report": None, "baseline_report": None, "report_seconds": None}
    if new:
        result["incident_id"] = new[-1]["id"]
        result["detection_seconds"] = round(time.monotonic() - injected)
        url = f"{API}/incidents/{result['incident_id']}"
        if report_timeout:
            result["report"] = wait_for(lambda: get(url)["report"], report_timeout)
            if result["report"]:
                result["report_seconds"] = round(time.monotonic() - injected)
            result["baseline_report"] = wait_for(lambda: get(url)["baseline"], report_timeout)
    return result


def main():
    parser = argparse.ArgumentParser(prog="runner")
    parser.add_argument("--set", choices=["dev", "test"], default="dev")
    parser.add_argument("--only", help="comma-separated failure names")
    parser.add_argument("--report-timeout", type=int, default=0,
                        help="seconds to wait for the agent's report (0 until the agent exists)")
    args = parser.parse_args()
    if args.set == "test":
        sys.exit("the test set is locked until the prompts are frozen")

    config = yaml.safe_load(SCENARIOS.read_text())
    only = args.only.split(",") if args.only else None
    truth.init()
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{args.set}-{datetime.now():%Y%m%d-%H%M%S}.json"
    rows = []
    try:
        for number, scenario in enumerate(config[args.set], 1):
            failure = scenario["failure"]
            if only and failure not in only:
                continue
            if "remove" in scenario:
                print(f"{number}: {failure} skipped (evidence removal is not built yet)")
                continue
            print(f"{number}: {failure} running...", flush=True)
            row = {"number": number, "failure": failure, "expected": config["expected"][failure]}
            try:
                row.update(run_one(failure, args.report_timeout))
            except (RuntimeError, httpx.HTTPError) as error:
                row["error"] = str(error)
            rows.append(row)
            path.write_text(json.dumps(rows, indent=2))  # saved after every run
            print(f"   detected={row.get('detected')} after={row.get('detection_seconds')}s "
                  f"{row.get('error', '')}", flush=True)
    finally:
        reset()
    print(f"saved {path}")


if __name__ == "__main__":
    main()
