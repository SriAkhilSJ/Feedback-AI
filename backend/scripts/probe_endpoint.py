"""Probe the OpenAI-compatible surface of the configured provider.

Prints HTTP status and a short body excerpt; never prints the key.
"""

import json

import httpx

from app.config import settings


BASE = settings.LLM_BASE_URL.rstrip("/")
KEY = settings.LLM_API_KEY
HEADERS = {"Authorization": f"Bearer {KEY}"} if KEY else {}


def show(label: str, response: httpx.Response) -> None:
    body = response.text.replace(KEY, "***") if KEY else response.text
    print(f"{label}: {response.status_code} {body[:300]}")


def main() -> None:
    print("base:", BASE)
    with httpx.Client(timeout=30.0) as client:
        for path in ("/models", "/chat/completions"):
            try:
                if path == "/models":
                    response = client.get(BASE + path, headers=HEADERS)
                    show("GET " + path, response)
                else:
                    response = client.post(
                        BASE + path,
                        headers={**HEADERS, "Content-Type": "application/json"},
                        json={
                            "model": settings.LLM_MODEL,
                            "messages": [{"role": "user", "content": "reply with the word ok"}],
                            "max_tokens": 5,
                        },
                    )
                    show("POST " + path, response)
            except Exception as exc:  # noqa: BLE001 - the error is the finding
                print(f"{path}: {type(exc).__name__} {str(exc)[:200]}")


if __name__ == "__main__":
    main()
