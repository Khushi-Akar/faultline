import time

import httpx

from injector import failures, truth


def wait_until_healthy(attempts=30):
    for _ in range(attempts):
        try:
            httpx.post("http://order:8000/orders", json={"amount": 100},
                       timeout=15).raise_for_status()
            return
        except httpx.HTTPError:
            time.sleep(2)
    raise RuntimeError("system is still unhealthy after reset")


def reset():
    for service in ("postgres", "payment"):
        failures.container(service).start()
    failures.post(f"{failures.LINK_API}/reset")  # removes the delay
    failures.write("payment.json", {"provider_url": failures.GOOD_URL})
    failures.write("load.json", {"rate": 2})
    failures.post(f"{failures.NOTIFIER}/admin/fail", params={"on": "false"})
    failures.container("notification").restart()  # clears the slow setting
    wait_until_healthy()
    truth.clear_all()
