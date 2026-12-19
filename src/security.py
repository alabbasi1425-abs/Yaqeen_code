"""
YAQEEN security layer.

Lightweight, real security measures appropriate for a local hackathon
demo server — NOT a substitute for production-grade security (real
HTTPS with a signed certificate, OAuth/SSO, a managed WAF, etc.), which
belongs in the Phase 2+ roadmap once this moves toward an actual
operational deployment (see proposal Section 8).

What's here and why:
- Rate limiting: a simple in-memory sliding-window limiter, per client
  IP. Stops one client (or a runaway script) from hammering the model
  with requests. Not distributed, not persistent across restarts — that
  would be overkill for a single-machine demo, but the mechanism is real
  and testable.
- Security headers: standard defensive headers that cost nothing and
  block a few common classes of browser-side attacks (clickjacking,
  MIME-sniffing).
- Optional access code: OFF by default so the demo keeps working
  out of the box. Set the YAQEEN_ACCESS_CODE environment variable to
  turn it on — every request then needs it, either as a query string
  (?code=...) for the browser page, or an X-Access-Code header for the
  API. This is a shared-secret gate, not real per-user authentication —
  fine for "don't let a random person on the same wifi poke at this
  during the demo," not fine for a real multi-user deployment.
"""
import os
import time
from collections import defaultdict, deque
from functools import wraps

from flask import request, jsonify, abort

# ---------------- Rate limiting ----------------
_REQUEST_LOG = defaultdict(deque)  # ip -> deque of request timestamps
RATE_LIMIT_MAX_REQUESTS = 60
RATE_LIMIT_WINDOW_SECONDS = 60


def rate_limited(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()
        q = _REQUEST_LOG[ip]
        while q and now - q[0] > RATE_LIMIT_WINDOW_SECONDS:
            q.popleft()
        if len(q) >= RATE_LIMIT_MAX_REQUESTS:
            return jsonify({
                "error": "rate_limited",
                "message": f"Too many requests — max {RATE_LIMIT_MAX_REQUESTS} per {RATE_LIMIT_WINDOW_SECONDS}s. Try again shortly.",
            }), 429
        q.append(now)
        return f(*args, **kwargs)
    return wrapper


# ---------------- Security headers ----------------
def apply_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
    return response


# ---------------- Optional access code ----------------
def _required_code():
    return os.environ.get("YAQEEN_ACCESS_CODE")


def access_control(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        code = _required_code()
        if not code:
            return f(*args, **kwargs)  # gate is off — default, keeps demo simple
        supplied = request.args.get("code") or request.headers.get("X-Access-Code")
        if supplied != code:
            abort(401)
        return f(*args, **kwargs)
    return wrapper


# ---------------- Status (for the dashboard's security panel) ----------------
def get_security_status():
    active_ips = len(_REQUEST_LOG)
    return {
        "rate_limit": {"max_requests": RATE_LIMIT_MAX_REQUESTS, "window_seconds": RATE_LIMIT_WINDOW_SECONDS,
                       "active_clients_tracked": active_ips},
        "access_code_enabled": bool(_required_code()),
        "security_headers_active": ["X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy", "Content-Security-Policy"],
        "input_validation": "JSON body, region whitelist, and mode whitelist checked on every request; malformed input returns HTTP 400 instead of crashing.",
        "not_implemented": ["Real HTTPS (self-signed/CA certificate)", "Per-user authentication (OAuth/SSO)", "Distributed rate limiting"],
    }


# ---------------- Input validation helper ----------------
def get_json_body():
    """Returns request.json, or raises a clean 400 instead of a 500 crash
    if the body is missing or not valid JSON."""
    data = request.get_json(silent=True)
    if data is None:
        abort(400, description="Request body must be valid JSON.")
    return data
