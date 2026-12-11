from fastapi import Request, Response

from app.infrastructure.database.session import settings
from app.modules.authentication.auth_shared.types.records import LoginResult, SessionIssue


def set_session(response: Response, issue: SessionIssue) -> None:
    remaining = max(0, int((issue.session.expires_at - issue.session.last_seen_at).total_seconds()))
    options = dict(
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        max_age=remaining if issue.session.remember else None,
    )
    response.set_cookie("bpa_session", issue.token, httponly=True, **options)
    response.set_cookie("bpa_csrf", issue.csrf, httponly=False, **options)


def clear_session(response: Response) -> None:
    for key in ("bpa_session", "bpa_csrf"):
        response.delete_cookie(key, path="/", secure=settings.cookie_secure, samesite="lax")


def login_response(response: Response, result: LoginResult) -> dict:
    if result.session:
        set_session(response, result.session)
        for name in ("bpa_challenge", "bpa_challenge_csrf"):
            response.delete_cookie(name, path="/", secure=settings.cookie_secure, samesite="lax")
        return result.user
    clear_session(response)
    for name, value, http_only in [
        ("bpa_challenge", result.challenge_token, True),
        ("bpa_challenge_csrf", result.challenge_csrf, False),
    ]:
        response.set_cookie(
            name,
            value,
            httponly=http_only,
            secure=settings.cookie_secure,
            samesite="lax",
            max_age=300,
            path="/",
        )
    return {"challenge_required": True, "enrollment_required": result.challenge.purpose == "enroll"}


def subject(request: Request) -> str:
    # Forwarded headers are deliberately ignored unless Uvicorn explicitly trusts the proxy.
    return request.client.host if request.client else "local"


def device(request: Request) -> str:
    agent = request.headers.get("user-agent", "")
    for label in ("Firefox", "Edg", "Chrome", "Safari"):
        if label in agent:
            return "Edge" if label == "Edg" else label
    return "Other client"
