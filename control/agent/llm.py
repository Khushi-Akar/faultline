"""The one place that talks to the model, so the provider can be changed here."""
import os
import time

import httpx

MODEL = os.getenv("MODEL", "gemini-3.5-flash-lite")
SECONDS_BETWEEN_CALLS = float(os.getenv("SECONDS_BETWEEN_CALLS", "5"))  # Flash-Lite free tier: 15 a minute
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
_last_call = 0.0


class LLMError(Exception):
    pass


def generate(system, contents, declarations, must_call=None):
    """Returns the model's message and the number of tokens used."""
    global _last_call
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY is not set in .env")
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
            "tools": [{"functionDeclarations": declarations}]}
    if must_call:
        body["toolConfig"] = {"functionCallingConfig": {"mode": "ANY",
                                                        "allowedFunctionNames": [must_call]}}
    for attempt in range(3):
        time.sleep(max(0, _last_call + SECONDS_BETWEEN_CALLS - time.monotonic()))
        _last_call = time.monotonic()
        try:
            response = httpx.post(URL.format(MODEL), json=body, timeout=120,
                                  headers={"x-goog-api-key": key})
        except httpx.HTTPError as error:
            problem = repr(error)
        else:
            if response.status_code == 200:
                data = response.json()
                content = (data.get("candidates") or [{}])[0].get("content")
                if not content or not content.get("parts"):
                    raise LLMError(f"empty reply: {str(data)[:400]}")
                return content, data.get("usageMetadata", {}).get("totalTokenCount", 0)
            problem = f"HTTP {response.status_code}: {response.text[:600]}"
            if response.status_code not in (429, 500, 503):
                break
        if attempt < 2:
            time.sleep(60)
    raise LLMError(problem)
