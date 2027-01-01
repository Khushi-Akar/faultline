import redis
from opentelemetry.metrics import Observation, get_meter

meter = get_meter("faultline")
attempts = meter.create_counter("notification_send_attempts")
failures = meter.create_counter("notification_send_failures")


def start(client, stream, group):
    attempts.add(0)  # so both counters show 0 before anything happens
    failures.add(0)

    def lag(options):
        try:
            for info in client.xinfo_groups(stream):
                if info["name"] == group:
                    return [Observation((info.get("lag") or 0) + info["pending"])]
        except redis.RedisError:
            pass
        return []

    meter.create_observable_gauge("notification_consumer_lag", callbacks=[lag])