"""A body ceiling ahead of the routers (NFR10.19, review-01 R-08).

FastAPI reads the whole body before a route or a `Depends` runs, so a ceiling in
either of those would refuse a body it had already buffered — which is the attack
it is meant to stop. This is a raw ASGI middleware: it reads `receive` itself.

It reads **at most the ceiling plus one byte** and then decides:

* over the ceiling — answer `413` and never call the app, so no parser ever sees
  the bytes. The first version raised inside the `receive` wrapper instead, and
  FastAPI turned that into its own `400 "There was an error parsing the body"` —
  the right refusal with the wrong status and a bare string instead of the app's
  envelope (review-01 R-01).
* within it — replay the buffered body to the app through a `receive` that hands
  the same bytes back, so the route sees an ordinary request.

Only the public prefix is capped: a CSV upload legitimately carries megabytes, and
its own limit lives where the upload is read.
"""

import json
from typing import Any, List

from starlette.types import ASGIApp, Message, Receive, Scope, Send

PROTECTED_PREFIX = "/api/public/"


class BodyCeilingMiddleware:
    """Refuse a body over the ceiling, without ever handing it to the parser."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope.get("type") != "http" or not str(scope.get("path", "")).startswith(
            PROTECTED_PREFIX
        ):
            await self.app(scope, receive, send)
            return

        for header, value in scope.get("headers", []):
            if header == b"content-length":
                try:
                    declared = int(value)
                except ValueError:
                    declared = 0
                if declared > self.max_bytes:
                    await self._refuse(send)
                    return

        chunks: List[bytes] = []
        seen = 0
        while True:
            message = await receive()
            if message.get("type") == "http.disconnect":
                return
            body = message.get("body", b"")
            seen += len(body)
            if seen > self.max_bytes:
                await self._refuse(send)
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break

        buffered = b"".join(chunks)
        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": buffered, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)

    async def _refuse(self, send: Send) -> None:
        body = json.dumps(
            {
                "detail": {
                    "code": "invalid_input",
                    "message": "That submission is too large. Keep the message short.",
                    "field": "body",
                }
            }
        ).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


def install(app: Any, max_bytes: int) -> None:
    """Register the ceiling; the caller decides the limit."""
    app.add_middleware(BodyCeilingMiddleware, max_bytes=max_bytes)
