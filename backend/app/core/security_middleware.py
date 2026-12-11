import base64
import hashlib
import re
from pathlib import Path

from starlette.responses import JSONResponse


class SecurityMiddleware:
    def __init__(self, app, settings):
        self.app, self.settings = app, settings
        html = (Path(__file__).parents[1] / "api/docs.html").read_text()
        script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
        self.docs_script = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers", []))
        mutating = scope["method"] not in ("GET", "HEAD", "OPTIONS")
        origin = headers.get(b"origin", b"").decode("latin1")
        if mutating and (
            (origin and origin not in self.settings.allowed_origins)
            or headers.get(b"sec-fetch-site") == b"cross-site"
        ):
            return await JSONResponse(
                {"error": {"message": "Request origin is not allowed"}}, status_code=403
            )(scope, receive, send)
        length = headers.get(b"content-length", b"0")
        if not length.isdigit() or int(length) > self.settings.max_request_bytes:
            return await JSONResponse(
                {"error": {"message": "Request body is too large"}}, status_code=413
            )(scope, receive, send)
        payload = bytearray()
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            payload.extend(event.get("body", b""))
            if len(payload) > self.settings.max_request_bytes:
                return await JSONResponse(
                    {"error": {"message": "Request body is too large"}}, status_code=413
                )(scope, receive, send)
            if not event.get("more_body", False):
                break
        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": bytes(payload), "more_body": False}
            return await receive()

        async def secure_send(message):
            if message["type"] == "http.response.start":
                response_headers = list(message.get("headers", []))
                csp = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
                if scope["path"] == "/docs":
                    csp += f"; script-src 'sha256-{self.docs_script}'; style-src 'unsafe-inline'; connect-src 'self'"
                response_headers.extend(
                    [
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"cache-control", b"no-store"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"content-security-policy", csp.encode()),
                        (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                    ]
                )
                if self.settings.app_env == "production":
                    response_headers.append(
                        (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
                    )
                message["headers"] = response_headers
            await send(message)

        await self.app(scope, replay, secure_send)
