"""SQLite database for SynDex Auth Platform features."""

from __future__ import annotations

import os
import random
import secrets
import sqlite3
import string
import time
from datetime import datetime, timedelta
from typing import Any, Optional

from config import AUTH_DB_PATH


def get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(AUTH_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(AUTH_DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    return conn


def notify_db_write() -> None:
    """Invoked after any insert, update, or delete in SQLite to trigger async sync to MongoDB."""
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass


def ts_display() -> str:
    return datetime.utcnow().strftime("%d/%m/%Y, %H:%M")


def add_days(days: int) -> str:
    dt = datetime.utcnow() + timedelta(days=int(days))
    return dt.strftime("%d/%m/%Y")


def _ensure_column(conn: sqlite3.Connection, table: str, col: str, typedef: str) -> None:
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    if not exists:
        return
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if col not in cols:
        safe_typedef = typedef.upper().replace("UNIQUE", "").replace("PRIMARY KEY", "").strip() or "TEXT"
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {safe_typedef}")


# â”€â”€ DB Init â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def init_db() -> None:
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS platform_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'free_user',
                credits INTEGER NOT NULL DEFAULT 0,
                plan TEXT NOT NULL DEFAULT 'Free',
                owner_id TEXT NOT NULL,
                display_name TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                app_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT DEFAULT '',
                version TEXT DEFAULT '1.0.0',
                secret TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS auth_credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                days INTEGER NOT NULL DEFAULT 30,
                hwid TEXT DEFAULT 'none',
                notes TEXT DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1,
                banned TEXT DEFAULT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS license_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                key_value TEXT NOT NULL UNIQUE,
                key_type TEXT NOT NULL DEFAULT 'standard',
                assigned_to TEXT DEFAULT '',
                days INTEGER NOT NULL DEFAULT 30,
                notes TEXT DEFAULT '',
                used INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS webhooks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                url TEXT NOT NULL,
                events TEXT NOT NULL DEFAULT '',
                secret TEXT DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_trigger TEXT,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL,
                key_value TEXT NOT NULL UNIQUE,
                language TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_used TEXT,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('admin_start_credits','150')")
        conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('free_start_credits','50')")

        # OAuth columns (added via ALTER TABLE so existing DBs stay intact)
        _ensure_column(conn, "platform_users", "plain_password", "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "oauth_provider", "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "oauth_id",       "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "avatar_url",     "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "assigned_app_ids", "TEXT DEFAULT 'all'")
        _ensure_column(conn, "platform_users", "plan_expires_at", "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "seller_api_enabled", "INTEGER DEFAULT 0")
        _ensure_column(conn, "platform_users", "seller_api_expires_at", "TEXT DEFAULT ''")
        _ensure_column(conn, "license_keys", "application_id", "INTEGER DEFAULT 0")
        _ensure_column(conn, "license_keys", "paused", "INTEGER DEFAULT 0")
        _ensure_column(conn, "license_keys", "hwid_lock", "INTEGER DEFAULT 1")
        _ensure_column(conn, "app_team_members", "assigned_app_ids", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_bot_config", "channel_id", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_bot_config", "public_key", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_bot_config", "application_id", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_bot_config", "bot_name", "TEXT DEFAULT ''")
        _ensure_column(conn, "webhooks", "application_id", "INTEGER DEFAULT 0")
        _ensure_column(conn, "applications", "download_link", "TEXT DEFAULT ''")
        _ensure_column(conn, "applications", "paused", "INTEGER DEFAULT 0")
        _ensure_column(conn, "applications", "anti_crack_enabled", "INTEGER DEFAULT 1")
        _ensure_column(conn, "applications", "anti_crack_auto_ban", "INTEGER DEFAULT 1")
        _ensure_column(conn, "applications", "anti_crack_custom_tools", "TEXT DEFAULT ''")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS app_team_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER DEFAULT 0,
                owner_user_id INTEGER NOT NULL,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role_title TEXT NOT NULL DEFAULT 'Developer',
                permissions TEXT NOT NULL DEFAULT 'users,keys,docs',
                assigned_app_ids TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS app_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL,
                file_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_size INTEGER NOT NULL DEFAULT 0,
                file_type TEXT DEFAULT '',
                download_count INTEGER DEFAULT 0,
                is_public INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE,
                FOREIGN KEY(application_id) REFERENCES applications(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS discord_bot_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL UNIQUE,
                bot_token TEXT DEFAULT '',
                guild_id TEXT DEFAULT '',
                role_id TEXT DEFAULT '',
                channel_id TEXT DEFAULT '',
                bot_prefix TEXT DEFAULT '!',
                is_enabled INTEGER DEFAULT 0,
                activity_status TEXT DEFAULT 'ELITE AUTH v2.0',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS support_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_number TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                ticket_type TEXT NOT NULL DEFAULT 'purchase',
                subject TEXT NOT NULL,
                requested_plan TEXT DEFAULT '',
                requested_days INTEGER DEFAULT 30,
                payment_method TEXT DEFAULT '',
                payment_reference TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS ticket_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                sender_user_id INTEGER NOT NULL,
                sender_username TEXT NOT NULL,
                sender_role TEXT NOT NULL DEFAULT 'user',
                message TEXT NOT NULL,
                attachment_type TEXT DEFAULT '',
                attachment_name TEXT DEFAULT '',
                attachment_data TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(ticket_id) REFERENCES support_tickets(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS email_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS app_variables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL DEFAULT 0,
                var_name TEXT NOT NULL,
                var_value TEXT NOT NULL DEFAULT '',
                authed_only INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS app_access_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL DEFAULT 0,
                rule_mode TEXT NOT NULL DEFAULT 'blacklist',
                target_type TEXT NOT NULL DEFAULT 'hwid',
                target_value TEXT NOT NULL,
                reason TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS telegram_bot_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL UNIQUE,
                bot_token TEXT DEFAULT '',
                chat_id TEXT DEFAULT '',
                is_enabled INTEGER DEFAULT 0,
                notify_login INTEGER DEFAULT 1,
                notify_register INTEGER DEFAULT 1,
                notify_ban INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS anti_crack_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL DEFAULT 0,
                username TEXT DEFAULT '',
                license_key TEXT DEFAULT '',
                hwid TEXT DEFAULT '',
                ip TEXT DEFAULT '',
                detected_tool TEXT NOT NULL,
                detection_type TEXT NOT NULL DEFAULT 'process',
                action_taken TEXT NOT NULL DEFAULT 'BLACKLISTED',
                created_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS user_variables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                var_key TEXT NOT NULL,
                var_value TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                UNIQUE(application_id, username, var_key)
            );
            CREATE TABLE IF NOT EXISTS app_activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_user_id INTEGER NOT NULL,
                application_id INTEGER NOT NULL DEFAULT 0,
                username TEXT DEFAULT '',
                hwid TEXT DEFAULT '',
                ip TEXT DEFAULT '',
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS discord_promo_claims (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_user_id TEXT NOT NULL,
                discord_username TEXT DEFAULT '',
                discord_avatar TEXT DEFAULT '',
                gmail TEXT NOT NULL UNIQUE,
                platform_user_id INTEGER NOT NULL UNIQUE,
                guild_id TEXT DEFAULT '',
                channel_id TEXT DEFAULT '',
                message_id TEXT DEFAULT '',
                plan_granted TEXT DEFAULT 'Seller',
                days_granted INTEGER DEFAULT 180,
                created_at TEXT NOT NULL,
                FOREIGN KEY(platform_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS discord_managed_apps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform_user_id INTEGER NOT NULL DEFAULT 0,
                discord_user_id TEXT DEFAULT '',
                guild_id TEXT DEFAULT '',
                custom_name TEXT NOT NULL,
                seller_api_key TEXT NOT NULL,
                application_id INTEGER NOT NULL DEFAULT 0,
                owner_user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(owner_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS discord_guild_settings (
                guild_id TEXT PRIMARY KEY,
                allowed_channel_id TEXT DEFAULT '',
                active_managed_app_id INTEGER DEFAULT 0,
                configured_by_discord_id TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            );
        """)
        _ensure_column(conn, "ticket_messages", "attachment_type", "TEXT DEFAULT ''")
        _ensure_column(conn, "ticket_messages", "attachment_name", "TEXT DEFAULT ''")
        _ensure_column(conn, "ticket_messages", "attachment_data", "TEXT DEFAULT ''")
        _ensure_column(conn, "applications", "auto_update_url", "TEXT DEFAULT ''")
        _ensure_column(conn, "applications", "block_vpn", "INTEGER DEFAULT 0")
        _ensure_column(conn, "applications", "hash_check", "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "totp_secret", "TEXT DEFAULT ''")
        _ensure_column(conn, "platform_users", "totp_enabled", "INTEGER DEFAULT 0")
        _ensure_column(conn, "platform_users", "totp_backup_codes", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_promo_claims", "discord_username", "TEXT DEFAULT ''")
        _ensure_column(conn, "discord_promo_claims", "discord_avatar", "TEXT DEFAULT ''")

        # Migrate legacy UNIQUE(discord_user_id) -> non-unique so Owner-whitelisted testers can verify multiple Gmails
        try:
            tbl = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='discord_promo_claims'"
            ).fetchone()
            tbl_sql = (tbl["sql"] if tbl else "") or ""
            if "discord_user_id TEXT NOT NULL UNIQUE" in tbl_sql:
                conn.executescript("""
                    CREATE TABLE IF NOT EXISTS discord_promo_claims_v2 (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        discord_user_id TEXT NOT NULL,
                        discord_username TEXT DEFAULT '',
                        discord_avatar TEXT DEFAULT '',
                        gmail TEXT NOT NULL UNIQUE,
                        platform_user_id INTEGER NOT NULL UNIQUE,
                        guild_id TEXT DEFAULT '',
                        channel_id TEXT DEFAULT '',
                        message_id TEXT DEFAULT '',
                        plan_granted TEXT DEFAULT 'Seller',
                        days_granted INTEGER DEFAULT 180,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY(platform_user_id) REFERENCES platform_users(id) ON DELETE CASCADE
                    );
                    INSERT INTO discord_promo_claims_v2
                        (id, discord_user_id, discord_username, discord_avatar, gmail, platform_user_id, guild_id, channel_id, message_id, plan_granted, days_granted, created_at)
                    SELECT id, discord_user_id, COALESCE(discord_username,''), COALESCE(discord_avatar,''), gmail, platform_user_id, guild_id, channel_id, message_id, plan_granted, days_granted, created_at
                    FROM discord_promo_claims;
                    DROP TABLE discord_promo_claims;
                    ALTER TABLE discord_promo_claims_v2 RENAME TO discord_promo_claims;
                """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_promo_discord_uid ON discord_promo_claims(discord_user_id)")
        except Exception:
            pass

    _ensure_superadmin()
    _ensure_app_ids()
    _ensure_app_secrets()
    _ensure_owner_ids()
    _migrate_api_keys()
    _ensure_official_promo_defaults()


DEFAULT_PROMO_WHITELIST_ID = "1561247459164823621"
DEFAULT_PROMO_ROLE_ID = "1579082814652031017"


def _ensure_official_promo_defaults() -> None:
    """Seed Owner's default Discord testing whitelist ID & auto-assign Seller Role ID once."""
    _ensure_settings_cache()
    if (_SETTINGS_CACHE.get("official_discord_promo_whitelist_seeded") or "") != "1":
        raw = (_SETTINGS_CACHE.get("official_discord_promo_whitelist") or "").strip()
        ids = [x.strip() for x in raw.replace("\n", ",").split(",") if x.strip().isdigit()]
        if DEFAULT_PROMO_WHITELIST_ID not in ids:
            ids.append(DEFAULT_PROMO_WHITELIST_ID)
        set_setting("official_discord_promo_whitelist", ",".join(ids))
        set_setting("official_discord_promo_whitelist_seeded", "1")
    if (_SETTINGS_CACHE.get("official_discord_promo_role_seeded") or "") != "1":
        if not (_SETTINGS_CACHE.get("official_discord_promo_role_id") or "").strip():
            set_setting("official_discord_promo_role_id", DEFAULT_PROMO_ROLE_ID)
        set_setting("official_discord_promo_role_seeded", "1")


def _ensure_superadmin() -> None:
    from werkzeug.security import generate_password_hash
    with get_conn() as conn:
        row = conn.execute("SELECT id, role FROM platform_users WHERE lower(username) IN ('dhruv','amit')").fetchone()
        if not row:
            oid = gen_owner_id()
            cur = conn.execute(
                """INSERT INTO platform_users(username,email,password_hash,plain_password,role,credits,plan,owner_id,display_name,created_at)
                   VALUES('Dhruv','dhruv@eliteauth.auth',?,'elite567ii','superadmin',999999,'Enterprise Owner',?,'Dhruv-X Elite',?)""",
                (generate_password_hash("elite567ii"), oid, ts_display()),
            )
            amit_id = cur.lastrowid
        else:
            amit_id = row["id"]
            conn.execute(
                """UPDATE platform_users 
                   SET username='Dhruv', email='dhruv@eliteauth.auth', role='superadmin', plan='Enterprise Owner', display_name='Dhruv-X Elite', password_hash=?, plain_password='elite567ii'
                   WHERE id=?""",
                (generate_password_hash("elite567ii"), amit_id)
            )
        conn.execute("UPDATE applications SET owner_user_id=? WHERE owner_user_id NOT IN (SELECT id FROM platform_users)", (amit_id,))
        # Ensure co-owner superadmin account (pr5506943 / pr5506943@gmail.com) retains full Owner privileges
        conn.execute(
            """UPDATE platform_users
               SET role='superadmin', plan='Enterprise Owner', credits=999999,
                   plan_expires_at='', seller_api_enabled=1, seller_api_expires_at=''
               WHERE lower(username)='pr5506943' OR lower(email)='pr5506943@gmail.com'"""
        )


def _ensure_app_ids() -> None:
    with get_conn() as conn:
        rows = conn.execute("SELECT id, app_id FROM applications").fetchall()
        for row in rows:
            aid = str(row["app_id"] or "")
            if len(aid) == 8 and aid.isdigit():
                continue
            conn.execute("UPDATE applications SET app_id=? WHERE id=?", (gen_app_id(), int(row["id"])))


def _ensure_app_secrets() -> None:
    with get_conn() as conn:
        rows = conn.execute("SELECT id, secret FROM applications").fetchall()
        for row in rows:
            if not str(row["secret"] or ""):
                conn.execute("UPDATE applications SET secret=? WHERE id=?", (gen_app_secret(), int(row["id"])))


def _ensure_owner_ids() -> None:
    with get_conn() as conn:
        rows = conn.execute("SELECT id FROM platform_users WHERE owner_id IS NULL OR owner_id=''").fetchall()
        for row in rows:
            oid = gen_owner_id()
            while conn.execute("SELECT 1 FROM platform_users WHERE owner_id=?", (oid,)).fetchone():
                oid = gen_owner_id()
            conn.execute("UPDATE platform_users SET owner_id=? WHERE id=?", (oid, int(row["id"])))


def _migrate_api_keys() -> None:
    with get_conn() as conn:
        conn.execute("UPDATE api_keys SET key_value = REPLACE(key_value, 'ex_live_', 'elite_') WHERE key_value LIKE 'ex_live_%'")
        conn.execute("UPDATE api_keys SET key_value = REPLACE(key_value, 'ex_', 'elite_') WHERE key_value LIKE 'ex_%'")


# â”€â”€ Generator helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def gen_owner_id() -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(10))


def gen_app_id() -> str:
    with get_conn() as conn:
        for _ in range(200):
            candidate = f"{random.randint(10_000_000, 99_999_999)}"
            if not conn.execute("SELECT 1 FROM applications WHERE app_id=?", (candidate,)).fetchone():
                return candidate
    raise RuntimeError("Could not generate unique app_id")


def gen_app_secret() -> str:
    return secrets.token_hex(32)


def gen_license_key(mask: str = "", uppercase: bool = True, lowercase: bool = False, numbers: bool = True) -> str:
    chars = ""
    if uppercase:
        chars += "ABCDEFGHJKLMNPQRSTUVWXYZ"
    if lowercase:
        chars += "abcdefghjkmnpqrstuvwxyz"
    if numbers or not chars:
        chars += "23456789"

    clean_mask = (mask or "").strip()
    if not clean_mask:
        p1 = "".join(secrets.choice(chars) for _ in range(6))
        p2 = "".join(secrets.choice(chars) for _ in range(6))
        p3 = "".join(secrets.choice(chars) for _ in range(6))
        return f"{p1}-{p2}-{p3}"

    res = []
    for c in clean_mask:
        if c == "*":
            res.append(secrets.choice(chars))
        else:
            res.append(c)
    return "".join(res)


def gen_api_key() -> str:
    return "elite_" + secrets.token_hex(24)


# â”€â”€ Settings â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

_SETTINGS_CACHE: dict[str, str] = {}
_SETTINGS_CACHE_TS: float = 0.0


def invalidate_settings_cache() -> None:
    global _SETTINGS_CACHE_TS
    _SETTINGS_CACHE.clear()
    _SETTINGS_CACHE_TS = 0.0


def _ensure_settings_cache() -> None:
    global _SETTINGS_CACHE, _SETTINGS_CACHE_TS
    now = time.monotonic()
    if (now - _SETTINGS_CACHE_TS) < 4.0 and _SETTINGS_CACHE:
        return
    with get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        _SETTINGS_CACHE = {str(r["key"]): str(r["value"]) for r in rows}
    _SETTINGS_CACHE_TS = now


def get_setting(key: str, default: str = "") -> str:
    try:
        _ensure_settings_cache()
        if key in _SETTINGS_CACHE:
            return _SETTINGS_CACHE[key]
    except Exception:
        pass
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return default if not row else str(row["value"])


def set_setting(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
    _SETTINGS_CACHE[key] = str(value)
    notify_db_write()


def get_owner_control_state() -> dict:
    """Return global Owner-only maintenance, SDK policy, and crack notice settings."""
    _ensure_settings_cache()
    mode = (_SETTINGS_CACHE.get("maintenance_mode") or "off").strip().lower()
    reason = _SETTINGS_CACHE.get("maintenance_reason") or "Scheduled platform security & SDK upgrade in progress."
    eta = _SETTINGS_CACHE.get("maintenance_eta") or ""

    # On serverless cloud hosts (Vercel/Lambda/Render), runtime_config is authoritative so stale container snapshots cannot revert maintenance
    if os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME") or os.environ.get("RENDER"):
        try:
            from services import mongo_persistence
            rc = mongo_persistence.get_runtime_config()
            rc_mode = (rc.get("maintenance_mode") or "").strip().lower()
            if rc_mode in ("off", "website_only", "full_shutdown"):
                mode = rc_mode
            if rc.get("maintenance_reason") is not None and rc.get("maintenance_mode"):
                reason = rc.get("maintenance_reason") or reason
            if rc.get("maintenance_eta") is not None and rc.get("maintenance_mode"):
                eta = rc.get("maintenance_eta") or ""
        except Exception:
            pass

    if mode not in ("off", "website_only", "full_shutdown"):
        mode = "off"
    return {
        "maintenance_mode": mode,
        "maintenance_reason": reason,
        "maintenance_eta": eta,
        "min_sdk_version": (_SETTINGS_CACHE.get("min_sdk_version") or "6.0.0").strip(),
        "latest_sdk_version": (_SETTINGS_CACHE.get("latest_sdk_version") or "6.0.0").strip(),
        "sdk_update_notice": _SETTINGS_CACHE.get("sdk_update_notice") or "Your application is running an outdated ELITE AUTH SDK. Please download the latest v6.0.0 SDK from Dashboard -> SDKs & Loaders or GitHub and rebuild.",
        "sdk_strict_integrity": (_SETTINGS_CACHE.get("sdk_strict_integrity") or "1").strip() == "1",
        "sdk_github_url": (_SETTINGS_CACHE.get("sdk_github_url") or "https://github.com/EliteAuth").strip(),
        "global_crack_alert_title": _SETTINGS_CACHE.get("global_crack_alert_title") or "ELITE SHIELD INTRUSION DETECTED",
        "global_crack_client_notice": _SETTINGS_CACHE.get("global_crack_client_notice") or "SECURITY VIOLATION on {app}: Unauthorized cracking/debugging/tampering ({tool} · {type}) detected! HWID & key permanently locked.",
        "global_crack_webhook_url": _SETTINGS_CACHE.get("global_crack_webhook_url") or "",
        "google_redirect_uri": (_SETTINGS_CACHE.get("google_redirect_uri") or "").strip(),
    }


def set_user_totp(uid: int, secret: str, enabled: int, backup_hashes_json: str = "") -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE platform_users SET totp_secret=?, totp_enabled=?, totp_backup_codes=? WHERE id=?",
            (secret or "", 1 if int(enabled or 0) else 0, backup_hashes_json or "", int(uid)),
        )
    notify_db_write()


def update_user_totp_backup_codes(uid: int, backup_hashes_json: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE platform_users SET totp_backup_codes=? WHERE id=?",
            (backup_hashes_json or "[]", int(uid)),
        )
    notify_db_write()


# â”€â”€ Platform Users CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def get_platform_user_by_id(uid: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM platform_users WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None


def get_platform_user_by_username(username: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM platform_users WHERE lower(username)=lower(?)", (username,)).fetchone()
        return dict(row) if row else None


def get_platform_user_by_email(email: str) -> Optional[dict]:
    em = (email or "").strip().lower()
    if not em:
        return None
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM platform_users WHERE lower(email)=?", (em,)).fetchone()
        return dict(row) if row else None


def get_platform_user_by_oauth(provider: str, oauth_id: str) -> Optional[dict]:
    """Look up a platform user by OAuth provider + provider user ID."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM platform_users WHERE oauth_provider=? AND oauth_id=?",
            (provider, oauth_id),
        ).fetchone()
        return dict(row) if row else None


def link_platform_user_oauth(uid: int, provider: str, oauth_id: str, avatar_url: str = "") -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE platform_users SET oauth_provider=?, oauth_id=?, avatar_url=CASE WHEN ?!='' THEN ? ELSE avatar_url END WHERE id=?",
            (provider, oauth_id, avatar_url or "", avatar_url or "", int(uid)),
        )
    notify_db_write()


def create_platform_user_oauth(*, provider: str, oauth_id: str, username: str,
                               email: Optional[str], display_name: str,
                               avatar_url: str = "", password_hash: str = "oauth_no_password",
                               plain_password: str = "") -> dict:
    """Create a new Free Tier platform user linked to a verified OAuth identity."""
    oid = gen_owner_id()
    with get_conn() as conn:
        while conn.execute("SELECT 1 FROM platform_users WHERE owner_id=?", (oid,)).fetchone():
            oid = gen_owner_id()
        free_credits = int(get_setting("free_start_credits", "50"))
        cur = conn.execute(
            """INSERT INTO platform_users
               (username, email, password_hash, plain_password, role, credits, plan,
                owner_id, display_name, created_at, oauth_provider, oauth_id, avatar_url,
                seller_api_enabled, plan_expires_at, seller_api_expires_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,0,'','')""",
            (
                username,
                email,
                password_hash or "oauth_no_password",
                plain_password or "",
                "free_user",
                free_credits,
                "Free",
                oid,
                display_name,
                ts_display(),
                provider,
                oauth_id,
                avatar_url,
            ),
        )
        uid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM platform_users WHERE id=?", (uid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def list_platform_users(viewer_role: str = "superadmin") -> list[dict]:
    with get_conn() as conn:
        query = """
            SELECT u.*,
                   (SELECT COUNT(*) FROM applications a WHERE a.owner_user_id = u.id) as app_count,
                   (SELECT COUNT(*) FROM auth_credentials c WHERE c.owner_user_id = u.id) as user_count,
                   (SELECT COUNT(*) FROM license_keys k WHERE k.owner_user_id = u.id) as key_count
            FROM platform_users u
        """
        if viewer_role == "superadmin":
            query += " ORDER BY u.id DESC"
            rows = conn.execute(query).fetchall()
        else:
            query += " WHERE u.role IN ('reseller','free_user') ORDER BY u.id DESC"
            rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]


def create_platform_user(*, username: str, email: Optional[str], password_hash: str,
                         role: str = "free_user", credits: int = 0, plan: str = "Free",
                         display_name: Optional[str] = None, plain_password: str = "",
                         assigned_app_ids: str = "all", plan_expires_at: str = "",
                         seller_api_enabled: Optional[int] = None,
                         seller_api_expires_at: str = "") -> dict:
    oid = gen_owner_id()
    if seller_api_enabled is None:
        seller_api_enabled = 1 if (role == "superadmin" or _plan_key(plan) == "seller") else 0
    with get_conn() as conn:
        while conn.execute("SELECT 1 FROM platform_users WHERE owner_id=?", (oid,)).fetchone():
            oid = gen_owner_id()
        dname = (display_name or username).strip()
        cur = conn.execute(
            """INSERT INTO platform_users(
                   username,email,password_hash,plain_password,role,credits,plan,owner_id,
                   display_name,created_at,assigned_app_ids,plan_expires_at,seller_api_enabled,seller_api_expires_at
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                username, email, password_hash, plain_password, role, credits, plan, oid,
                dname, ts_display(), assigned_app_ids or "all",
                plan_expires_at or "", int(seller_api_enabled), seller_api_expires_at or "",
            ),
        )
        uid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM platform_users WHERE id=?", (uid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def update_platform_user(uid: int, *, username: Optional[str] = None, email: Optional[str] = None,
                          password_hash: Optional[str] = None, plain_password: Optional[str] = None,
                          role: Optional[str] = None, plan: Optional[str] = None,
                          credits: Optional[int] = None, display_name: Optional[str] = None,
                          assigned_app_ids: Optional[str] = None,
                          plan_expires_at: Optional[str] = None,
                          seller_api_enabled: Optional[int] = None,
                          seller_api_expires_at: Optional[str] = None) -> bool:
    sets, vals = [], []
    if username is not None:
        sets.append("username=?"); vals.append(username)
    if email is not None:
        sets.append("email=?"); vals.append(email)
    if password_hash is not None:
        sets.append("password_hash=?"); vals.append(password_hash)
    if plain_password is not None:
        sets.append("plain_password=?"); vals.append(plain_password)
    if role is not None:
        sets.append("role=?"); vals.append(role)
    if plan is not None:
        sets.append("plan=?"); vals.append(plan)
    if credits is not None:
        sets.append("credits=?"); vals.append(credits)
    if display_name is not None:
        sets.append("display_name=?"); vals.append(display_name)
    if assigned_app_ids is not None:
        sets.append("assigned_app_ids=?"); vals.append(assigned_app_ids)
    if plan_expires_at is not None:
        sets.append("plan_expires_at=?"); vals.append(plan_expires_at)
    if seller_api_enabled is not None:
        sets.append("seller_api_enabled=?"); vals.append(int(seller_api_enabled))
    if seller_api_expires_at is not None:
        sets.append("seller_api_expires_at=?"); vals.append(seller_api_expires_at)
    if not sets:
        return True
    vals.append(uid)
    with get_conn() as conn:
        conn.execute(f"UPDATE platform_users SET {','.join(sets)} WHERE id=?", vals)
    notify_db_write()
    return True


def delete_platform_user(uid: int) -> bool:
    disk_files: list[str] = []
    with get_conn() as conn:
        u = conn.execute("SELECT username, role FROM platform_users WHERE id=?", (uid,)).fetchone()
        if not u:
            return False
        if u["role"] == "superadmin" or u["username"] == "Dhruv":
            raise ValueError("Superadmin root account is protected and cannot be deleted.")
        app_ids = [int(r[0]) for r in conn.execute("SELECT id FROM applications WHERE owner_user_id=?", (uid,)).fetchall()]
        ticket_ids = [int(r[0]) for r in conn.execute("SELECT id FROM support_tickets WHERE user_id=?", (uid,)).fetchall()]
        try:
            frows = conn.execute("SELECT stored_name FROM app_files WHERE owner_user_id=?", (uid,)).fetchall()
            disk_files = [str(r[0]) for r in frows if r[0]]
        except Exception:
            pass

        if app_ids:
            ph = ",".join("?" for _ in app_ids)
            conn.execute(f"DELETE FROM app_activity_logs WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM anti_crack_logs WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM webhooks WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM app_team_members WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM app_files WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM app_variables WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM app_access_rules WHERE owner_user_id=? OR application_id IN ({ph})", [uid] + app_ids)
            conn.execute(f"DELETE FROM user_variables WHERE application_id IN ({ph})", app_ids)
            conn.execute(f"DELETE FROM discord_managed_apps WHERE owner_user_id=? OR platform_user_id=? OR application_id IN ({ph})", [uid, uid] + app_ids)
        else:
            for tbl in ("app_activity_logs", "anti_crack_logs", "webhooks", "app_team_members", "app_files", "app_variables", "app_access_rules"):
                conn.execute(f"DELETE FROM {tbl} WHERE owner_user_id=?", (uid,))
            conn.execute("DELETE FROM discord_managed_apps WHERE owner_user_id=? OR platform_user_id=?", (uid, uid))

        if ticket_ids:
            tph = ",".join("?" for _ in ticket_ids)
            conn.execute(f"DELETE FROM ticket_messages WHERE ticket_id IN ({tph})", ticket_ids)
        conn.execute("DELETE FROM support_tickets WHERE user_id=?", (uid,))
        conn.execute("DELETE FROM api_keys WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM discord_bot_config WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM telegram_bot_config WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM discord_promo_claims WHERE platform_user_id=?", (uid,))
        conn.execute("DELETE FROM auth_credentials WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM license_keys WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM applications WHERE owner_user_id=?", (uid,))
        conn.execute("DELETE FROM platform_users WHERE id=?", (uid,))

    # Remove uploaded files on disk
    try:
        from config import UPLOAD_FOLDER
        for fname in disk_files:
            fpath = os.path.join(UPLOAD_FOLDER, fname)
            if os.path.isfile(fpath):
                os.unlink(fpath)
    except Exception:
        pass
    try:
        vacuum_database()
    except Exception:
        pass
    notify_db_write()
    return True


def update_credits(uid: int, new_credits: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE platform_users SET credits=? WHERE id=?", (new_credits, uid))
    notify_db_write()


# â”€â”€ Applications CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def user_has_app_access(user_id: int, role: str, app_id: int) -> bool:
    if not app_id:
        return False
    if role == "superadmin":
        return True
    with get_conn() as conn:
        app = conn.execute("SELECT id, owner_user_id FROM applications WHERE id=?", (app_id,)).fetchone()
        if not app:
            return False
        if int(app["owner_user_id"]) == user_id:
            return True
        u = conn.execute("SELECT assigned_app_ids FROM platform_users WHERE id=?", (user_id,)).fetchone()
        if not u:
            return False
        assigned = str(u["assigned_app_ids"] or "").strip()
        if assigned:
            allowed = [int(x) for x in assigned.split(",") if x.strip().isdigit()]
            return int(app_id) in allowed
    return False


def get_user_accessible_app_ids(user_id: int, role: str) -> list[int]:
    with get_conn() as conn:
        if role == "superadmin":
            rows = conn.execute("SELECT id FROM applications").fetchall()
            return [int(r["id"]) for r in rows]
        u = conn.execute("SELECT assigned_app_ids FROM platform_users WHERE id=?", (user_id,)).fetchone()
        assigned = str(u["assigned_app_ids"] or "").strip() if u else ""
        owned = [int(r["id"]) for r in conn.execute("SELECT id FROM applications WHERE owner_user_id=?", (user_id,)).fetchall()]
        assigned_ids = [int(x) for x in assigned.split(",") if x.strip().isdigit()]
        return list(set(owned + assigned_ids))


def list_applications(owner_user_id: int, role: str, all_users: bool = False) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            rows = conn.execute(
                """SELECT a.*, u.username as owner_username, u.owner_id as owner_oid
                   FROM applications a JOIN platform_users u ON u.id=a.owner_user_id
                   ORDER BY a.id DESC""").fetchall()
        else:
            accessible_ids = get_user_accessible_app_ids(owner_user_id, role)
            if accessible_ids:
                placeholders = ",".join("?" for _ in accessible_ids)
                rows = conn.execute(
                    f"""SELECT a.*, u.username as owner_username, u.owner_id as owner_oid
                       FROM applications a JOIN platform_users u ON u.id=a.owner_user_id
                       WHERE a.id IN ({placeholders})
                       ORDER BY a.id DESC""", accessible_ids).fetchall()
            else:
                rows = []
        result = []
        for r in rows:
            d = dict(r)
            cnt = conn.execute("SELECT COUNT(*) as n FROM auth_credentials WHERE application_id=?", (d["id"],)).fetchone()
            d["credential_count"] = cnt["n"] if cnt else 0
            kcnt = conn.execute("SELECT COUNT(*) as n FROM license_keys WHERE application_id=?", (d["id"],)).fetchone()
            d["key_count"] = kcnt["n"] if kcnt else 0
            kused = conn.execute("SELECT COUNT(*) as n FROM license_keys WHERE application_id=? AND used=1", (d["id"],)).fetchone()
            d["used_key_count"] = kused["n"] if kused else 0
            d["available_key_count"] = max(0, d["key_count"] - d["used_key_count"])
            tcnt = conn.execute("SELECT COUNT(*) as n FROM app_team_members WHERE application_id=?", (d["id"],)).fetchone()
            d["team_count"] = tcnt["n"] if tcnt else 0
            result.append(d)
        return result


def get_app_live_counts(application_id: int) -> dict:
    """Return live user & license key counts for an application (used by webhook & Telegram logs)."""
    app_id = int(application_id or 0)
    with get_conn() as conn:
        u_row = conn.execute(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN active=1 AND (banned IS NULL OR banned='') THEN 1 ELSE 0 END) AS active,
                      SUM(CASE WHEN banned IS NOT NULL AND banned!='' THEN 1 ELSE 0 END) AS banned
               FROM auth_credentials WHERE application_id=?""",
            (app_id,),
        ).fetchone()
        k_row = conn.execute(
            """SELECT COUNT(*) AS total,
                      SUM(CASE WHEN used=1 THEN 1 ELSE 0 END) AS used,
                      SUM(CASE WHEN used=0 THEN 1 ELSE 0 END) AS avail
               FROM license_keys WHERE application_id=?""",
            (app_id,),
        ).fetchone()
    tu = int((u_row["total"] if u_row else 0) or 0)
    au = int((u_row["active"] if u_row else 0) or 0)
    bu = int((u_row["banned"] if u_row else 0) or 0)
    tk = int((k_row["total"] if k_row else 0) or 0)
    uk = int((k_row["used"] if k_row else 0) or 0)
    ak = int((k_row["avail"] if k_row else 0) or 0)
    return {
        "total_users": tu,
        "active_users": au,
        "banned_users": bu,
        "total_keys": tk,
        "used_keys": uk,
        "available_keys": ak,
        "combined_total": tu + tk,
    }


def create_application(*, owner_user_id: int, name: str, description: str = "", version: str = "1.0.0") -> dict:
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Application name is required.")
    with get_conn() as conn:
        dup = conn.execute(
            "SELECT id FROM applications WHERE owner_user_id=? AND lower(trim(name))=lower(?) LIMIT 1",
            (int(owner_user_id), clean_name),
        ).fetchone()
        if dup:
            raise ValueError(f"Application named '{clean_name}' already exists in your account.")
        app_id = gen_app_id()
        secret = gen_app_secret()
        cur = conn.execute(
            "INSERT INTO applications(owner_user_id,app_id,name,description,version,secret,created_at) VALUES(?,?,?,?,?,?,?)",
            (owner_user_id, app_id, clean_name, description, version, secret, ts_display()),
        )
        rid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM applications WHERE id=?", (rid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


get_application_by_id = None
def get_application(app_pk: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id=?", (app_pk,)).fetchone()
        return dict(row) if row else None

get_application_by_id = get_application

def get_application_by_app_id(app_id: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM applications WHERE app_id=?", (app_id,)).fetchone()
        return dict(row) if row else None


def delete_application(app_pk: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        if role != "superadmin":
            row = conn.execute("SELECT id FROM applications WHERE id=? AND owner_user_id=?", (app_pk, owner_user_id)).fetchone()
            if not row:
                return False
        conn.execute("DELETE FROM applications WHERE id=?", (app_pk,))
    notify_db_write()
    return True


def update_application_settings(app_pk: int, owner_user_id: int, role: str, **kwargs: Any) -> bool:
    with get_conn() as conn:
        app_row = conn.execute("SELECT id, owner_user_id FROM applications WHERE id=?", (app_pk,)).fetchone()
        if not app_row:
            return False
        if role != "superadmin" and int(app_row["owner_user_id"]) != int(owner_user_id):
            return False
        if "name" in kwargs:
            new_name = (kwargs.get("name") or "").strip()
            if not new_name:
                return False
            dup = conn.execute(
                "SELECT id FROM applications WHERE owner_user_id=? AND lower(trim(name))=lower(?) AND id!=? LIMIT 1",
                (int(app_row["owner_user_id"]), new_name, int(app_pk)),
            ).fetchone()
            if dup:
                raise ValueError(f"Application named '{new_name}' already exists in this account.")
            kwargs["name"] = new_name
        allowed = {"version", "description", "name", "download_link", "paused"}
        sets, vals = [], []
        for k, v in kwargs.items():
            if k in allowed:
                sets.append(f"{k}=?"); vals.append(v)
        if not sets:
            return True
        vals.append(app_pk)
        conn.execute(f"UPDATE applications SET {','.join(sets)} WHERE id=?", vals)
    notify_db_write()
    return True


def find_app_by_ownerid_and_name(ownerid: str, name: str) -> Optional[dict]:
    clean_owner = (ownerid or "").strip()
    clean_name = (name or "").strip()
    if not clean_owner or not clean_name:
        return None

    # Handle URL encoding if present
    if "%" in clean_name:
        import urllib.parse
        clean_name = urllib.parse.unquote_plus(clean_name).strip()

    with get_conn() as conn:
        row = conn.execute(
            """SELECT a.*, u.owner_id, u.username AS owner_username
               FROM applications a JOIN platform_users u ON u.id=a.owner_user_id
               WHERE (lower(trim(u.owner_id))=lower(?) OR a.app_id=? OR CAST(a.id AS TEXT)=? OR CAST(u.id AS TEXT)=?) 
                 AND (
                     lower(trim(a.name))=lower(?)
                     OR lower(trim(replace(a.name, '_', ' ')))=lower(trim(replace(?, '_', ' ')))
                 )
               ORDER BY a.id DESC""",
            (clean_owner, clean_owner, clean_owner, clean_owner, clean_name, clean_name),
        ).fetchone()
        return dict(row) if row else None


# â”€â”€ Auth Credentials CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def list_auth_credentials(owner_user_id: int, role: str, application_id: Optional[int] = None) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            if application_id:
                rows = conn.execute(
                    """SELECT c.*, a.name as app_name FROM auth_credentials c
                       JOIN applications a ON a.id=c.application_id
                       WHERE c.application_id=? ORDER BY c.id DESC""",
                    (application_id,)
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT c.*, a.name as app_name FROM auth_credentials c
                       JOIN applications a ON a.id=c.application_id
                       ORDER BY c.id DESC"""
                ).fetchall()
        else:
            accessible = get_user_accessible_app_ids(owner_user_id, role)
            if application_id:
                if application_id not in accessible:
                    return []
                rows = conn.execute(
                    """SELECT c.*, a.name as app_name FROM auth_credentials c
                       JOIN applications a ON a.id=c.application_id
                       WHERE c.application_id=? ORDER BY c.id DESC""",
                    (application_id,)
                ).fetchall()
            else:
                if not accessible:
                    return []
                placeholders = ",".join("?" for _ in accessible)
                rows = conn.execute(
                    f"""SELECT c.*, a.name as app_name FROM auth_credentials c
                       JOIN applications a ON a.id=c.application_id
                       WHERE c.application_id IN ({placeholders}) ORDER BY c.id DESC""",
                    accessible
                ).fetchall()
        return [dict(r) for r in rows]


def create_auth_credential(*, owner_user_id: int, application_id: int, username: str,
                            password: str, days: int, hwid: str = "none", notes: str = "") -> int:
    expires_at = add_days(days)
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO auth_credentials(owner_user_id,application_id,username,password,days,hwid,notes,active,created_at,expires_at)
               VALUES(?,?,?,?,?,?,?,1,?,?)""",
            (owner_user_id, application_id, username, password, days, hwid, notes, ts_display(), expires_at),
        )
        res = int(cur.lastrowid)
    notify_db_write()
    return res


def toggle_auth_credential(cred_id: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM auth_credentials WHERE id=?", (cred_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        new_active = 0 if int(row["active"]) else 1
        conn.execute("UPDATE auth_credentials SET active=? WHERE id=?", (new_active, cred_id))
    notify_db_write()
    return True


def extend_auth_credential(cred_id: int, owner_user_id: int, role: str, extra_days: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM auth_credentials WHERE id=?", (cred_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        cur_exp = row["expires_at"]
        base_dt = datetime.utcnow()
        if cur_exp:
            for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M", "%Y-%m-%dT%H:%M:%SZ"):
                try:
                    dt = datetime.strptime(str(cur_exp), fmt)
                    if dt > base_dt:
                        base_dt = dt
                    break
                except ValueError:
                    continue
        new_dt = base_dt + timedelta(days=int(extra_days))
        new_expires = new_dt.strftime("%d/%m/%Y")
        new_days = max(0, int(row["days"] or 0) + int(extra_days))
        conn.execute("UPDATE auth_credentials SET expires_at=?, days=? WHERE id=?", (new_expires, new_days, cred_id))
    notify_db_write()
    return True


def ban_auth_credential(cred_id: int, owner_user_id: int, role: str, reason: str = "") -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM auth_credentials WHERE id=?", (cred_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        banned_val = reason if reason else ts_display()
        if row["banned"]:
            conn.execute("UPDATE auth_credentials SET banned=NULL, active=1 WHERE id=?", (cred_id,))
        else:
            conn.execute("UPDATE auth_credentials SET banned=?, active=0 WHERE id=?", (banned_val, cred_id))
    notify_db_write()
    return True


def delete_auth_credential(cred_id: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM auth_credentials WHERE id=?", (cred_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        conn.execute("DELETE FROM auth_credentials WHERE id=?", (cred_id,))
    notify_db_write()
    return True


def get_credential_by_login(application_id: int, username: str, password: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM auth_credentials WHERE application_id=? AND username=? AND password=?",
            (application_id, username, password),
        ).fetchone()
        return dict(row) if row else None


def get_credential_by_username(application_id: int, username: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM auth_credentials WHERE application_id=? AND username=?",
            (application_id, username),
        ).fetchone()
        return dict(row) if row else None


def update_credential_hwid(cred_id: int, hwid: str) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE auth_credentials SET hwid=? WHERE id=?", (hwid, cred_id))
    notify_db_write()


# â”€â”€ License Keys CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def list_license_keys(owner_user_id: Optional[int] = None, role: str = "", application_id: Optional[int] = None) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            if application_id:
                rows = conn.execute("SELECT * FROM license_keys WHERE application_id=? ORDER BY id DESC", (application_id,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM license_keys ORDER BY id DESC").fetchall()
        else:
            accessible = get_user_accessible_app_ids(owner_user_id or 0, role)
            if application_id:
                if application_id not in accessible:
                    return []
                rows = conn.execute("SELECT * FROM license_keys WHERE application_id=? ORDER BY id DESC", (application_id,)).fetchall()
            else:
                if not accessible:
                    return []
                placeholders = ",".join("?" for _ in accessible)
                rows = conn.execute(
                    f"SELECT * FROM license_keys WHERE application_id IN ({placeholders}) ORDER BY id DESC", accessible).fetchall()
        return [dict(r) for r in rows]


def create_license_key(*, owner_user_id: int, application_id: int = 0, key_type: str = "standard",
                       assigned_to: str = "", days: int = 30, notes: str = "",
                       mask: str = "", uppercase: bool = True, lowercase: bool = False,
                       numbers: bool = True, hwid_lock: int = 1) -> dict:
    kv = gen_license_key(mask=mask, uppercase=uppercase, lowercase=lowercase, numbers=numbers)
    expires_at = add_days(days)
    hl_flag = 1 if int(hwid_lock or 0) else 0
    with get_conn() as conn:
        # Ensure unique key
        while conn.execute("SELECT 1 FROM license_keys WHERE key_value=?", (kv,)).fetchone():
            kv = gen_license_key(mask=mask, uppercase=uppercase, lowercase=lowercase, numbers=numbers)
        cur = conn.execute(
            """INSERT INTO license_keys(owner_user_id,application_id,key_value,key_type,assigned_to,days,notes,used,paused,hwid_lock,created_at,expires_at)
               VALUES(?,?,?,?,?,?,?,0,0,?,?,?)""",
            (owner_user_id, application_id, kv, key_type, assigned_to, days, notes, hl_flag, ts_display(), expires_at),
        )
        rid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM license_keys WHERE id=?", (rid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def set_license_key_paused(key_id: int, paused: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE license_keys SET paused=? WHERE id=?", (1 if int(paused) else 0, int(key_id)))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def set_auth_credential_active(cred_id: int, active: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE auth_credentials SET active=? WHERE id=?", (1 if int(active) else 0, int(cred_id)))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def delete_license_key(key_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM license_keys WHERE id=?", (key_id,))
    notify_db_write()


def get_license_key_by_value(key_value: str, owner_user_id: Optional[int] = None) -> Optional[dict]:
    with get_conn() as conn:
        if owner_user_id is not None:
            row = conn.execute(
                "SELECT * FROM license_keys WHERE key_value=? AND owner_user_id=?",
                (key_value, owner_user_id),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM license_keys WHERE key_value=?",
                (key_value,),
            ).fetchone()
        return dict(row) if row else None


def mark_key_used(key_id: int, assigned_to: str) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE license_keys SET used=1, assigned_to=? WHERE id=?", (assigned_to, key_id))
    notify_db_write()


def extend_license_key(key_id: int, owner_user_id: int, role: str, extra_days: int) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM license_keys WHERE id=?", (key_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        cur_exp = row["expires_at"]
        base_dt = datetime.utcnow()
        if cur_exp:
            for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
                try:
                    dt = datetime.strptime(str(cur_exp), fmt)
                    if dt > base_dt:
                        base_dt = dt
                    break
                except ValueError:
                    continue
        new_dt = base_dt + timedelta(days=int(extra_days))
        new_expires = new_dt.strftime("%d/%m/%Y")
        new_days = max(0, int(row["days"] or 0) + int(extra_days))
        conn.execute("UPDATE license_keys SET expires_at=?, days=? WHERE id=?", (new_expires, new_days, key_id))
    notify_db_write()
    return True


# â”€â”€ Webhooks CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def list_webhooks(owner_user_id: int, role: str, application_id: int | None = None) -> list[dict]:
    with get_conn() as conn:
        if application_id is not None:
            rows = conn.execute(
                """SELECT w.*, a.name as app_name FROM webhooks w
                   LEFT JOIN applications a ON a.id=w.application_id
                   WHERE (w.application_id=? OR w.application_id=0 OR w.application_id IS NULL)
                   ORDER BY w.id DESC""",
                (int(application_id),),
            ).fetchall()
        elif role == "superadmin":
            rows = conn.execute(
                """SELECT w.*, a.name as app_name FROM webhooks w
                   LEFT JOIN applications a ON a.id=w.application_id
                   ORDER BY w.id DESC"""
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT w.*, a.name as app_name FROM webhooks w
                   LEFT JOIN applications a ON a.id=w.application_id
                   WHERE w.owner_user_id=? ORDER BY w.id DESC""",
                (owner_user_id,),
            ).fetchall()
        return [dict(r) for r in rows]


def list_active_webhooks_for_app(application_id: int) -> list[dict]:
    """Webhooks that should receive events for a specific application (or global)."""
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT * FROM webhooks 
               WHERE (application_id=? OR application_id=0 OR application_id IS NULL) 
                 AND active=1 
               ORDER BY id ASC""",
            (int(application_id),),
        ).fetchall()
        return [dict(r) for r in rows]


def get_webhook(wh_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM webhooks WHERE id=?", (int(wh_id),)).fetchone()
        return dict(row) if row else None


def create_webhook(*, owner_user_id: int, url: str, events: str, secret: str = "",
                   application_id: int = 0) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO webhooks(owner_user_id,application_id,url,events,secret,active,created_at,last_trigger)
               VALUES(?,?,?,?,?,1,?,NULL)""",
            (owner_user_id, int(application_id or 0), url, events, secret, ts_display()),
        )
        res = int(cur.lastrowid)
    notify_db_write()
    return res


def touch_webhook(wh_id: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE webhooks SET last_trigger=? WHERE id=?", (ts_display(), int(wh_id)))


def toggle_webhook(wh_id: int, active: bool) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE webhooks SET active=? WHERE id=?", (1 if active else 0, int(wh_id)))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def delete_webhook(wh_id: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM webhooks WHERE id=?", (wh_id,)).fetchone()
        if not row:
            return False
        if role != "superadmin" and int(row["owner_user_id"]) != owner_user_id:
            return False
        conn.execute("DELETE FROM webhooks WHERE id=?", (wh_id,))
    notify_db_write()
    return True


# â”€â”€ API Keys (Developer & External Websites) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def gen_developer_api_key() -> str:
    return "elite_" + secrets.token_hex(20)


def list_developer_api_keys(owner_user_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT k.*, a.name AS app_name 
               FROM api_keys k 
               LEFT JOIN applications a ON a.id = k.application_id 
               WHERE k.owner_user_id = ? AND k.active = 1 
               ORDER BY k.id DESC""",
            (owner_user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def create_developer_api_key(owner_user_id: int, application_id: Optional[int] = None, name: str = "Master API Key") -> dict:
    key_val = gen_developer_api_key()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO api_keys(owner_user_id, application_id, key_value, language, active, created_at)
               VALUES(?, ?, ?, ?, 1, ?)""",
            (owner_user_id, application_id, key_val, name, ts_display())
        )
        row = conn.execute("SELECT * FROM api_keys WHERE id=?", (cur.lastrowid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def delete_developer_api_key(key_id: int, owner_user_id: int, role: str = "") -> bool:
    with get_conn() as conn:
        if role == "superadmin":
            conn.execute("DELETE FROM api_keys WHERE id=?", (key_id,))
        else:
            conn.execute("DELETE FROM api_keys WHERE id=? AND owner_user_id=?", (key_id, owner_user_id))
    notify_db_write()
    return True


def get_or_create_app_api_key(owner_user_id: int, application_id: int) -> dict:
    """Fetch or generate a dedicated active REST API key for this specific application."""
    with get_conn() as conn:
        row = conn.execute(
            """SELECT k.*, a.name AS app_name 
               FROM api_keys k 
               LEFT JOIN applications a ON a.id = k.application_id 
               WHERE k.owner_user_id = ? AND k.application_id = ? AND k.active = 1 
               ORDER BY k.id DESC LIMIT 1""",
            (owner_user_id, application_id)
        ).fetchone()
        if row:
            return dict(row)

    key_val = gen_developer_api_key()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO api_keys(owner_user_id, application_id, key_value, language, active, created_at)
               VALUES(?, ?, ?, 'REST API', 1, ?)""",
            (owner_user_id, application_id, key_val, ts_display())
        )
        row = conn.execute(
            """SELECT k.*, a.name AS app_name 
               FROM api_keys k 
               LEFT JOIN applications a ON a.id = k.application_id 
               WHERE k.id = ?""",
            (cur.lastrowid,)
        ).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def regenerate_app_api_key(owner_user_id: int, application_id: int) -> dict:
    """Deactivate existing keys for this application and generate a fresh REST API key."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE api_keys SET active = 0 WHERE owner_user_id = ? AND application_id = ?",
            (owner_user_id, application_id)
        )
    key_val = gen_developer_api_key()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO api_keys(owner_user_id, application_id, key_value, language, active, created_at)
               VALUES(?, ?, ?, 'REST API', 1, ?)""",
            (owner_user_id, application_id, key_val, ts_display())
        )
        row = conn.execute(
            """SELECT k.*, a.name AS app_name 
               FROM api_keys k 
               LEFT JOIN applications a ON a.id = k.application_id 
               WHERE k.id = ?""",
            (cur.lastrowid,)
        ).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def authenticate_api_key(token: str) -> Optional[dict]:
    """Verify an API key or Owner ID provided by an external website."""
    if not token:
        return None
    token = token.strip()
    with get_conn() as conn:
        # 1. Try matching explicit api_keys table
        alt_token1 = token.replace("ex_live_", "elite_")
        alt_token2 = token.replace("elite_", "ex_live_")
        row = conn.execute(
            """SELECT k.*, u.username, u.role, u.credits, u.owner_id AS user_owner_id,
                      a.name AS app_name, a.secret AS app_secret, a.version AS app_version
               FROM api_keys k
               JOIN platform_users u ON u.id = k.owner_user_id
               LEFT JOIN applications a ON a.id = k.application_id
               WHERE (k.key_value = ? OR k.key_value = ? OR k.key_value = ?) AND k.active = 1""",
            (token, alt_token1, alt_token2)
        ).fetchone()
        if row:
            # Update last used timestamp
            conn.execute("UPDATE api_keys SET last_used = ? WHERE id = ?", (ts_display(), row["id"]))
            return dict(row)

        # 2. Try matching platform_users.owner_id
        user_row = conn.execute(
            """SELECT id, username, role, credits, owner_id AS user_owner_id 
               FROM platform_users 
               WHERE owner_id = ?""",
            (token,)
        ).fetchone()
        if user_row:
            d = dict(user_row)
            d["owner_user_id"] = d["id"]
            d["application_id"] = None
            return d

    return None


def get_or_create_api_key(owner_user_id: int, application_id: int, language: str) -> str:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT key_value FROM api_keys WHERE owner_user_id=? AND application_id=? AND language=? AND active=1",
            (owner_user_id, application_id, language),
        ).fetchone()
        if row:
            return str(row["key_value"])
    kv = gen_api_key()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO api_keys(owner_user_id,application_id,key_value,language,active,created_at) VALUES(?,?,?,?,1,?)",
            (owner_user_id, application_id, kv, language, ts_display()),
        )
    return kv


# â”€â”€ is_expired helper â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def is_expired(value: Optional[str]) -> bool:
    if not value:
        return False
    raw = str(value).strip()
    if not raw or raw.lower() == "lifetime":
        return False
    for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(raw[:19], fmt)
            return dt < datetime.utcnow()
        except ValueError:
            continue
    return False


# â”€â”€ App Team Members CRUD â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def list_app_team_members(application_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, application_id, owner_user_id, username, role_title, permissions, created_at FROM app_team_members WHERE application_id=? ORDER BY id DESC",
            (application_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_team_member_by_username(username: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM app_team_members WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def get_team_member_by_id(member_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM app_team_members WHERE id=?", (member_id,)).fetchone()
        return dict(row) if row else None


def create_app_team_member(*, application_id: int, owner_user_id: int, username: str, password_hash: str, role_title: str = "Developer", permissions: str = "users,keys,docs") -> dict:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO app_team_members(application_id, owner_user_id, username, password_hash, role_title, permissions, created_at)
               VALUES(?,?,?,?,?,?,?)""",
            (application_id, owner_user_id, username, password_hash, role_title, permissions, ts_display())
        )
        rid = int(cur.lastrowid)
        row = conn.execute("SELECT id, application_id, owner_user_id, username, role_title, permissions, created_at FROM app_team_members WHERE id=?", (rid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def update_app_team_member(member_id: int, *, password_hash: Optional[str] = None, role_title: Optional[str] = None, permissions: Optional[str] = None) -> bool:
    with get_conn() as conn:
        updates = []
        params = []
        if password_hash is not None and password_hash:
            updates.append("password_hash=?")
            params.append(password_hash)
        if role_title is not None:
            updates.append("role_title=?")
            params.append(role_title)
        if permissions is not None:
            updates.append("permissions=?")
            params.append(permissions)
        if not updates:
            return False
        params.append(member_id)
        conn.execute(f"UPDATE app_team_members SET {', '.join(updates)} WHERE id=?", params)
    notify_db_write()
    return True


def delete_app_team_member(member_id: int) -> bool:
    with get_conn() as conn:
        conn.execute("DELETE FROM app_team_members WHERE id=?", (member_id,))
    notify_db_write()
    return True


def list_owner_team_members(owner_user_id: int, role: str) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            rows = conn.execute(
                "SELECT id, application_id, owner_user_id, username, role_title, permissions, assigned_app_ids, created_at FROM app_team_members ORDER BY id DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, application_id, owner_user_id, username, role_title, permissions, assigned_app_ids, created_at FROM app_team_members WHERE owner_user_id=? ORDER BY id DESC",
                (owner_user_id,)
            ).fetchall()
        return [dict(r) for r in rows]


def create_team_member(*, owner_user_id: int, username: str, password_hash: str, role_title: str = "Developer", permissions: str = "users,keys,docs", assigned_app_ids: str = "all", application_id: int = 0) -> dict:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO app_team_members(application_id, owner_user_id, username, password_hash, role_title, permissions, assigned_app_ids, created_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (application_id, owner_user_id, username, password_hash, role_title, permissions, assigned_app_ids, ts_display())
        )
        rid = int(cur.lastrowid)
        row = conn.execute("SELECT id, application_id, owner_user_id, username, role_title, permissions, assigned_app_ids, created_at FROM app_team_members WHERE id=?", (rid,)).fetchone()
        res = dict(row)
    notify_db_write()
    return res


def update_team_member(member_id: int, *, password_hash: Optional[str] = None, role_title: Optional[str] = None, permissions: Optional[str] = None, assigned_app_ids: Optional[str] = None) -> bool:
    with get_conn() as conn:
        updates = []
        params = []
        if password_hash is not None and password_hash:
            updates.append("password_hash=?")
            params.append(password_hash)
        if role_title is not None:
            updates.append("role_title=?")
            params.append(role_title)
        if permissions is not None:
            updates.append("permissions=?")
            params.append(permissions)
        if assigned_app_ids is not None:
            updates.append("assigned_app_ids=?")
            params.append(assigned_app_ids)
        if not updates:
            return False
        params.append(member_id)
        conn.execute(f"UPDATE app_team_members SET {', '.join(updates)} WHERE id=?", params)
    notify_db_write()
    return True


def delete_team_member(member_id: int) -> bool:
    with get_conn() as conn:
        conn.execute("DELETE FROM app_team_members WHERE id=?", (member_id,))
    notify_db_write()
    return True


# â”€â”€ Application Files (DLLs, EXEs, Loaders, Configs) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def create_app_file(
    *,
    owner_user_id: int,
    application_id: int,
    filename: str,
    stored_filename: str,
    file_size: int,
    file_type: str = "",
    file_id: Optional[str] = None,
    is_public: int = 1,
) -> dict:
    if not file_id:
        file_id = "f_" + secrets.token_hex(6)
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO app_files (
                owner_user_id, application_id, file_id, filename,
                stored_filename, file_size, file_type, download_count,
                is_public, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
            (
                owner_user_id,
                application_id,
                file_id,
                filename,
                stored_filename,
                file_size,
                file_type,
                is_public,
                ts_display(),
            ),
        )
    return get_app_file_by_file_id(file_id)


def list_user_files(owner_user_id: int, role: str) -> list[dict]:
    with get_conn() as conn:
        query = """
            SELECT f.*, COALESCE(a.name, 'Unknown App') AS app_name
            FROM app_files f
            LEFT JOIN applications a ON f.application_id = a.id
            WHERE f.owner_user_id = ?
            ORDER BY f.id DESC
        """
        rows = conn.execute(query, (owner_user_id,)).fetchall()
        return [dict(r) for r in rows]


def list_app_files(application_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM app_files WHERE application_id=? ORDER BY id DESC",
            (application_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_app_file_by_id(file_id_num: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM app_files WHERE id=?",
            (file_id_num,),
        ).fetchone()
        return dict(row) if row else None


def get_app_file_by_file_id(file_id: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM app_files WHERE file_id=?",
            (file_id,),
        ).fetchone()
        return dict(row) if row else None


def increment_file_downloads(file_id: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE app_files SET download_count = download_count + 1 WHERE file_id=?",
            (file_id,),
        )


def delete_app_file(file_id_num: int) -> Optional[dict]:
    file_info = get_app_file_by_id(file_id_num)
    if not file_info:
        return None
    with get_conn() as conn:
        conn.execute("DELETE FROM app_files WHERE id=?", (file_id_num,))
    notify_db_write()
    return file_info


# â”€â”€ Discord Bot Configuration â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def get_discord_bot_config(owner_user_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM discord_bot_config WHERE owner_user_id=?",
            (owner_user_id,),
        ).fetchone()
        if row:
            d = dict(row)
            for col in ("channel_id", "public_key", "application_id", "bot_name"):
                if col not in d or d[col] is None:
                    d[col] = ""
            return d
        return {
            "owner_user_id": owner_user_id,
            "bot_token": "",
            "guild_id": "",
            "role_id": "",
            "channel_id": "",
            "public_key": "",
            "application_id": "",
            "bot_name": "",
            "bot_prefix": "!",
            "is_enabled": 0,
            "activity_status": "ELITE AUTH v2.0",
            "created_at": ts_display(),
            "updated_at": ts_display(),
        }


def get_discord_bot_config_by_app_id(application_id: str) -> Optional[dict]:
    aid = (application_id or "").strip()
    if not aid:
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM discord_bot_config WHERE application_id=? LIMIT 1",
            (aid,),
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        for col in ("channel_id", "public_key", "application_id", "bot_name"):
            if col not in d or d[col] is None:
                d[col] = ""
        return d


def save_discord_bot_config(
    *,
    owner_user_id: int,
    bot_token: str,
    guild_id: str = "",
    role_id: str = "",
    channel_id: str = "",
    bot_prefix: str = "!",
    is_enabled: int = 0,
    activity_status: str = "ELITE AUTH v2.0",
    public_key: Optional[str] = None,
    application_id: Optional[str] = None,
    bot_name: Optional[str] = None,
) -> dict:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM discord_bot_config WHERE owner_user_id=?",
            (owner_user_id,),
        ).fetchone()
        old = dict(existing) if existing else {}
        pk = (old.get("public_key") or "") if public_key is None else (public_key or "").strip()
        aid = (old.get("application_id") or "") if application_id is None else (application_id or "").strip()
        bname = (old.get("bot_name") or "") if bot_name is None else (bot_name or "").strip()
        now = ts_display()
        if existing:
            conn.execute(
                """UPDATE discord_bot_config SET
                   bot_token=?, guild_id=?, role_id=?, channel_id=?, bot_prefix=?,
                   is_enabled=?, activity_status=?, public_key=?, application_id=?, bot_name=?, updated_at=?
                   WHERE owner_user_id=?""",
                (bot_token, guild_id, role_id, channel_id, bot_prefix, is_enabled, activity_status, pk, aid, bname, now, owner_user_id),
            )
        else:
            conn.execute(
                """INSERT INTO discord_bot_config (
                   owner_user_id, bot_token, guild_id, role_id, channel_id, bot_prefix,
                   is_enabled, activity_status, public_key, application_id, bot_name, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (owner_user_id, bot_token, guild_id, role_id, channel_id, bot_prefix, is_enabled, activity_status, pk, aid, bname, now, now),
            )
    notify_db_write()
    return get_discord_bot_config(owner_user_id)


# ── Official ELITE AUTH Discord Bot + Multi-App Seller API + 6-Month Promo ──────

_GMAIL_RE = None


def _mask_secret_key(raw: str) -> str:
    s = (raw or "").strip()
    if len(s) <= 8:
        return "••••••••" if s else ""
    return f"{s[:6]}••••••••{s[-4:]}"


def get_official_discord_settings() -> dict:
    """Return Official ELITE AUTH Discord Server + Bot settings."""
    _ensure_settings_cache()
    client_id = ((_SETTINGS_CACHE.get("official_discord_bot_client_id") or "") or "1578885162849140886").strip()
    inv_url = (_SETTINGS_CACHE.get("official_discord_bot_invite_url") or "").strip()
    if not inv_url and client_id:
        inv_url = f"https://discord.com/oauth2/authorize?client_id={client_id}&permissions=8&integration_type=0&scope=bot%20applications.commands"
    worker_secret = (_SETTINGS_CACHE.get("official_discord_worker_secret") or "").strip()
    if not worker_secret:
        worker_secret = secrets.token_urlsafe(32)
        set_setting("official_discord_worker_secret", worker_secret)
    promo_role_id = (_SETTINGS_CACHE.get("official_discord_promo_role_id") or "").strip()
    if not promo_role_id and (_SETTINGS_CACHE.get("official_discord_promo_role_seeded") or "") != "1":
        promo_role_id = DEFAULT_PROMO_ROLE_ID
        set_setting("official_discord_promo_role_id", promo_role_id)
        set_setting("official_discord_promo_role_seeded", "1")
    bot_token = (
        (_SETTINGS_CACHE.get("official_discord_bot_token") or "").strip()
        or (os.environ.get("DISCORD_BOT_TOKEN") or "").strip()
        or (os.environ.get("ELITE_DISCORD_BOT_TOKEN") or "").strip()
    )
    return {
        "server_invite": (_SETTINGS_CACHE.get("official_discord_server_invite") or "https://discord.gg/FaGsjCRHfZ").strip(),
        "bot_token": bot_token,
        "bot_client_id": client_id,
        "bot_public_key": (_SETTINGS_CACHE.get("official_discord_bot_public_key") or "").strip(),
        "bot_name": (_SETTINGS_CACHE.get("official_discord_bot_name") or "ELITE AUTH Official").strip(),
        "bot_invite_url": inv_url,
        "guild_id": ((_SETTINGS_CACHE.get("official_discord_guild_id") or "") or "1578812379578372209").strip(),
        "promo_channel_id": ((_SETTINGS_CACHE.get("official_discord_promo_channel_id") or "") or "1578914696059289632").strip(),
        "promo_role_id": promo_role_id,
        "promo_enabled": (_SETTINGS_CACHE.get("official_discord_promo_enabled") or "1").strip().lower() in ("1", "true", "yes", "on"),
        "promo_plan": "Developer" if (_SETTINGS_CACHE.get("official_discord_promo_plan") or "Seller").strip().lower() == "developer" else "Seller",
        "promo_days": max(1, min(3650, int((_SETTINGS_CACHE.get("official_discord_promo_days") or "180").strip() or "180"))),
        "bot_enabled": (_SETTINGS_CACHE.get("official_discord_bot_enabled") or "1").strip() == "1",
        "last_message_id": (_SETTINGS_CACHE.get("official_discord_last_message_id") or "").strip(),
        "worker_secret": worker_secret,
    }


def save_official_discord_settings(data: dict) -> dict:
    """Persist Owner-only Official ELITE AUTH Discord Bot settings."""
    curr = get_official_discord_settings()
    if "server_invite" in data:
        set_setting("official_discord_server_invite", (data.get("server_invite") or "https://discord.gg/FaGsjCRHfZ").strip())
    if "bot_token" in data:
        tok = (data.get("bot_token") or "").strip()
        if tok and "••" not in tok:
            set_setting("official_discord_bot_token", tok)
    if "bot_client_id" in data:
        set_setting("official_discord_bot_client_id", (data.get("bot_client_id") or "").strip())
    if "bot_public_key" in data:
        set_setting("official_discord_bot_public_key", (data.get("bot_public_key") or "").strip())
    if "bot_name" in data:
        set_setting("official_discord_bot_name", (data.get("bot_name") or "ELITE AUTH Official").strip())
    if "bot_invite_url" in data:
        set_setting("official_discord_bot_invite_url", (data.get("bot_invite_url") or "").strip())
    if "guild_id" in data:
        set_setting("official_discord_guild_id", (data.get("guild_id") or "").strip())
    if "promo_channel_id" in data:
        set_setting("official_discord_promo_channel_id", (data.get("promo_channel_id") or "").strip())
    if "promo_role_id" in data:
        set_setting("official_discord_promo_role_id", (data.get("promo_role_id") or "").strip())
        set_setting("official_discord_promo_role_seeded", "1")
    if "promo_enabled" in data:
        set_setting("official_discord_promo_enabled", "1" if data.get("promo_enabled") else "0")
    if "promo_plan" in data:
        pl = "Developer" if str(data.get("promo_plan") or "").strip().lower() == "developer" else "Seller"
        set_setting("official_discord_promo_plan", pl)
    if "promo_days" in data:
        try:
            pd = max(1, min(3650, int(data.get("promo_days") or 180)))
        except Exception:
            pd = 180
        set_setting("official_discord_promo_days", str(pd))
    if "bot_enabled" in data:
        set_setting("official_discord_bot_enabled", "1" if data.get("bot_enabled") else "0")
    if "last_message_id" in data:
        set_setting("official_discord_last_message_id", (data.get("last_message_id") or "").strip())
    if data.get("rotate_worker_secret"):
        set_setting("official_discord_worker_secret", secrets.token_urlsafe(32))
    elif not curr.get("worker_secret"):
        set_setting("official_discord_worker_secret", secrets.token_urlsafe(32))
    return get_official_discord_settings()


def get_promo_whitelist_ids() -> list[str]:
    """Return list of Discord User IDs whitelisted by Owner for unlimited promo testing claims."""
    _ensure_settings_cache()
    if (_SETTINGS_CACHE.get("official_discord_promo_whitelist_seeded") or "") != "1":
        _ensure_official_promo_defaults()
    raw = (get_setting("official_discord_promo_whitelist", "") or "").strip()
    if not raw:
        return []
    out: list[str] = []
    seen: set[str] = set()
    for part in raw.replace("\n", ",").split(","):
        did = part.strip()
        if did.isdigit() and did not in seen:
            seen.add(did)
            out.append(did)
    return out


def add_promo_whitelist_id(discord_user_id: str) -> list[str]:
    did = (discord_user_id or "").strip()
    if not did.isdigit():
        raise ValueError("Discord User ID must contain digits only.")
    curr = get_promo_whitelist_ids()
    if did not in curr:
        curr.append(did)
        set_setting("official_discord_promo_whitelist", ",".join(curr))
    set_setting("official_discord_promo_whitelist_seeded", "1")
    return curr


def remove_promo_whitelist_id(discord_user_id: str) -> list[str]:
    did = (discord_user_id or "").strip()
    curr = [x for x in get_promo_whitelist_ids() if x != did]
    set_setting("official_discord_promo_whitelist", ",".join(curr))
    set_setting("official_discord_promo_whitelist_seeded", "1")
    return curr


def resolve_seller_api_app(seller_api_key: str) -> tuple[bool, str, Optional[dict]]:
    """Validate a Seller API Key and resolve its target ELITE AUTH application."""
    key_clean = (seller_api_key or "").strip()
    if not key_clean:
        return False, "Seller API key is required.", None
    ctx = authenticate_api_key(key_clean)
    if not ctx:
        return False, "Invalid or inactive Seller API key.", None
    owner_uid = int(ctx["owner_user_id"])
    sub = evaluate_user_subscription(owner_uid, auto_pause=True)
    if sub.get("is_expired"):
        return False, "Seller account subscription has expired.", None
    if not sub.get("seller_api_active"):
        return False, "This account does not have an active Seller Plan / Seller API access.", None

    app_id = ctx.get("application_id")
    app_row = None
    if app_id:
        app_row = get_application_by_id(int(app_id))
    else:
        owner_user = get_platform_user_by_id(owner_uid)
        apps = list_applications(owner_uid, (owner_user or {}).get("role") or "admin")
        if apps:
            app_row = apps[0]
    if not app_row:
        return False, "No application linked to this Seller API key. Create an application or use an App Seller API key.", None
    if int(app_row.get("paused") or 0):
        return False, f"Application '{app_row['name']}' is currently paused.", None
    return True, "Valid Seller API key", {
        "owner_user_id": int(app_row["owner_user_id"]),
        "application_id": int(app_row["id"]),
        "app_name": app_row["name"],
        "seller_api_key": key_clean,
    }


def add_discord_managed_app(
    *,
    custom_name: str,
    seller_api_key: str,
    platform_user_id: int = 0,
    discord_user_id: str = "",
    guild_id: str = "",
) -> tuple[bool, str, Optional[dict]]:
    """Register or update a custom-named Seller API application for Discord Bot keygen/management."""
    cname = (custom_name or "").strip()[:64]
    if not cname:
        return False, "Application display name is required.", None
    ok, msg, resolved = resolve_seller_api_app(seller_api_key)
    if not ok or not resolved:
        return False, msg, None

    p_uid = int(platform_user_id or 0)
    d_uid = (discord_user_id or "").strip()
    g_id = (guild_id or "").strip()
    now = ts_display()

    with get_conn() as conn:
        if g_id:
            existing = conn.execute(
                "SELECT id FROM discord_managed_apps WHERE guild_id=? AND lower(custom_name)=lower(?)",
                (g_id, cname),
            ).fetchone()
        elif p_uid > 0:
            existing = conn.execute(
                "SELECT id FROM discord_managed_apps WHERE platform_user_id=? AND lower(custom_name)=lower(?)",
                (p_uid, cname),
            ).fetchone()
        elif d_uid:
            existing = conn.execute(
                "SELECT id FROM discord_managed_apps WHERE discord_user_id=? AND lower(custom_name)=lower(?)",
                (d_uid, cname),
            ).fetchone()
        else:
            existing = None

        if existing:
            conn.execute(
                """UPDATE discord_managed_apps
                   SET custom_name=?, seller_api_key=?, application_id=?, owner_user_id=?, guild_id=?, discord_user_id=?, updated_at=?
                   WHERE id=?""",
                (cname, resolved["seller_api_key"], resolved["application_id"], resolved["owner_user_id"], g_id, d_uid, now, int(existing["id"])),
            )
            entry_id = int(existing["id"])
        else:
            cur = conn.execute(
                """INSERT INTO discord_managed_apps
                   (platform_user_id, discord_user_id, guild_id, custom_name, seller_api_key, application_id, owner_user_id, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (p_uid, d_uid, g_id, cname, resolved["seller_api_key"], resolved["application_id"], resolved["owner_user_id"], now, now),
            )
            entry_id = int(cur.lastrowid)
    notify_db_write()
    if g_id:
        # Auto-select first added application on this guild if none selected yet
        gs = get_discord_guild_settings(g_id)
        if not int(gs.get("active_managed_app_id") or 0):
            set_discord_guild_active_app(g_id, entry_id, actor_discord_id=d_uid)
    items = list_discord_managed_apps(platform_user_id=p_uid, discord_user_id=d_uid, guild_id=g_id)
    created = next((x for x in items if int(x["id"]) == entry_id), None)
    return True, f"Application '{cname}' linked via Seller API ({resolved['app_name']}).", created


def _format_managed_app_row(row: Any, include_secret: bool = False) -> dict:
    d = dict(row)
    raw_k = d.get("seller_api_key") or ""
    d["seller_api_key_masked"] = _mask_secret_key(raw_k)
    if not include_secret:
        d.pop("seller_api_key", None)
    return d


def get_discord_guild_settings(guild_id: str) -> dict:
    g_id = (guild_id or "").strip()
    if not g_id:
        return {"guild_id": "", "allowed_channel_id": "", "active_managed_app_id": 0, "configured_by_discord_id": ""}
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM discord_guild_settings WHERE guild_id=?", (g_id,)).fetchone()
        if row:
            return dict(row)
    return {"guild_id": g_id, "allowed_channel_id": "", "active_managed_app_id": 0, "configured_by_discord_id": ""}


def set_discord_guild_channel(guild_id: str, channel_id: str, actor_discord_id: str = "") -> dict:
    g_id = (guild_id or "").strip()
    c_id = (channel_id or "").strip()
    now = ts_display()
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM discord_guild_settings WHERE guild_id=?", (g_id,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE discord_guild_settings SET allowed_channel_id=?, configured_by_discord_id=?, updated_at=? WHERE guild_id=?",
                (c_id, actor_discord_id, now, g_id),
            )
        else:
            conn.execute(
                """INSERT INTO discord_guild_settings (guild_id, allowed_channel_id, active_managed_app_id, configured_by_discord_id, updated_at)
                   VALUES (?, ?, 0, ?, ?)""",
                (g_id, c_id, actor_discord_id, now),
            )
    notify_db_write()
    return get_discord_guild_settings(g_id)


def set_discord_guild_active_app(guild_id: str, managed_app_id: int, actor_discord_id: str = "") -> dict:
    g_id = (guild_id or "").strip()
    mid = int(managed_app_id or 0)
    now = ts_display()
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM discord_guild_settings WHERE guild_id=?", (g_id,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE discord_guild_settings SET active_managed_app_id=?, configured_by_discord_id=?, updated_at=? WHERE guild_id=?",
                (mid, actor_discord_id, now, g_id),
            )
        else:
            conn.execute(
                """INSERT INTO discord_guild_settings (guild_id, allowed_channel_id, active_managed_app_id, configured_by_discord_id, updated_at)
                   VALUES (?, '', ?, ?, ?)""",
                (g_id, mid, actor_discord_id, now),
            )
    notify_db_write()
    return get_discord_guild_settings(g_id)


def list_discord_managed_apps(
    *,
    platform_user_id: int = 0,
    discord_user_id: str = "",
    guild_id: str = "",
) -> list[dict]:
    """List Seller API applications isolated strictly by guild_id inside Discord servers."""
    p_uid = int(platform_user_id or 0)
    d_uid = (discord_user_id or "").strip()
    g_id = (guild_id or "").strip()
    if g_id:
        where_sql = "m.guild_id = ?"
        params: list[Any] = [g_id]
    else:
        clauses = []
        params = []
        if p_uid > 0:
            clauses.append("m.platform_user_id = ?")
            params.append(p_uid)
        if d_uid:
            clauses.append("m.discord_user_id = ?")
            params.append(d_uid)
        if not clauses:
            return []
        where_sql = " OR ".join(clauses)
    with get_conn() as conn:
        rows = conn.execute(
            f"""SELECT m.*, COALESCE(a.name, '') AS app_name, COALESCE(a.paused, 0) AS app_paused
                FROM discord_managed_apps m
                LEFT JOIN applications a ON a.id = m.application_id
                WHERE ({where_sql})
                ORDER BY m.id DESC""",
            params,
        ).fetchall()
    return [_format_managed_app_row(r, include_secret=False) for r in rows]


def resolve_discord_managed_app_for_exec(
    query: str,
    *,
    platform_user_id: int = 0,
    discord_user_id: str = "",
    guild_id: str = "",
) -> tuple[bool, str, Optional[dict]]:
    """Find linked Seller API app (or guild's active /select_application) and verify its Seller API is active."""
    p_uid = int(platform_user_id or 0)
    d_uid = (discord_user_id or "").strip()
    g_id = (guild_id or "").strip()
    if g_id:
        where_sql = "guild_id = ?"
        params: list[Any] = [g_id]
    else:
        clauses = []
        params = []
        if p_uid > 0:
            clauses.append("platform_user_id = ?")
            params.append(p_uid)
        if d_uid:
            clauses.append("discord_user_id = ?")
            params.append(d_uid)
        if not clauses:
            return False, "No Discord or platform account linked.", None
        where_sql = " OR ".join(clauses)
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM discord_managed_apps WHERE ({where_sql}) ORDER BY id DESC",
            params,
        ).fetchall()
    if not rows:
        return False, "No applications added in this server yet. Run `/add_application` first.", None

    q = (query or "").strip().lower()
    chosen = None
    if not q:
        if g_id:
            active_id = int(get_discord_guild_settings(g_id).get("active_managed_app_id") or 0)
            if active_id:
                chosen = next((dict(r) for r in rows if int(r["id"]) == active_id), None)
            if not chosen:
                return False, "Select an application first using `/select_application` or pass `app`.", None
        else:
            if len(rows) == 1:
                chosen = dict(rows[0])
            if not chosen:
                return False, "Multiple applications found. Run `/select_application` first or pass `app`.", None
    else:
        for r in rows:
            if str(r["id"]) == q or str(r["custom_name"]).strip().lower() == q or str(r["application_id"]) == q:
                chosen = dict(r)
                break
        if not chosen:
            for r in rows:
                if q in str(r["custom_name"]).strip().lower():
                    chosen = dict(r)
                    break
    if not chosen:
        return False, f"Application '{query}' not found in this server. Run `/applications`.", None

    ok, msg, resolved = resolve_seller_api_app(chosen["seller_api_key"])
    if not ok or not resolved:
        return False, msg, None
    resolved["entry_id"] = int(chosen["id"])
    resolved["custom_name"] = chosen["custom_name"]
    return True, "OK", resolved


def delete_discord_managed_app(
    entry_id_or_name: Any,
    *,
    platform_user_id: int = 0,
    discord_user_id: str = "",
    guild_id: str = "",
    is_superadmin: bool = False,
) -> bool:
    """Delete a managed application entry scoped strictly to the guild or owner."""
    p_uid = int(platform_user_id or 0)
    d_uid = (discord_user_id or "").strip()
    g_id = (guild_id or "").strip()
    q = str(entry_id_or_name or "").strip()
    if not q:
        return False
    with get_conn() as conn:
        if q.isdigit():
            row = conn.execute("SELECT * FROM discord_managed_apps WHERE id=?", (int(q),)).fetchone()
        elif g_id:
            row = conn.execute(
                "SELECT * FROM discord_managed_apps WHERE guild_id=? AND lower(custom_name)=lower(?)",
                (g_id, q),
            ).fetchone()
        else:
            clauses, params = [], []
            if p_uid > 0:
                clauses.append("platform_user_id=?"); params.append(p_uid)
            if d_uid:
                clauses.append("discord_user_id=?"); params.append(d_uid)
            row = conn.execute(
                f"SELECT * FROM discord_managed_apps WHERE ({' OR '.join(clauses)}) AND lower(custom_name)=lower(?)",
                params + [q],
            ).fetchone() if clauses else None
        if not row:
            return False
        if not is_superadmin:
            if g_id:
                if str(row["guild_id"] or "") != g_id:
                    return False
            else:
                owns_p = p_uid > 0 and int(row["platform_user_id"] or 0) == p_uid
                owns_d = bool(d_uid) and str(row["discord_user_id"] or "") == d_uid
                if not (owns_p or owns_d):
                    return False
        conn.execute("DELETE FROM discord_managed_apps WHERE id=?", (int(row["id"]),))
    notify_db_write()
    return True


DISCORD_PROMO_OK_EMOJI = "<a:Rocket:1579085600647151726>"
DISCORD_PROMO_FAIL_EMOJI = "<a:ban:1579086092760784960>"


def claim_discord_free_seller_plan(
    *,
    discord_user_id: str,
    gmail: str,
    discord_username: str = "",
    discord_avatar: str = "",
    guild_id: str = "",
    channel_id: str = "",
    message_id: str = "",
    days: Optional[int] = None,
    plan_name: Optional[str] = None,
) -> dict:
    """
    Atomically verify Gmail registration and grant the configured Free Discord Promo Plan
    (Seller or Developer, custom duration in days, toggleable by Main Owner).
    Enforces strict limit: 1 Discord Account = 1 Claim (unless whitelisted by Owner for testing)
    AND 1 Gmail/Website Account = 1 Claim.
    """
    import re
    conf = get_official_discord_settings()
    target_plan = "Developer" if (plan_name or conf.get("promo_plan") or "Seller").strip().lower() == "developer" else "Seller"
    raw_days = days if days is not None else int(conf.get("promo_days") or 180)
    grant_days = max(1, min(3650, int(raw_days or 180)))

    d_uid = (discord_user_id or "").strip()
    d_uname = (discord_username or "").strip()[:80]
    d_avatar = (discord_avatar or "").strip()[:300]
    em = (gmail or "").strip().lower()

    if not conf.get("promo_enabled"):
        return {
            "ok": False,
            "reaction": DISCORD_PROMO_FAIL_EMOJI,
            "code": "promo_paused",
            "message": f"Free {target_plan} Plan claims are currently paused by administrator.",
            "gmail": em,
            "plan": target_plan,
            "days": grant_days,
        }
    if not d_uid:
        return {
            "ok": False,
            "reaction": DISCORD_PROMO_FAIL_EMOJI,
            "code": "missing_discord_user",
            "message": "Discord User ID missing.",
            "gmail": em,
            "plan": target_plan,
            "days": grant_days,
        }
    if not re.fullmatch(r"[a-z0-9._%+\-]+@(gmail\.com|googlemail\.com)", em):
        return {
            "ok": False,
            "reaction": DISCORD_PROMO_FAIL_EMOJI,
            "code": "invalid_gmail",
            "message": "ELITE AUTH account not found with that username or email.",
            "gmail": em,
            "plan": target_plan,
            "days": grant_days,
        }

    is_whitelisted = d_uid in set(get_promo_whitelist_ids())
    now = ts_display()
    new_exp = add_days(grant_days)

    with get_conn() as conn:
        conn.isolation_level = None
        conn.execute("BEGIN IMMEDIATE")
        try:
            # 1. One lifetime claim per Discord account (bypassed when Owner whitelisted this ID for testing)
            if not is_whitelisted:
                prev_discord = conn.execute(
                    "SELECT gmail, created_at FROM discord_promo_claims WHERE discord_user_id=? LIMIT 1",
                    (d_uid,),
                ).fetchone()
                if prev_discord:
                    conn.execute("ROLLBACK")
                    return {
                        "ok": False,
                        "reaction": DISCORD_PROMO_FAIL_EMOJI,
                        "code": "discord_already_claimed",
                        "message": f"This Discord account has already claimed the free {target_plan} Plan.",
                        "gmail": em,
                        "plan": target_plan,
                        "days": grant_days,
                    }

            # 2. Must be an existing registered account on the website with matching Gmail
            u = conn.execute(
                "SELECT id, username, email, role, plan, plan_expires_at, seller_api_enabled, seller_api_expires_at FROM platform_users WHERE lower(email)=? LIMIT 1",
                (em,),
            ).fetchone()
            if not u:
                conn.execute("ROLLBACK")
                return {
                    "ok": False,
                    "reaction": DISCORD_PROMO_FAIL_EMOJI,
                    "code": "gmail_not_registered",
                    "message": "ELITE AUTH account not found with that username or email.",
                    "gmail": em,
                    "plan": target_plan,
                    "days": grant_days,
                }
            uid = int(u["id"])

            # 3. One lifetime claim per Gmail / Website user account
            prev_gmail = conn.execute(
                "SELECT discord_user_id FROM discord_promo_claims WHERE lower(gmail)=? OR platform_user_id=? LIMIT 1",
                (em, uid),
            ).fetchone()
            if prev_gmail:
                conn.execute("ROLLBACK")
                return {
                    "ok": False,
                    "reaction": DISCORD_PROMO_FAIL_EMOJI,
                    "code": "gmail_already_claimed",
                    "message": "This Gmail / account has already claimed the free plan promotion.",
                    "gmail": em,
                    "plan": target_plan,
                    "days": grant_days,
                }

            # 4. Must be a new/Free user with no active paid plan
            u_role = (u["role"] or "free_user").strip().lower()
            pkey = _plan_key(u["plan"] or "Free")
            plan_exp = (u["plan_expires_at"] or "").strip()
            has_active_paid = (u_role == "superadmin") or (
                pkey in ("developer", "seller")
                and (not plan_exp or plan_exp.lower() == "lifetime" or not is_expired(plan_exp))
            )
            if has_active_paid:
                conn.execute("ROLLBACK")
                return {
                    "ok": False,
                    "reaction": DISCORD_PROMO_FAIL_EMOJI,
                    "code": "already_has_plan",
                    "message": f"Account already has an active {u['plan']} plan.",
                    "gmail": em,
                    "plan": target_plan,
                    "days": grant_days,
                }

            # 5. Atomic claim insert + upgrade user to target Plan + unpause apps
            conn.execute(
                """INSERT INTO discord_promo_claims
                   (discord_user_id, discord_username, discord_avatar, gmail, platform_user_id, guild_id, channel_id, message_id, plan_granted, days_granted, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (d_uid, d_uname, d_avatar, em, uid, (guild_id or "").strip(), (channel_id or "").strip(), (message_id or "").strip(), target_plan, grant_days, now),
            )
            seller_flag = 1 if target_plan == "Seller" else 0
            seller_exp = new_exp if target_plan == "Seller" else ""
            conn.execute(
                """UPDATE platform_users
                   SET role='admin', plan=?, plan_expires_at=?, seller_api_enabled=?, seller_api_expires_at=?
                   WHERE id=?""",
                (target_plan, new_exp, seller_flag, seller_exp, uid),
            )
            conn.execute("UPDATE applications SET paused=0 WHERE owner_user_id=?", (uid,))
            conn.execute("COMMIT")
        except sqlite3.IntegrityError:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            return {
                "ok": False,
                "reaction": DISCORD_PROMO_FAIL_EMOJI,
                "code": "duplicate_claim",
                "message": "This Discord account or Gmail has already claimed the promo.",
                "gmail": em,
                "plan": target_plan,
                "days": grant_days,
            }
        except Exception as exc:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            return {
                "ok": False,
                "reaction": DISCORD_PROMO_FAIL_EMOJI,
                "code": "error",
                "message": f"Claim failed: {exc}",
                "gmail": em,
                "plan": target_plan,
                "days": grant_days,
            }
    notify_db_write()
    return {
        "ok": True,
        "reaction": DISCORD_PROMO_OK_EMOJI,
        "code": "granted",
        "message": f"{grant_days}-Day Free {target_plan} Plan activated for {em} until {new_exp}.",
        "gmail": em,
        "username": u["username"],
        "discord_user_id": d_uid,
        "discord_username": d_uname,
        "discord_avatar": d_avatar,
        "plan": target_plan,
        "days": grant_days,
        "expires_at": new_exp,
    }


def list_discord_promo_claims(limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT c.*, COALESCE(u.username, '') AS username, COALESCE(u.plan, '') AS current_plan, COALESCE(u.plan_expires_at, '') AS current_plan_expires_at
               FROM discord_promo_claims c
               LEFT JOIN platform_users u ON u.id = c.platform_user_id
               ORDER BY c.id DESC LIMIT ?""",
            (int(limit),),
        ).fetchall()
    return [dict(r) for r in rows]


def update_discord_promo_claim_profile(claim_id: int, discord_username: str = "", discord_avatar: str = "") -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE discord_promo_claims SET discord_username=?, discord_avatar=? WHERE id=?",
            ((discord_username or "").strip()[:80], (discord_avatar or "").strip()[:300], int(claim_id)),
        )
    notify_db_write()


def reset_discord_promo_claim(claim_id: int) -> tuple[bool, str, Optional[dict]]:
    """Reset a claimed promo row (Owner only) and revert promo Seller grant (non-superadmin) so testing can be repeated."""
    with get_conn() as conn:
        row = conn.execute(
            """SELECT c.*, COALESCE(u.username, '') AS username, COALESCE(u.role, '') AS user_role
               FROM discord_promo_claims c
               LEFT JOIN platform_users u ON u.id = c.platform_user_id
               WHERE c.id=? LIMIT 1""",
            (int(claim_id),),
        ).fetchone()
        if not row:
            return False, "Claim record not found.", None
        conn.execute("DELETE FROM discord_promo_claims WHERE id=?", (int(claim_id),))
        if int(row["platform_user_id"] or 0) > 0 and (row["user_role"] or "").lower() != "superadmin":
            conn.execute(
                """UPDATE platform_users
                   SET role='free_user', plan='Free', plan_expires_at='', seller_api_enabled=0, seller_api_expires_at=''
                   WHERE id=? AND role!='superadmin'""",
                (int(row["platform_user_id"]),),
            )
    notify_db_write()
    return True, "Claim limit reset successfully.", dict(row)


# ── Subscription Plans, Limits, Auto-Pause & Seller API Gating ───────────────

PLAN_CATALOG = {
    "free": {
        "id": "Free",
        "name": "Free Trial",
        "max_apps": 1,
        "max_users": 10,
        "max_users_per_app": 10,
        "max_keys": 10,
        "file_management": False,
        "team_management": False,
        "variables": False,
        "blacklists": False,
        "seller_api": False,
        "webhooks": False,
        "discord_bot": False,
        "telegram_bot": False,
        "web_loader": False,
        "price_monthly": 0,
        "price_yearly": 0,
        "price_label": "Free",
        "price_yearly_label": "No Expiry",
        "badge": "Trial",
        "features": [
            "1 Application",
            "10 Users per App · 10 Licenses",
            "HWID Protection, Token System & Hash Checks",
            "No File Management",
            "No Team Management",
            "No Variables / Blacklists / Whitelists",
            "No Seller API, Webhooks, Discord or Telegram Bot",
        ],
    },
    "developer": {
        "id": "Developer",
        "name": "Developer Plan",
        "max_apps": 10,
        "max_users": 10000,
        "max_users_per_app": 10000,
        "max_keys": -1,
        "file_management": True,
        "team_management": True,
        "variables": True,
        "blacklists": True,
        "seller_api": False,
        "webhooks": False,
        "discord_bot": False,
        "telegram_bot": False,
        "web_loader": False,
        "price_monthly": 150,
        "price_yearly": 1000,
        "price_label": "₹150 / 30 Days",
        "price_yearly_label": "₹1,000 / 1 Year",
        "badge": "Developer",
        "features": [
            "Up to 10 Applications",
            "10,000 Users per App · Unlimited Licenses",
            "File Management Included",
            "Variables, Blacklists & Whitelists Included",
            "Team Management Included",
            "No Seller API Access",
            "No Webhooks, Discord Bot or Telegram Bot",
        ],
    },
    "seller": {
        "id": "Seller",
        "name": "Seller Plan",
        "max_apps": -1,
        "max_users": -1,
        "max_users_per_app": -1,
        "max_keys": -1,
        "file_management": True,
        "team_management": True,
        "variables": True,
        "blacklists": True,
        "seller_api": True,
        "webhooks": True,
        "discord_bot": True,
        "telegram_bot": True,
        "web_loader": True,
        "price_monthly": 399,
        "price_yearly": 1500,
        "price_label": "₹399 / 30 Days",
        "price_yearly_label": "₹1,500 / 1 Year",
        "badge": "Seller",
        "features": [
            "Unlimited Applications",
            "Unlimited Users per App · Unlimited Licenses",
            "File Management, Variables & Blacklists/Whitelists",
            "Full Seller API Access Included",
            "Discord Bot & Telegram Bot Included",
            "Webhooks, Event Logs & Team Management",
        ],
    },
}


def _plan_key(plan_name: str) -> str:
    p = (plan_name or "Free").strip().lower()
    if any(k in p for k in ("superadmin", "owner", "seller", "manager", "enterprise")):
        return "seller"
    if any(k in p for k in ("developer", "premium", "pro", "paid")):
        return "developer"
    return "free"


def _days_remaining(expires_at: str) -> Optional[int]:
    exp = (expires_at or "").strip()
    if not exp or exp.lower() == "lifetime":
        return None
    for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(exp[:19], fmt)
            delta = (dt - datetime.utcnow()).total_seconds()
            if delta <= 0:
                return 0
            return max(1, int((delta + 86399) // 86400))
        except ValueError:
            continue
    return None


def evaluate_user_subscription(user_or_uid: Any, *, auto_pause: bool = True) -> dict:
    """Compute effective plan limits, expiry state, Seller API status, and auto-pause apps on expiry."""
    user = get_platform_user_by_id(int(user_or_uid)) if isinstance(user_or_uid, int) else user_or_uid
    if not user:
        return {
            "plan": "Free",
            "plan_key": "free",
            "is_superadmin": False,
            "is_expired": True,
            "plan_expires_at": "",
            "days_remaining": 0,
            "max_apps": 0,
            "max_users": 0,
            "max_users_per_app": 0,
            "max_keys": 0,
            "file_management_active": False,
            "team_management_active": False,
            "variables_active": False,
            "blacklists_active": False,
            "seller_api_active": False,
            "seller_api_expires_at": "",
            "seller_api_days_remaining": 0,
            "discord_bot_active": False,
            "telegram_bot_active": False,
            "webhooks_active": False,
            "web_loader_active": False,
            "apps_used": 0,
            "users_used": 0,
            "keys_used": 0,
        }

    uid = int(user["id"])
    role = (user.get("role") or "free_user").strip().lower()
    is_sa = role == "superadmin" or (user.get("username") or "").lower() == "dhruv"
    plan_name = user.get("plan") or "Free"
    pkey = "seller" if is_sa else _plan_key(plan_name)
    spec = PLAN_CATALOG[pkey]

    plan_exp = (user.get("plan_expires_at") or "").strip()
    plan_expired = False
    if not is_sa and plan_exp and plan_exp.lower() != "lifetime":
        plan_expired = is_expired(plan_exp)

    # Auto-pause all owned applications AND license keys when paid subscription expires (never delete)
    if auto_pause and plan_expired and not is_sa:
        with get_conn() as conn:
            cur1 = conn.execute(
                "UPDATE applications SET paused=1 WHERE owner_user_id=? AND COALESCE(paused,0)=0",
                (uid,),
            )
            cur2 = conn.execute(
                "UPDATE license_keys SET paused=1 WHERE owner_user_id=? AND COALESCE(paused,0)=0",
                (uid,),
            )
            changed = (cur1.rowcount > 0) or (cur2.rowcount > 0)
        if changed:
            notify_db_write()

    seller_flag = bool(int(user.get("seller_api_enabled") or 0))
    seller_exp = (user.get("seller_api_expires_at") or "").strip() or plan_exp
    if is_sa:
        seller_active = True
        discord_bot_active = True
        telegram_bot_active = True
        webhooks_active = True
        file_management_active = True
        team_management_active = True
        variables_active = True
        blacklists_active = True
        web_loader_active = True
    elif plan_expired:
        seller_active = False
        discord_bot_active = False
        telegram_bot_active = False
        webhooks_active = False
        file_management_active = False
        team_management_active = False
        variables_active = False
        blacklists_active = False
        web_loader_active = False
    else:
        # Seller API, Discord Bot, Telegram Bot, and Webhooks are ONLY in Seller Plan (or explicit Owner Seller API grant)
        has_entitlement = seller_flag or (pkey == "seller")
        if has_entitlement and seller_exp and seller_exp.lower() != "lifetime":
            seller_active = not is_expired(seller_exp)
        else:
            seller_active = has_entitlement
        discord_bot_active = bool(spec.get("discord_bot"))
        telegram_bot_active = bool(spec.get("telegram_bot"))
        webhooks_active = bool(spec.get("webhooks"))
        file_management_active = bool(spec.get("file_management"))
        team_management_active = bool(spec.get("team_management"))
        variables_active = bool(spec.get("variables"))
        blacklists_active = bool(spec.get("blacklists"))
        web_loader_active = bool(spec.get("web_loader"))

    with get_conn() as conn:
        apps_used = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE owner_user_id=?", (uid,)).fetchone()["c"]
        users_used = conn.execute("SELECT COUNT(*) AS c FROM auth_credentials WHERE owner_user_id=?", (uid,)).fetchone()["c"]
        keys_used = conn.execute("SELECT COUNT(*) AS c FROM license_keys WHERE owner_user_id=?", (uid,)).fetchone()["c"]

    return {
        "plan": "Enterprise Owner" if is_sa else plan_name,
        "plan_key": pkey,
        "is_superadmin": is_sa,
        "is_expired": plan_expired,
        "plan_expires_at": "" if is_sa else plan_exp,
        "days_remaining": None if is_sa else _days_remaining(plan_exp),
        "max_apps": -1 if is_sa else spec["max_apps"],
        "max_users": -1 if is_sa else spec["max_users"],
        "max_users_per_app": -1 if is_sa else spec["max_users_per_app"],
        "max_keys": -1 if is_sa else spec["max_keys"],
        "file_management_active": file_management_active,
        "team_management_active": team_management_active,
        "variables_active": variables_active,
        "blacklists_active": blacklists_active,
        "seller_api_enabled": True if is_sa else seller_flag,
        "seller_api_active": seller_active,
        "seller_api_expires_at": "" if is_sa else seller_exp,
        "seller_api_days_remaining": None if is_sa else _days_remaining(seller_exp),
        "discord_bot_active": discord_bot_active,
        "telegram_bot_active": telegram_bot_active,
        "webhooks_active": webhooks_active,
        "web_loader_active": web_loader_active,
        "apps_used": int(apps_used),
        "users_used": int(users_used),
        "keys_used": int(keys_used),
    }


def count_app_credentials(application_id: int) -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT COUNT(*) AS c FROM auth_credentials WHERE application_id=?", (int(application_id),)).fetchone()
        return int(row["c"] if row else 0)


# ── App Variables, Blacklists/Whitelists & Telegram Bot Helpers ──────────────

def list_app_variables(owner_user_id: int, role: str, application_id: Optional[int] = None) -> list[dict]:
    with get_conn() as conn:
        if application_id:
            if role == "superadmin":
                rows = conn.execute(
                    "SELECT v.*, COALESCE(a.name,'All Apps') AS app_name FROM app_variables v LEFT JOIN applications a ON a.id=v.application_id WHERE v.application_id=? ORDER BY v.id DESC",
                    (int(application_id),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT v.*, COALESCE(a.name,'All Apps') AS app_name FROM app_variables v LEFT JOIN applications a ON a.id=v.application_id WHERE v.owner_user_id=? AND v.application_id=? ORDER BY v.id DESC",
                    (int(owner_user_id), int(application_id)),
                ).fetchall()
        else:
            if role == "superadmin":
                rows = conn.execute(
                    "SELECT v.*, COALESCE(a.name,'All Apps') AS app_name FROM app_variables v LEFT JOIN applications a ON a.id=v.application_id ORDER BY v.id DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT v.*, COALESCE(a.name,'All Apps') AS app_name FROM app_variables v LEFT JOIN applications a ON a.id=v.application_id WHERE v.owner_user_id=? ORDER BY v.id DESC",
                    (int(owner_user_id),),
                ).fetchall()
        return [dict(r) for r in rows]


def create_app_variable(*, owner_user_id: int, application_id: int, var_name: str, var_value: str, authed_only: int = 1) -> dict:
    now = ts_display()
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM app_variables WHERE owner_user_id=? AND application_id=? AND var_name=?",
            (int(owner_user_id), int(application_id), var_name.strip()),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE app_variables SET var_value=?, authed_only=?, updated_at=? WHERE id=?",
                (var_value, int(authed_only), now, int(existing["id"])),
            )
            vid = int(existing["id"])
        else:
            cur = conn.execute(
                "INSERT INTO app_variables(owner_user_id, application_id, var_name, var_value, authed_only, created_at, updated_at) VALUES(?,?,?,?,?,?,?)",
                (int(owner_user_id), int(application_id), var_name.strip(), var_value, int(authed_only), now, now),
            )
            vid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM app_variables WHERE id=?", (vid,)).fetchone()
    notify_db_write()
    return dict(row)


def delete_app_variable(var_id: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        if role == "superadmin":
            cur = conn.execute("DELETE FROM app_variables WHERE id=?", (int(var_id),))
        else:
            cur = conn.execute("DELETE FROM app_variables WHERE id=? AND owner_user_id=?", (int(var_id), int(owner_user_id)))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def get_app_variable_by_name(application_id: int, var_name: str) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM app_variables WHERE (application_id=? OR application_id=0) AND var_name=? ORDER BY application_id DESC LIMIT 1",
            (int(application_id), var_name.strip()),
        ).fetchone()
        return dict(row) if row else None


def list_access_rules(owner_user_id: int, role: str, application_id: Optional[int] = None) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            if application_id:
                rows = conn.execute(
                    "SELECT r.*, COALESCE(a.name,'All Apps') AS app_name FROM app_access_rules r LEFT JOIN applications a ON a.id=r.application_id WHERE r.application_id=? ORDER BY r.id DESC",
                    (int(application_id),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT r.*, COALESCE(a.name,'All Apps') AS app_name FROM app_access_rules r LEFT JOIN applications a ON a.id=r.application_id ORDER BY r.id DESC"
                ).fetchall()
        else:
            if application_id:
                rows = conn.execute(
                    "SELECT r.*, COALESCE(a.name,'All Apps') AS app_name FROM app_access_rules r LEFT JOIN applications a ON a.id=r.application_id WHERE r.owner_user_id=? AND r.application_id=? ORDER BY r.id DESC",
                    (int(owner_user_id), int(application_id)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT r.*, COALESCE(a.name,'All Apps') AS app_name FROM app_access_rules r LEFT JOIN applications a ON a.id=r.application_id WHERE r.owner_user_id=? ORDER BY r.id DESC",
                    (int(owner_user_id),),
                ).fetchall()
        return [dict(r) for r in rows]


def create_access_rule(*, owner_user_id: int, application_id: int, rule_mode: str, target_type: str, target_value: str, reason: str = "") -> dict:
    mode = "whitelist" if (rule_mode or "").lower() == "whitelist" else "blacklist"
    ttype = (target_type or "hwid").lower()
    if ttype not in ("ip", "hwid", "username"):
        ttype = "hwid"
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO app_access_rules(owner_user_id, application_id, rule_mode, target_type, target_value, reason, created_at) VALUES(?,?,?,?,?,?,?)",
            (int(owner_user_id), int(application_id or 0), mode, ttype, target_value.strip(), (reason or "").strip(), ts_display()),
        )
        rid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM app_access_rules WHERE id=?", (rid,)).fetchone()
    notify_db_write()
    return dict(row)


def delete_access_rule(rule_id: int, owner_user_id: int, role: str) -> bool:
    with get_conn() as conn:
        if role == "superadmin":
            cur = conn.execute("DELETE FROM app_access_rules WHERE id=?", (int(rule_id),))
        else:
            cur = conn.execute("DELETE FROM app_access_rules WHERE id=? AND owner_user_id=?", (int(rule_id), int(owner_user_id)))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def check_access_rules(owner_user_id: int, application_id: int, *, ip: str = "", hwid: str = "", username: str = "") -> tuple[bool, str]:
    """Return (allowed, block_reason). Whitelists bypass blacklists for matching targets."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT rule_mode, target_type, target_value, reason FROM app_access_rules WHERE owner_user_id=? AND (application_id=? OR application_id=0)",
            (int(owner_user_id), int(application_id)),
        ).fetchall()
    if not rows:
        return True, ""
    vals = {
        "ip": (ip or "").strip().lower(),
        "hwid": (hwid or "").strip().lower(),
        "username": (username or "").strip().lower(),
    }
    whitelisted = set()
    for r in rows:
        if r["rule_mode"] == "whitelist":
            t = r["target_type"]
            v = (r["target_value"] or "").strip().lower()
            if v and vals.get(t) == v:
                whitelisted.add(t)
    for r in rows:
        if r["rule_mode"] == "blacklist":
            t = r["target_type"]
            v = (r["target_value"] or "").strip().lower()
            if v and vals.get(t) == v and t not in whitelisted:
                return False, r["reason"] or f"Access blocked: {t.upper()} is blacklisted."
    return True, ""


def get_telegram_bot_config(owner_user_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM telegram_bot_config WHERE owner_user_id=?", (int(owner_user_id),)).fetchone()
        if row:
            return dict(row)
    return {
        "owner_user_id": int(owner_user_id),
        "bot_token": "",
        "chat_id": "",
        "is_enabled": 0,
        "notify_login": 1,
        "notify_register": 1,
        "notify_ban": 1,
    }


def save_telegram_bot_config(owner_user_id: int, *, bot_token: str, chat_id: str, is_enabled: int = 0, notify_login: int = 1, notify_register: int = 1, notify_ban: int = 1) -> dict:
    now = ts_display()
    with get_conn() as conn:
        existing = conn.execute("SELECT id, bot_token FROM telegram_bot_config WHERE owner_user_id=?", (int(owner_user_id),)).fetchone()
        tok = bot_token.strip() if bot_token.strip() else (existing["bot_token"] if existing else "")
        if existing:
            conn.execute(
                """UPDATE telegram_bot_config SET bot_token=?, chat_id=?, is_enabled=?, notify_login=?, notify_register=?, notify_ban=?, updated_at=?
                   WHERE owner_user_id=?""",
                (tok, chat_id.strip(), int(is_enabled), int(notify_login), int(notify_register), int(notify_ban), now, int(owner_user_id)),
            )
        else:
            conn.execute(
                """INSERT INTO telegram_bot_config(owner_user_id, bot_token, chat_id, is_enabled, notify_login, notify_register, notify_ban, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (int(owner_user_id), tok, chat_id.strip(), int(is_enabled), int(notify_login), int(notify_register), int(notify_ban), now, now),
            )
    notify_db_write()
    return get_telegram_bot_config(owner_user_id)


# ── Anti-Crack Shield Logs, Key Revocation & Auto-Ban Helpers ────────────────

def update_app_anti_crack(app_id: int, *, enabled: int = 1, auto_ban: int = 1, custom_tools: str = "") -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE applications SET anti_crack_enabled=?, anti_crack_auto_ban=?, anti_crack_custom_tools=? WHERE id=?",
            (int(enabled), int(auto_ban), (custom_tools or "").strip(), int(app_id)),
        )
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def ban_credentials_by_target(application_id: int, *, username: str = "", hwid: str = "", reason: str = "Anti-Crack Auto-Ban") -> int:
    changed = 0
    with get_conn() as conn:
        if username:
            cur = conn.execute(
                "UPDATE auth_credentials SET active=0, banned=? WHERE application_id=? AND lower(username)=lower(?)",
                (reason, int(application_id), username.strip()),
            )
            changed += int(cur.rowcount or 0)
        if hwid and hwid.lower() not in ("none", "unknown", "default_hwid"):
            cur = conn.execute(
                "UPDATE auth_credentials SET active=0, banned=? WHERE application_id=? AND lower(hwid)=lower(?)",
                (reason, int(application_id), hwid.strip()),
            )
            changed += int(cur.rowcount or 0)
    if changed:
        notify_db_write()
    return changed


def revoke_license_keys_by_target(owner_user_id: int, application_id: int, *, key_value: str = "", username: str = "", reason: str = "Anti-Crack Auto-Ban") -> int:
    changed = 0
    with get_conn() as conn:
        if key_value:
            cur = conn.execute(
                "UPDATE license_keys SET used=1, assigned_to=?, notes=? WHERE owner_user_id=? AND key_value=?",
                (f"BLACKLISTED:{username or 'CRACKER'}", reason, int(owner_user_id), key_value.strip()),
            )
            changed += int(cur.rowcount or 0)
        if username:
            cur = conn.execute(
                "UPDATE license_keys SET used=1, assigned_to=?, notes=? WHERE owner_user_id=? AND lower(assigned_to)=lower(?)",
                (f"BLACKLISTED:{username.strip()}", reason, int(owner_user_id), username.strip()),
            )
            changed += int(cur.rowcount or 0)
    if changed:
        notify_db_write()
    return changed


def log_anti_crack_event(
    *,
    owner_user_id: int,
    application_id: int,
    username: str = "",
    license_key: str = "",
    hwid: str = "",
    ip: str = "",
    detected_tool: str = "",
    detection_type: str = "process",
    action_taken: str = "BLACKLISTED",
) -> dict:
    now = ts_display()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO anti_crack_logs(
                   owner_user_id, application_id, username, license_key, hwid, ip,
                   detected_tool, detection_type, action_taken, created_at
               ) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                int(owner_user_id), int(application_id or 0),
                (username or "").strip(), (license_key or "").strip(),
                (hwid or "").strip(), (ip or "").strip(),
                (detected_tool or "Unknown").strip(), (detection_type or "process").strip(),
                (action_taken or "BLACKLISTED").strip(), now,
            ),
        )
        lid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM anti_crack_logs WHERE id=?", (lid,)).fetchone()
    notify_db_write()
    return dict(row)


def list_anti_crack_logs(owner_user_id: int, role: str, application_id: Optional[int] = None, limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        base_select = """
            SELECT l.*,
                   COALESCE(a.name, 'App') AS app_name,
                   COALESCE(u.username, 'Unknown') AS owner_username,
                   COALESCE(u.plan, 'Free') AS owner_plan
            FROM anti_crack_logs l
            LEFT JOIN applications a ON a.id = l.application_id
            LEFT JOIN platform_users u ON u.id = l.owner_user_id
        """
        if role == "superadmin":
            if application_id:
                rows = conn.execute(
                    base_select + " WHERE l.application_id=? ORDER BY l.id DESC LIMIT ?",
                    (int(application_id), int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    base_select + " ORDER BY l.id DESC LIMIT ?",
                    (int(limit),),
                ).fetchall()
        else:
            if application_id:
                rows = conn.execute(
                    base_select + " WHERE l.owner_user_id=? AND l.application_id=? ORDER BY l.id DESC LIMIT ?",
                    (int(owner_user_id), int(application_id), int(limit)),
                ).fetchall()
            else:
                rows = conn.execute(
                    base_select + " WHERE l.owner_user_id=? ORDER BY l.id DESC LIMIT ?",
                    (int(owner_user_id), int(limit)),
                ).fetchall()
        return [dict(r) for r in rows]


def unban_anti_crack_entry(log_id: int) -> dict:
    """Owner-only full unban: clears HWID/IP/Username access blacklists, restores account & license key."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM anti_crack_logs WHERE id=?", (int(log_id),)).fetchone()
        if not row:
            return {"ok": False, "message": "Anti-crack record not found"}
        rec = dict(row)
        app_id = int(rec.get("application_id") or 0)
        owner_uid = int(rec.get("owner_user_id") or 0)
        uname = (rec.get("username") or "").strip()
        lkey = (rec.get("license_key") or "").strip()
        hwid = (rec.get("hwid") or "").strip()
        ip = (rec.get("ip") or "").strip()

        rules_removed = 0
        for ttype, tval in (("hwid", hwid), ("ip", ip), ("username", uname)):
            if tval and tval.lower() not in ("none", "unknown", "default_hwid"):
                cur = conn.execute(
                    "DELETE FROM app_access_rules WHERE application_id=? AND rule_mode='blacklist' AND target_type=? AND lower(target_value)=lower(?)",
                    (app_id, ttype, tval),
                )
                rules_removed += int(cur.rowcount or 0)

        creds_restored = 0
        if uname:
            cur = conn.execute(
                "UPDATE auth_credentials SET active=1, banned=NULL WHERE application_id=? AND lower(username)=lower(?)",
                (app_id, uname),
            )
            creds_restored += int(cur.rowcount or 0)
        if hwid and hwid.lower() not in ("none", "unknown", "default_hwid"):
            cur = conn.execute(
                "UPDATE auth_credentials SET active=1, banned=NULL WHERE application_id=? AND lower(hwid)=lower(?)",
                (app_id, hwid),
            )
            creds_restored += int(cur.rowcount or 0)

        keys_restored = 0
        if lkey:
            krow = conn.execute(
                "SELECT id, assigned_to FROM license_keys WHERE owner_user_id=? AND key_value=?",
                (owner_uid, lkey),
            ).fetchone()
            if krow:
                orig_assigned = str(krow["assigned_to"] or "")
                if orig_assigned.startswith("BLACKLISTED:"):
                    restored_user = orig_assigned[len("BLACKLISTED:"):].strip()
                    if not restored_user or restored_user.upper() == "CRACKER":
                        conn.execute(
                            "UPDATE license_keys SET used=0, assigned_to='', notes='Unbanned by Owner' WHERE id=?",
                            (krow["id"],),
                        )
                    else:
                        conn.execute(
                            "UPDATE license_keys SET assigned_to=?, notes='Unbanned by Owner' WHERE id=?",
                            (restored_user, krow["id"]),
                        )
                    keys_restored += 1
        if uname:
            krows = conn.execute(
                "SELECT id, assigned_to FROM license_keys WHERE owner_user_id=? AND lower(assigned_to)=lower(?)",
                (owner_uid, f"BLACKLISTED:{uname}"),
            ).fetchall()
            for kr in krows:
                conn.execute(
                    "UPDATE license_keys SET assigned_to=?, notes='Unbanned by Owner' WHERE id=?",
                    (uname, kr["id"]),
                )
                keys_restored += 1

        conn.execute(
            "UPDATE anti_crack_logs SET action_taken='UNBANNED BY OWNER' WHERE id=?",
            (int(log_id),),
        )
    notify_db_write()
    return {
        "ok": True,
        "rules_removed": rules_removed,
        "creds_restored": creds_restored,
        "keys_restored": keys_restored,
        "message": f"Unbanned successfully (cleared {rules_removed} blacklist rule(s), restored {creds_restored} account(s) & {keys_restored} key(s)).",
    }


def get_auth_credential_by_id(cred_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM auth_credentials WHERE id=?", (int(cred_id),)).fetchone()
        return dict(row) if row else None


def get_access_rule_by_id(rule_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM app_access_rules WHERE id=?", (int(rule_id),)).fetchone()
        return dict(row) if row else None


def clear_anti_crack_logs(owner_user_id: int, role: str) -> int:
    with get_conn() as conn:
        if role == "superadmin":
            cur = conn.execute("DELETE FROM anti_crack_logs")
        else:
            cur = conn.execute("DELETE FROM anti_crack_logs WHERE owner_user_id=?", (int(owner_user_id),))
        removed = int(cur.rowcount or 0)
    if removed:
        notify_db_write()
    return removed


def activate_user_plan(
    uid: int,
    *,
    plan: str = "Developer",
    plan_days: int = 30,
    seller_api_enabled: Optional[bool] = None,
    seller_api_days: Optional[int] = None,
) -> dict:
    """Assign/renew a user's subscription & Seller API access and auto-unpause all owned apps."""
    pkey = _plan_key(plan)
    canonical_plan = {"free": "Free", "developer": "Developer", "seller": "Seller"}[pkey]
    new_role = "free_user" if pkey == "free" else "admin"

    if pkey == "free":
        plan_exp = ""
        s_enabled = 1 if seller_api_enabled else 0
        s_exp = add_days(int(seller_api_days)) if (s_enabled and seller_api_days and int(seller_api_days) > 0) else ""
    elif pkey == "developer":
        plan_exp = "" if int(plan_days or 0) <= 0 else add_days(int(plan_days))
        # Developer plan does NOT include Seller API by default
        s_enabled = 1 if (seller_api_enabled is True) else 0
        if s_enabled:
            s_days = plan_days if seller_api_days is None else int(seller_api_days)
            s_exp = "" if int(s_days or 0) <= 0 else add_days(int(s_days))
        else:
            s_exp = ""
    else:
        # Seller Plan includes Seller API, Discord Bot, and Webhooks Logs
        plan_exp = "" if int(plan_days or 0) <= 0 else add_days(int(plan_days))
        s_enabled = 1 if (seller_api_enabled is None or seller_api_enabled) else 0
        if s_enabled:
            s_days = plan_days if seller_api_days is None else int(seller_api_days)
            s_exp = "" if int(s_days or 0) <= 0 else add_days(int(s_days))
        else:
            s_exp = ""

    target = get_platform_user_by_id(uid)
    if target and (target.get("role") == "superadmin" or (target.get("username") or "").lower() == "dhruv"):
        return evaluate_user_subscription(uid, auto_pause=False)

    update_platform_user(
        uid,
        role=new_role,
        plan=canonical_plan,
        plan_expires_at=plan_exp,
        seller_api_enabled=s_enabled,
        seller_api_expires_at=s_exp,
    )
    # Auto-unpause all owned applications & license keys upon plan activation/renewal
    with get_conn() as conn:
        conn.execute("UPDATE applications SET paused=0 WHERE owner_user_id=?", (uid,))
        conn.execute("UPDATE license_keys SET paused=0 WHERE owner_user_id=?", (uid,))
    notify_db_write()
    return evaluate_user_subscription(uid, auto_pause=False)


# ── Support & Plan Purchase Ticket System (Sequential Numbers + Media + History) ─

def _next_ticket_number(conn) -> str:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) AS mx FROM support_tickets").fetchone()
    seq = int(row["mx"] or 0) + 1
    while conn.execute("SELECT 1 FROM support_tickets WHERE ticket_number=?", (f"Ticket #{seq}",)).fetchone():
        seq += 1
    return f"Ticket #{seq}"


def get_active_ticket_for_user(user_id: int) -> Optional[dict]:
    """Return user's active (non-closed) support/purchase ticket if one exists."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM support_tickets WHERE user_id=? AND status != 'closed' ORDER BY id DESC LIMIT 1",
            (int(user_id),),
        ).fetchone()
        return dict(row) if row else None


def create_ticket(
    *,
    user_id: int,
    username: str,
    subject: str,
    message: str,
    ticket_type: str = "purchase",
    requested_plan: str = "",
    requested_days: int = 30,
    payment_method: str = "",
    payment_reference: str = "",
    attachment_type: str = "",
    attachment_name: str = "",
    attachment_data: str = "",
    enforce_single: bool = True,
) -> dict:
    now = ts_display()
    ttype = "support" if (ticket_type or "").strip().lower() == "support" else "purchase"
    with get_conn() as conn:
        conn.isolation_level = None
        conn.execute("BEGIN IMMEDIATE")
        try:
            if enforce_single:
                existing = conn.execute(
                    "SELECT id, ticket_number FROM support_tickets WHERE user_id=? AND status != 'closed' LIMIT 1",
                    (int(user_id),),
                ).fetchone()
                if existing:
                    conn.execute("ROLLBACK")
                    raise ValueError(f"ACTIVE_TICKET_EXISTS:{int(existing['id'])}:{existing['ticket_number']}")
            tnum = _next_ticket_number(conn)
            cur = conn.execute(
                """INSERT INTO support_tickets (
                       ticket_number, user_id, username, ticket_type, subject,
                       requested_plan, requested_days, payment_method, payment_reference,
                       status, created_at, updated_at
                   ) VALUES (?,?,?,?,?,?,?,?,?,'open',?,?)""",
                (
                    tnum, int(user_id), username, ttype, subject.strip(),
                    requested_plan.strip(), int(requested_days or 30),
                    payment_method.strip(), payment_reference.strip(), now, now,
                ),
            )
            tid = int(cur.lastrowid)
            initial_msg = (message or "").strip()
            if not initial_msg and not attachment_data:
                initial_msg = (
                    "Support request opened."
                    if ttype == "support"
                    else f"Requested {requested_plan or 'plan'} ({requested_days} days)."
                )
            conn.execute(
                """INSERT INTO ticket_messages (
                       ticket_id, sender_user_id, sender_username, sender_role,
                       message, attachment_type, attachment_name, attachment_data, created_at
                   ) VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    tid, int(user_id), username, "user",
                    initial_msg, attachment_type or "", attachment_name or "", attachment_data or "", now,
                ),
            )
            conn.execute("COMMIT")
        except Exception:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            raise
    notify_db_write()
    return get_ticket(tid)


def list_tickets(user_id: int, role: str) -> list[dict]:
    with get_conn() as conn:
        if role == "superadmin":
            rows = conn.execute(
                """SELECT t.*,
                          (SELECT COUNT(*) FROM ticket_messages m WHERE m.ticket_id=t.id) AS message_count,
                          (SELECT COALESCE(NULLIF(m.message,''), CASE WHEN m.attachment_type='audio' THEN '[Voice Note]' WHEN m.attachment_type='image' THEN '[Image]' WHEN m.attachment_type!='' THEN '[File]' ELSE '' END)
                           FROM ticket_messages m WHERE m.ticket_id=t.id ORDER BY m.id DESC LIMIT 1) AS last_message
                   FROM support_tickets t
                   ORDER BY CASE t.status WHEN 'open' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, t.id DESC"""
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT t.*,
                          (SELECT COUNT(*) FROM ticket_messages m WHERE m.ticket_id=t.id) AS message_count,
                          (SELECT COALESCE(NULLIF(m.message,''), CASE WHEN m.attachment_type='audio' THEN '[Voice Note]' WHEN m.attachment_type='image' THEN '[Image]' WHEN m.attachment_type!='' THEN '[File]' ELSE '' END)
                           FROM ticket_messages m WHERE m.ticket_id=t.id ORDER BY m.id DESC LIMIT 1) AS last_message
                   FROM support_tickets t
                   WHERE t.user_id=? AND t.status != 'closed'
                   ORDER BY t.id DESC""",
                (int(user_id),),
            ).fetchall()
        return [dict(r) for r in rows]


def get_ticket(ticket_id: int) -> Optional[dict]:
    with get_conn() as conn:
        t = conn.execute("SELECT * FROM support_tickets WHERE id=?", (int(ticket_id),)).fetchone()
        if not t:
            return None
        msgs = conn.execute(
            "SELECT * FROM ticket_messages WHERE ticket_id=? ORDER BY id ASC",
            (int(ticket_id),),
        ).fetchall()
        res = dict(t)
        res["messages"] = [dict(m) for m in msgs]
        return res


def add_ticket_message(
    ticket_id: int,
    *,
    sender_user_id: int,
    sender_username: str,
    sender_role: str,
    message: str = "",
    attachment_type: str = "",
    attachment_name: str = "",
    attachment_data: str = "",
) -> Optional[dict]:
    now = ts_display()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM support_tickets WHERE id=?", (int(ticket_id),)).fetchone():
            return None
        cur = conn.execute(
            """INSERT INTO ticket_messages (
                   ticket_id, sender_user_id, sender_username, sender_role,
                   message, attachment_type, attachment_name, attachment_data, created_at
               ) VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                int(ticket_id), int(sender_user_id), sender_username, sender_role,
                (message or "").strip(),
                (attachment_type or "").strip(),
                (attachment_name or "").strip(),
                attachment_data or "",
                now,
            ),
        )
        conn.execute("UPDATE support_tickets SET updated_at=? WHERE id=?", (now, int(ticket_id)))
        mid = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM ticket_messages WHERE id=?", (mid,)).fetchone()
    notify_db_write()
    return dict(row) if row else None


