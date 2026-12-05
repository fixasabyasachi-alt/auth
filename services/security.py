"""
Security helpers: rate limiting, origin checks, safe webhook URLs.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import secrets
import socket
import threading
import time
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from flask import jsonify, request

from config import CORS_ORIGINS, SECRET_KEY, TURNSTILE_SECRET_KEY

_LOCK = threading.Lock()
_BUCKETS: dict[str, list] = {}

# path -> (max requests, window seconds, block seconds)
RATE_RULES = {
    "/api/auth/login": (20, 60, 120),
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
            or hostname.endswith(".hf.space")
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


_SCRAPER_UA_TOKENS = (
    "httrack", "winhttrack", "webcopier", "teleport", "offline explorer",
    "sitesucker", "site sucker", "webzip", "cyotek", "saveweb2zip", "singlefile",
    "wget", "curl/", "python-requests", "python-urllib", "aiohttp", "httpx",
    "scrapy", "go-http-client", "libwww-perl", "okhttp", "axios/", "node-fetch",
    "undici", "headlesschrome", "phantomjs", "playwright", "puppeteer", "selenium",
    "powershell", "invoke-webrequest", "postmanruntime", "insomnia/", "httpie",
    "grabber", "webripper", "sitescraper", "page-downloader", "web-downloader",
)


def is_scraper_blocked() -> bool:
    """Block website cloners, offline downloaders, and direct JS/CSS source inspection."""
    path = request.path or "/"
    method = request.method or "GET"

    # Never block API, KeyAuth POST /, health checks, OAuth, Cloudflare internal paths, or CDN file downloads
    if (
        method != "GET"
        or path.startswith("/api/")
        or path.startswith("/files/download/")
        or path.startswith("/auth/oauth/")
        or path.startswith("/cdn-cgi/")
        or path in ("/health", "/status", "/security", "/robots.txt", "/sitemap.xml", "/favicon.ico")
    ):
        return False

    ua = (request.headers.get("User-Agent") or "").strip().lower()

    # Allow Werkzeug test client locally and Cloudflare internal edge/healthcheck probes
    if "werkzeug" in ua or "cloudflare" in ua:
        return False

    # Block empty User-Agent on HTML/static frontend routes
    if not ua:
        return True

    # Block known website downloaders, scrapers, and headless rippers
    for token in _SCRAPER_UA_TOKENS:
        if token in ua:
            return True

    # Block direct browser navigation to raw JS/CSS source files (still allows <script>/<link> loading)
    if path.startswith("/static/js/") or path.startswith("/static/css/"):
        sec_dest = (request.headers.get("Sec-Fetch-Dest") or "").lower()
        sec_mode = (request.headers.get("Sec-Fetch-Mode") or "").lower()
        if sec_dest == "document" or sec_mode == "navigate":
            return True

    return False


# ── Browser Security Verification Gate (Turnstile + Signed PoW) ──────────────
def _ua_fingerprint(ua: str) -> str:
    return hashlib.sha256((ua or "").strip().encode("utf-8")).hexdigest()[:16]


def make_clearance_token(ua: str, ttl_seconds: int = 43200) -> str:
    """Create HMAC-SHA256 signed browser clearance cookie token."""
    exp = int(time.time()) + ttl_seconds
    fp = _ua_fingerprint(ua)
    payload = f"{exp}.{fp}"
    sig = hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"


def verify_clearance_token(token: str, ua: str) -> bool:
    """Verify HMAC-SHA256 signed browser clearance cookie."""
    if not token or "." not in token:
        return False
    parts = token.split(".")
    if len(parts) != 3:
        return False
    exp_s, fp, sig = parts
    try:
        exp = int(exp_s)
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    if not hmac.compare_digest(fp, _ua_fingerprint(ua)):
        return False
    payload = f"{exp_s}.{fp}"
    expected = hmac.new(SECRET_KEY.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    return hmac.compare_digest(sig, expected)


def make_pow_challenge(ua: str) -> str:
    """Issue a short-lived signed cryptographic challenge for automatic browser verification."""
    ts = int(time.time())
    rnd = secrets.token_hex(8)
    fp = _ua_fingerprint(ua)
    body = f"{ts}:{rnd}:{fp}"
    sig = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{body}:{sig}"


def verify_pow_solution(challenge: str, nonce: str, ua: str) -> bool:
    """Verify signed challenge and SHA-256 leading-zero PoW solution."""
    if not challenge or not nonce:
        return False
    parts = challenge.split(":")
    if len(parts) != 4:
        return False
    ts_s, rnd, fp, sig = parts
    try:
        ts = int(ts_s)
    except ValueError:
        return False
    now = int(time.time())
    if now - ts > 180 or ts - now > 30:
        return False
    if not hmac.compare_digest(fp, _ua_fingerprint(ua)):
        return False
    body = f"{ts_s}:{rnd}:{fp}"
    expected = hmac.new(SECRET_KEY.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(sig, expected):
        return False
    digest = hashlib.sha256(f"{challenge}:{nonce}".encode("utf-8")).hexdigest()
    return digest.startswith("000")


def verify_turnstile_token(token: str, remote_ip: str = "") -> bool:
    """Verify Cloudflare Turnstile token against Cloudflare's official siteverify API."""
    if not TURNSTILE_SECRET_KEY or not token:
        return False
    try:
        data = urlencode({
            "secret": TURNSTILE_SECRET_KEY,
            "response": token,
            "remoteip": remote_ip,
        }).encode("utf-8")
        req = Request(
            "https://challenges.cloudflare.com/turnstile/v0/siteverify",
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urlopen(req, timeout=6) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return bool(payload.get("success"))
    except Exception:
        return False
