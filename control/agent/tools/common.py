from datetime import datetime, timezone


def since(snapshot, last_seconds):
    """Start of the requested time window."""
    start, end = snapshot["window"]
    return max(start, end - last_seconds) if last_seconds else start


def clock(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%H:%M:%S")