def update_ticket_status(ticket_id: int, status: str) -> bool:
    if status not in ("open", "approved", "closed"):
        return False
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE support_tickets SET status=?, updated_at=? WHERE id=?",
            (status, ts_display(), int(ticket_id)),
        )
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def delete_ticket(ticket_id: int) -> bool:
    with get_conn() as conn:
        conn.execute("DELETE FROM ticket_messages WHERE ticket_id=?", (int(ticket_id),))
        cur = conn.execute("DELETE FROM support_tickets WHERE id=?", (int(ticket_id),))
        ok = cur.rowcount > 0
    if ok:
        notify_db_write()
    return ok


def clear_closed_tickets(ticket_ids: Optional[list[int]] = None, owner_user_id: Optional[int] = None) -> int:
    with get_conn() as conn:
        user_clause = " AND user_id=?" if owner_user_id is not None else ""
        user_params = [int(owner_user_id)] if owner_user_id is not None else []
        if ticket_ids:
            clean_ids = [int(x) for x in ticket_ids if str(x).isdigit()]
            if not clean_ids:
                return 0
            ph = ",".join("?" for _ in clean_ids)
            closed_ids = [
                int(r["id"])
                for r in conn.execute(
                    f"SELECT id FROM support_tickets WHERE status='closed' AND id IN ({ph}){user_clause}",
                    clean_ids + user_params,
                ).fetchall()
            ]
        else:
            closed_ids = [
                int(r["id"])
                for r in conn.execute(
                    f"SELECT id FROM support_tickets WHERE status='closed'{user_clause}",
                    user_params,
                ).fetchall()
            ]
        if not closed_ids:
            return 0
        placeholders = ",".join("?" for _ in closed_ids)
        conn.execute(f"DELETE FROM ticket_messages WHERE ticket_id IN ({placeholders})", closed_ids)
        cur = conn.execute(f"DELETE FROM support_tickets WHERE id IN ({placeholders})", closed_ids)
        count = int(cur.rowcount or 0)
    if count > 0:
        notify_db_write()
    return count


