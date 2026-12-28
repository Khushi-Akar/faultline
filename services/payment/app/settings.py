import json
from pathlib import Path

CONFIG = Path("/app/runtime/payment.json")

def provider_url() -> str:
    return json.loads(CONFIG.read_text(encoding="utf-8-sig"))["provider_url"]