"""
SynDex Auth Platform - Application Configuration
"""

import os
import secrets
from pathlib import Path

env_path = Path(__file__).resolve().parent / ".env"
try:
    from dotenv import load_dotenv
    load_dotenv(env_path)
except ImportError:
    if env_path.is_file():
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                        val = val[1:-1]
                    os.environ[key] = val

# ── Flask Secrets & Runtime Paths ─────────────────────────────────────────────
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))
_DATA_DIR = "/tmp/elite_auth_data" if IS_VERCEL else os.path.join(os.path.dirname(__file__), "data")
os.makedirs(_DATA_DIR, exist_ok=True)
_SECRET_KEY_FILE = os.path.join(_DATA_DIR, ".secret_key")

def _get_or_create_secret_key():
    env_key = (os.environ.get("SECRET_KEY") or "").strip()
    if env_key:
        return env_key
    if IS_VERCEL:
        import hashlib
        seed = (
            os.environ.get("MONGODB_URI_1")
            or os.environ.get("MONGODB_URIS")
            or os.environ.get("VERCEL_PROJECT_ID")
            or "elite-auth-vercel-fallback-key"
        )
        return hashlib.sha256(f"elite-auth-secret::{seed}".encode("utf-8")).hexdigest()
    if os.path.isfile(_SECRET_KEY_FILE):
        with open(_SECRET_KEY_FILE, encoding="utf-8") as f:
            key = f.read().strip()
        if key:
            return key
    key = secrets.token_hex(32)
    with open(_SECRET_KEY_FILE, "w", encoding="utf-8") as f:
        f.write(key)
    return key

SECRET_KEY = _get_or_create_secret_key()
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True if IS_VERCEL else (os.environ.get("SESSION_COOKIE_SECURE", "0") in ("1", "true", "True"))
SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")

# ── Server Port & Host ────────────────────────────────────────────────────────
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))

# ── Database Path (SQLite backed by MongoDB Atlas GridFS) ────────────────────
AUTH_DB_PATH = (
    os.path.join(_DATA_DIR, "syndex_auth.sqlite3")
    if IS_VERCEL
    else os.environ.get("AUTH_DB_PATH", os.path.join(_DATA_DIR, "syndex_auth.sqlite3"))
)

# ── MongoDB (primary + up to 3 mirror/backup clusters) ───────────────────────
def _load_mongodb_uris():
    """MONGODB_URI_1..4 or comma separated MONGODB_URIS."""
    uris = []
    for i in range(1, 5):
        val = (os.environ.get(f"MONGODB_URI_{i}") or "").strip()
        if val:
            uris.append(val)
    if not uris:
        raw = (os.environ.get("MONGODB_URIS") or "").strip()
        if raw:
            uris = [u.strip() for u in raw.split(",") if u.strip()]
    return uris

MONGODB_URIS = _load_mongodb_uris()
MONGODB_DB_NAME = os.environ.get("MONGODB_DB_NAME", "elite_auth")
MONGODB_MIRROR_WRITES = os.environ.get("MONGODB_MIRROR_WRITES", "1") not in ("0", "false", "False")

# ── Frontend / CORS (Vercel frontend -> Render backend) ──────────────────────
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:2011").rstrip("/")
CORS_ORIGINS = [
    o.strip().rstrip("/")
    for o in (os.environ.get(
        "CORS_ORIGINS",
        "https://eliteauth.online,https://www.eliteauth.online,https://elitereselling-auth.vercel.app,https://auth-fixasabyasachi-5563s-projects.vercel.app,https://elite-auth-api-khe1.onrender.com,https://elite-auth.vercel.app,https://auth-peach-gamma.vercel.app,http://localhost:2011,http://127.0.0.1:2011,https://elitereselling.online,https://www.elitereselling.online",
    ) or "").split(",")
    if o.strip()
]

# Public URL of THIS server used in SDKs / docs / loader snippets.
# Leave empty to auto-detect from the incoming request.
PUBLIC_BASE_URL = (os.environ.get("PUBLIC_BASE_URL") or "").rstrip("/")

# ── Built-in store ───────────────────────────────────────────────────────────

# ── Upload Storage Folder (DLLs, EXEs, Files) ─────────────────────────────────
UPLOAD_FOLDER = os.environ.get(
    "UPLOAD_FOLDER",
    os.path.join(_DATA_DIR, "uploads"),
)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── OAuth Providers (Optional) ───────────────────────────────────────────────
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

DISCORD_CLIENT_ID = os.environ.get("DISCORD_CLIENT_ID", "")
DISCORD_CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET", "")

# ── Cloudflare Turnstile & Automatic Browser Verification Gate (100% Free) ───
TURNSTILE_SITE_KEY = os.environ.get("TURNSTILE_SITE_KEY", "0x4AAAAAAGa3qXAGMs6ypH_u").strip()
TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "0x4AAAAAAGa3qQXepoaSMohS0D2kSUJBNzM").strip()
ENABLE_VERIFY_GATE = os.environ.get("ENABLE_VERIFY_GATE", "1") not in ("0", "false", "False")

# ── Optional SMTP Email (for Password Reset OTP — Free Gmail App Password works) ─
SMTP_HOST = os.environ.get("SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587") or "587")
SMTP_USER = os.environ.get("SMTP_USER", "").strip()
SMTP_PASS = os.environ.get("SMTP_PASS", "").strip()
SMTP_FROM = os.environ.get("SMTP_FROM", "").strip() or SMTP_USER