def clear_all_tickets() -> int:
    """Owner-only emergency wipe: delete ALL open, approved, and closed tickets + chat history."""
    with get_conn() as conn:
        conn.execute("DELETE FROM ticket_messages")
        cur = conn.execute("DELETE FROM support_tickets")
        try:
            conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('support_tickets', 'ticket_messages')")
        except Exception:
            pass
        removed = int(cur.rowcount or 0)
    notify_db_write()
    return removed


def vacuum_database() -> int:
    """Physically reclaim disk space from deleted tickets/voice notes/images in SQLite."""
    try:
        conn = sqlite3.connect(AUTH_DB_PATH, timeout=30.0, isolation_level=None)
        try:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            conn.execute("VACUUM;")
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        finally:
            conn.close()
    except Exception:
        pass
    try:
        return int(os.path.getsize(AUTH_DB_PATH))
    except OSError:
        return 0


# ── Email Verification & Password Reset Codes ────────────────────────────────

def create_email_verification_code(email: str, ttl_minutes: int = 10) -> str:
    em = (email or "").strip().lower()
    code = f"{secrets.randbelow(900000) + 100000}"
    exp = (datetime.utcnow() + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute("UPDATE email_verifications SET used=1 WHERE lower(email)=? AND used=0", (em,))
        conn.execute(
            "INSERT INTO email_verifications(email, code, expires_at, used, created_at) VALUES(?,?,?,0,?)",
            (em, code, exp, ts_display()),
        )
    notify_db_write()
    return code


def verify_and_consume_email_code(email: str, code: str) -> bool:
    em = (email or "").strip().lower()
    c = (code or "").strip()
    if not em or not c:
        return False
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM email_verifications WHERE lower(email)=? AND code=? AND used=0 ORDER BY id DESC LIMIT 1",
            (em, c),
        ).fetchone()
        if not row:
            return False
        if is_expired(row["expires_at"]):
            conn.execute("UPDATE email_verifications SET used=1 WHERE id=?", (int(row["id"]),))
            return False
        conn.execute("UPDATE email_verifications SET used=1 WHERE id=?", (int(row["id"]),))
    notify_db_write()
    return True


