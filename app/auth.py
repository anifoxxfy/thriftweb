"""Google sign-in through Supabase Auth, using the server-side PKCE flow.

The browser never sees a Supabase secret. The server creates a random code verifier,
keeps it in an HttpOnly cookie, exchanges the returned code for tokens, and stores
the tokens in HttpOnly cookies. Every request is checked against Supabase before
the user is trusted.
"""

import base64
import hashlib
import json
import logging
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from starlette.responses import RedirectResponse

from app import config

logger = logging.getLogger("thriftweb.auth")

ACCESS_COOKIE = "gc_access"
REFRESH_COOKIE = "gc_refresh"
PKCE_COOKIE = "gc_pkce"
REFRESH_MAX_AGE = 60 * 60 * 24 * 30  # 30 days
PKCE_MAX_AGE = 60 * 10  # 10 minutes to finish the Google step
USER_CACHE_SECONDS = 60

_user_cache: dict[str, tuple[float, dict]] = {}
_cache_lock = threading.Lock()


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def new_pkce_pair() -> tuple[str, str]:
    """Return (verifier, challenge). The challenge is sent to Supabase, the verifier stays in a cookie."""
    verifier = _b64url(secrets.token_bytes(48))  # 64 characters, within the 43-128 allowed range
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def _request(method: str, path: str, payload=None, bearer: str | None = None, query: dict | None = None):
    """Call Supabase Auth. Returns (status_code, parsed_json). Network failures return (503, {})."""
    url = f"{config.SUPABASE_URL}{path}"
    if query:
        url += "?" + urllib.parse.urlencode(query)
    headers = {"apikey": config.SUPABASE_PUBLISHABLE_KEY}
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read()
            return resp.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read() or b"{}")
        except ValueError:
            body = {}
        return exc.code, body
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        logger.warning("Supabase Auth request failed: %s", exc)
        return 503, {}


def google_login_response():
    """Step 1: send the browser to Google through Supabase, with a PKCE challenge."""
    if not config.auth_configured():
        return RedirectResponse("/?auth=not-configured", status_code=302)
    verifier, challenge = new_pkce_pair()
    query = urllib.parse.urlencode({
        "provider": "google",
        "redirect_to": f"{config.APP_URL}/auth/callback",
        "code_challenge": challenge,
        "code_challenge_method": "s256",
    })
    response = RedirectResponse(f"{config.SUPABASE_URL}/auth/v1/authorize?{query}", status_code=302)
    response.set_cookie(
        PKCE_COOKIE, verifier, max_age=PKCE_MAX_AGE, httponly=True,
        secure=config.SECURE_COOKIES, samesite="lax", path="/",
    )
    return response


def google_callback_response(request):
    """Step 2: Google returns to /auth/callback with ?code=. Swap it for a session and store the cookies."""
    if not config.auth_configured():
        return RedirectResponse("/?auth=not-configured", status_code=302)
    error = request.query_params.get("error_description") or request.query_params.get("error")
    code = request.query_params.get("code")
    verifier = request.cookies.get(PKCE_COOKIE)
    if error or not code or not verifier:
        logger.info("Sign-in did not complete: %s", error or "missing code or verifier")
        return _clear_pkce(RedirectResponse("/?auth=failed", status_code=302))

    status, session = _request("POST", "/auth/v1/token", {"auth_code": code, "code_verifier": verifier}, query={"grant_type": "pkce"})
    if status != 200 or not session.get("access_token"):
        logger.info("Code exchange failed with status %s", status)
        return _clear_pkce(RedirectResponse("/?auth=failed", status_code=302))

    response = _clear_pkce(RedirectResponse("/", status_code=302))
    set_session_cookies(response, session)
    return response


def set_session_cookies(response, session: dict):
    response.set_cookie(
        ACCESS_COOKIE, session["access_token"],
        max_age=int(session.get("expires_in") or 3600), httponly=True,
        secure=config.SECURE_COOKIES, samesite="lax", path="/",
    )
    if session.get("refresh_token"):
        response.set_cookie(
            REFRESH_COOKIE, session["refresh_token"],
            max_age=REFRESH_MAX_AGE, httponly=True,
            secure=config.SECURE_COOKIES, samesite="lax", path="/",
        )
    return response


def clear_session_cookies(response):
    for name in (ACCESS_COOKIE, REFRESH_COOKIE):
        response.delete_cookie(name, path="/", secure=config.SECURE_COOKIES, httponly=True, samesite="lax")
    return response


def _clear_pkce(response):
    response.delete_cookie(PKCE_COOKIE, path="/", secure=config.SECURE_COOKIES, httponly=True, samesite="lax")
    return response


def revoke_session(access_token: str | None):
    """Best-effort sign-out on the Supabase side. The cookies are cleared either way."""
    if access_token and config.auth_configured():
        _request("POST", "/auth/v1/logout", {}, bearer=access_token)


def _cached_user(token: str) -> dict | None:
    key = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = time.monotonic()
    with _cache_lock:
        hit = _user_cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    status, user = _request("GET", "/auth/v1/user", bearer=token)
    if status != 200 or not user.get("id"):
        return None
    with _cache_lock:
        _user_cache[key] = (now + USER_CACHE_SECONDS, user)
        if len(_user_cache) > 500:
            _user_cache.clear()
    return user


def resolve_user(access_token: str | None, refresh_token: str | None):
    """Return (user, new_session). new_session is set only when the tokens were refreshed and must be stored again."""
    if not config.auth_configured():
        return None, None
    if access_token:
        user = _cached_user(access_token)
        if user:
            return user, None
    if refresh_token:
        status, session = _request("POST", "/auth/v1/token", {"refresh_token": refresh_token}, query={"grant_type": "refresh_token"})
        if status == 200 and session.get("access_token"):
            user = session.get("user") or _cached_user(session["access_token"])
            if user:
                return user, session
    # A failed refresh is treated as signed out for this request only. The cookies are kept,
    # so two requests racing to refresh do not sign the user out by accident.
    return None, None
