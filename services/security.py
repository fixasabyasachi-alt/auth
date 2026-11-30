"""
Security helpers: rate limiting, origin checks, safe webhook URLs.
"""

from __future__ import annotations

import ipaddress
import socket
import threading
import time
from urllib.parse import urlparse

from flask import jsonify, request

from config import CORS_ORIGINS

_LOCK = threading.Lock()
_BUCKETS: dict[str, list] = {}

# path -> (max requests, window seconds, block seconds)
RATE_RULES = {
    "/api/auth/login": (8, 60, 300),
    "/api/auth/register": (5, 3600, 900),
    "/api/auth/impersonate": (10, 60, 300),
    "/api/sdk/user-login": (30, 60, 120),
    "/api/sdk/authenticate": (30, 60, 120),
    "/api/sdk/register": (10, 3600, 600),
    "/api/auth-platform/webhooks": (30, 60, 120),
}
KEYAUTH_RULE = (90, 60, 120)


def client_ip() -> str:
    return (
        request.headers.get("CF-Connecting-IP")
        or (request.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        or request.remote_addr
        or "unknown"
    )


def _bucket(key: str):
    now = time.time()
    row = _BUCKETS.setdefault(key, [0, now, 0.0])  # hits, window_start, blocked_until
    return row, now


def check_rate(path: str, ip: str) -> tuple[bool, int]:
    """Return (allowed, retry_after_seconds)."""
    rule = RATE_RULES.get(path)
    if path == "/" and request.method == "POST":
        rule = KEYAUTH_RULE
    if not rule:
        return True, 0
    limit, window, block = rule
    key = f"{path}:{ip}"
    with _LOCK:
        row, now = _bucket(key)
        if row[2] and now < row[2]:
            return False, int(row[2] - now)
        if now - row[1] > window:
            row[0] = 0
            row[1] = now
            row[2] = 0.0
        row[0] += 1
        if row[0] > limit:
            row[2] = now + block
            return False, block
    return True, 0


def rate_limit_response(retry_after: int):
    if request.path.startswith("/api/") or request.method == "POST":
        resp = jsonify({
            "success": False,
            "message": "Too many requests. Try again later.",
            "retry_after": retry_after,
        })
    else:
        resp = jsonify({"error": "Too many requests"})
    resp.status_code = 429
    resp.headers["Retry-After"] = str(retry_after)
    return resp


def is_cors_allowed(origin: str) -> bool:
    if not origin:
        return True
    origin_clean = origin.rstrip("/").lower()
    allowed = {a.rstrip("/").lower() for a in CORS_ORIGINS if a}
    allowed.add(request.host_url.rstrip("/").lower())
    allowed.add(request.host_url.replace("http://", "https://").rstrip("/").lower())

    fwd_host = request.headers.get("X-Forwarded-Host", "").lower().strip()
    if fwd_host:
        allowed.add(f"https://{fwd_host}")
        allowed.add(f"http://{fwd_host}")

    if origin_clean in allowed:
        return True

    try:
        parsed = urlparse(origin_clean)
        hostname = (parsed.hostname or "").lower()
        if (
            hostname.endswith(".vercel.app")
            or hostname.endswith(".onrender.com")
            or hostname.endswith("elitereselling.online")
            or hostname.endswith("eliteauth.online")
            or hostname in ("localhost", "127.0.0.1")
        ):
            return True
    except Exception:
        pass
    return False


def origin_allowed() -> bool:
    """Reject cross-site state-changing requests from unknown origins."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return True
    origin = request.headers.get("Origin")
    if not origin:
        return True  # server-to-server / loaders send no Origin
    return is_cors_allowed(origin)


def _is_public_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return addr.is_global


def is_safe_webhook_url(url: str) -> bool:
    """Block loopback/private/link-local targets (SSRF protection)."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        if parsed.username or parsed.password:
            return False
        host = parsed.hostname
        # literal IP check
        try:
            addr = ipaddress.ip_address(host)
            return addr.is_global
        except ValueError:
            pass

        # Resolve hostname and verify resolved public IPs
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        if not infos:
            return False
        for info in infos:
            ip = info[4][0]
            try:
                addr = ipaddress.ip_address(ip)
                if not addr.is_global:
                    return False
            except ValueError:
                return False
        return True
    except Exception:
        return False