def create_password_reset_code(user_id: int, ttl_minutes: int = 15) -> str:
    code = f"{secrets.randbelow(900000) + 100000}"
    exp = (datetime.utcnow() + timedelta(minutes=ttl_minutes)).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute("UPDATE password_resets SET used=1 WHERE user_id=? AND used=0", (int(user_id),))
        conn.execute(
            "INSERT INTO password_resets(user_id, code, expires_at, used, created_at) VALUES(?,?,?,0,?)",
            (int(user_id), code, exp, ts_display()),
        )
    notify_db_write()
    return code


def verify_and_consume_password_reset_code(user_id: int, code: str) -> bool:
    c = (code or "").strip()
    if not c:
        return False
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM password_resets WHERE user_id=? AND code=? AND used=0 ORDER BY id DESC LIMIT 1",
            (int(user_id), c),
        ).fetchone()
        if not row:
            return False
        if is_expired(row["expires_at"]):
            conn.execute("UPDATE password_resets SET used=1 WHERE id=?", (int(row["id"]),))
            return False
        conn.execute("UPDATE password_resets SET used=1 WHERE id=?", (int(row["id"]),))
    notify_db_write()
    return True


# ── ELITE SHIELD v4.0: Per-User Variables, Activity Logs, Account Upgrade/Rename/HWID-Reset ──

