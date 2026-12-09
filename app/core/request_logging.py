import json
import logging
import re
from time import perf_counter
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("uvicorn.error.http")
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9._-]{1,64}")


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        provided_id = Headers(scope=scope).get("X-Request-ID", "")
        request_id = provided_id if REQUEST_ID_PATTERN.fullmatch(provided_id) else uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = perf_counter()
        status_code = None
        response_finished = False

        def log_request() -> None:
            event = {
                "event": "http.request",
                "request_id": request_id,
                "method": scope["method"],
                "route": getattr(scope.get("route"), "path", None),
                "status_code": status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "response_finished": response_finished,
            }
            level = logging.ERROR if status_code is None or status_code >= 500 else logging.INFO
            logger.log(level, "%s", json.dumps(event))

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_finished
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                response_finished = True
                log_request()

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            if not response_finished:
                log_request()