def get_user_variable(application_id: int, username: str, var_key: str) -> Optional[str]:
    u = (username or "").strip()
    k = (var_key or "").strip()
    if not u or not k:
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT var_value FROM user_variables WHERE application_id=? AND username=? AND var_key=?",
            (int(application_id), u, k),
        ).fetchone()
        return row["var_value"] if row else None


def set_user_variable(application_id: int, username: str, var_key: str, var_value: str) -> bool:
    u = (username or "").strip()
    k = (var_key or "").strip()[:120]
    v = str(var_value or "")[:4096]
    if not u or not k:
        return False
    now = ts_display()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_variables(application_id, username, var_key, var_value, updated_at)
            VALUES(?,?,?,?,?)
            ON CONFLICT(application_id, username, var_key)
            DO UPDATE SET var_value=excluded.var_value, updated_at=excluded.updated_at
            """,
            (int(application_id), u, k, v, now),
        )
    notify_db_write()
    return True


def add_app_log(owner_user_id: int, application_id: int, username: str, hwid: str, ip: str, message: str) -> None:
    msg = (message or "").strip()[:500]
    if not msg:
        return
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO app_activity_logs(owner_user_id, application_id, username, hwid, ip, message, created_at)
            VALUES(?,?,?,?,?,?,?)
            """,
            (int(owner_user_id), int(application_id), (username or "")[:80], (hwid or "")[:160], (ip or "")[:64], msg, ts_display()),
        )
        # Cap at latest 500 logs per app to keep SQLite compact
        conn.execute(
            """
            DELETE FROM app_activity_logs
            WHERE application_id=? AND id NOT IN (
                SELECT id FROM app_activity_logs WHERE application_id=? ORDER BY id DESC LIMIT 500
            )
            """,
            (int(application_id), int(application_id)),
        )
    notify_db_write()


def list_app_logs(application_id: int, limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM app_activity_logs WHERE application_id=? ORDER BY id DESC LIMIT ?",
            (int(application_id), int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]


def update_credential_username(cred_id: int, application_id: int, old_username: str, new_username: str) -> bool:
    nu = (new_username or "").strip()
    if not nu or len(nu) < 2 or len(nu) > 64:
        return False
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT id FROM auth_credentials WHERE application_id=? AND username=? AND id!=?",
            (int(application_id), nu, int(cred_id)),
        ).fetchone()
        if exists:
            return False
        conn.execute("UPDATE auth_credentials SET username=? WHERE id=?", (nu, int(cred_id)))
        conn.execute(
            "UPDATE user_variables SET username=? WHERE application_id=? AND username=?",
            (nu, int(application_id), old_username),
        )
    notify_db_write()
    return True


def update_credential_password(cred_id: int, new_password: str) -> bool:
    pw = (new_password or "").strip()
    if len(pw) < 3:
        return False
    with get_conn() as conn:
        conn.execute("UPDATE auth_credentials SET password=? WHERE id=?", (pw, int(cred_id)))
    notify_db_write()
    return True


def extend_credential_expiry(cred_id: int, extra_days: int) -> str:
    days_to_add = max(1, int(extra_days or 30))
    with get_conn() as conn:
        row = conn.execute("SELECT expires_at FROM auth_credentials WHERE id=?", (int(cred_id),)).fetchone()
        base_dt = datetime.utcnow()
        if row and row["expires_at"]:
            for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M"):
                try:
                    parsed = datetime.strptime(row["expires_at"], fmt)
                    if parsed > base_dt:
                        base_dt = parsed
                    break
                except Exception:
                    pass
        new_exp = (base_dt + timedelta(days=days_to_add)).strftime("%d/%m/%Y")
        conn.execute("UPDATE auth_credentials SET expires_at=?, active=1 WHERE id=?", (new_exp, int(cred_id)))
    notify_db_write()
    return new_exp


def get_latest_app_file(application_id: int) -> Optional[dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM app_files WHERE application_id=? ORDER BY id DESC LIMIT 1",
            (int(application_id),),
        ).fetchone()
        return dict(row) if row else None
