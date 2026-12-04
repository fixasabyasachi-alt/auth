"""
ELITE AUTH — Serverless Discord Slash-Command Bot (HTTP Interactions Endpoint)
Runs 24/7 natively on Vercel Serverless (₹0 Lifetime Free, zero WebSocket/Render needed).

Supports:
- Official Discord Ed25519 signature verification (PyNaCl)
- Automatic Application ID & Public Key (verify_key) discovery via Bot Token
- Instant Guild + Global Slash Command registration via Discord REST API v10
- Live Application Autocomplete dropdowns
- All 10 ELITE AUTH Slash Commands (/help, /apps, /genkey, /extendkey, /delkey,
  /createuser, /resethwid, /extenduser, /userinfo, /deluser)
- Server (Guild) ID, Allowed Manager Role ID, and Channel ID security locks
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

import requests

from database import db

DISCORD_API = "https://discord.com/api/v10"

# Strictly isolated per-owner activity logs: { owner_user_id: [ {time, level, message, user}, ... ] }
_OWNER_BOT_LOGS: dict[int, list[dict[str, str]]] = {}
_MAX_OWNER_LOGS = 50


def add_owner_log(owner_user_id: int, level: str, message: str, actor: str = "System") -> None:
    uid = int(owner_user_id)
    buf = _OWNER_BOT_LOGS.setdefault(uid, [])
    buf.append({
        "time": datetime.now(timezone.utc).strftime("%H:%M:%S"),
        "level": level,
        "message": message,
        "user": actor,
    })
    if len(buf) > _MAX_OWNER_LOGS:
        del buf[:-_MAX_OWNER_LOGS]


def get_owner_logs(owner_user_id: int) -> list[dict[str, str]]:
    return list(_OWNER_BOT_LOGS.get(int(owner_user_id), []))

# Discord Interaction Types
INTERACTION_PING = 1
INTERACTION_APPLICATION_COMMAND = 2
INTERACTION_AUTOCOMPLETE = 4

# Discord Interaction Callback Types
CALLBACK_PONG = 1
CALLBACK_CHANNEL_MESSAGE = 4
CALLBACK_AUTOCOMPLETE_RESULT = 8

# Discord Option Types
OPT_STRING = 3
OPT_INTEGER = 4

SLASH_COMMANDS: list[dict[str, Any]] = [
    {
        "name": "help",
        "description": "Show all ELITE AUTH bot commands",
    },
    {
        "name": "apps",
        "description": "List all applications on your ELITE AUTH platform",
    },
    {
        "name": "genkey",
        "description": "Generate license keys with application selection",
        "options": [
            {"name": "app", "description": "Application name or ID", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "days", "description": "Duration in days (default 30)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 3650},
            {"name": "count", "description": "Number of keys to generate (1-25)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 25},
        ],
    },
    {
        "name": "extendkey",
        "description": "Extend duration of an existing license key",
        "options": [
            {"name": "key", "description": "License key value", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Extra days to add", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
        ],
    },
    {
        "name": "delkey",
        "description": "Permanently delete a license key",
        "options": [
            {"name": "key", "description": "License key value to delete", "type": OPT_STRING, "required": True},
        ],
    },
    {
        "name": "createuser",
        "description": "Create a new user account with application selection",
        "options": [
            {"name": "app", "description": "Application name or ID", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "User account username", "type": OPT_STRING, "required": True},
            {"name": "password", "description": "User account password", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Subscription duration in days (default 30)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 3650},
        ],
    },
    {
        "name": "resethwid",
        "description": "Reset and unlock HWID for a user account",
        "options": [
            {"name": "username", "description": "Username to reset HWID for", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Application name or ID (optional)", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "extenduser",
        "description": "Extend user subscription time in days",
        "options": [
            {"name": "username", "description": "Username to extend", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Extra days to add", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
            {"name": "app", "description": "Application name or ID (optional)", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "userinfo",
        "description": "View user account details, expiry, and HWID status",
        "options": [
            {"name": "username", "description": "Username to inspect", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Application name or ID (optional)", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "deluser",
        "description": "Permanently delete a user account",
        "options": [
            {"name": "username", "description": "Username to delete", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Application name or ID (optional)", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
]


def verify_signature(public_key_hex: str, signature_hex: str, timestamp: str, raw_body: bytes) -> bool:
    """Verify Discord's Ed25519 cryptographic signature headers."""
    pk = (public_key_hex or "").strip()
    sig = (signature_hex or "").strip()
    ts = (timestamp or "").strip()
    if not pk or not sig or not ts:
        return False
    try:
        from nacl.signing import VerifyKey
        vk = VerifyKey(bytes.fromhex(pk))
        vk.verify(ts.encode("utf-8") + raw_body, bytes.fromhex(sig))
        return True
    except Exception:
        return False


def _embed(title: str, description: str = "", color: int = 0xEF233C, fields: Optional[list[dict]] = None) -> dict:
    emb: dict[str, Any] = {
        "title": title,
        "description": description,
        "color": color,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "footer": {"text": "ELITE AUTH • Serverless Discord Bot"},
    }
    if fields:
        emb["fields"] = fields
    return emb


def _reply(embed: dict, ephemeral: bool = False) -> dict:
    data: dict[str, Any] = {"embeds": [embed]}
    if ephemeral:
        data["flags"] = 64
    return {"type": CALLBACK_CHANNEL_MESSAGE, "data": data}


def _owner_role(owner_user_id: int) -> str:
    u = db.get_platform_user_by_id(owner_user_id)
    return (u or {}).get("role") or "free_user"


def _resolve_app(owner_user_id: int, role: str, app_query: str) -> Optional[dict]:
    apps = db.list_applications(owner_user_id, role)
    q = (app_query or "").strip().lower()
    if not q:
        return apps[0] if len(apps) == 1 else None
    for a in apps:
        if str(a["id"]) == q or str(a.get("app_id") or "").lower() == q or str(a.get("name") or "").strip().lower() == q:
            return a
    for a in apps:
        if q in str(a.get("name") or "").lower():
            return a
    return None


def _resolve_cred(owner_user_id: int, role: str, username: str, app_query: str = "") -> Optional[dict]:
    app_id = None
    if app_query:
        app_row = _resolve_app(owner_user_id, role, app_query)
        if not app_row:
            return None
        app_id = int(app_row["id"])
    creds = db.list_auth_credentials(owner_user_id, role, application_id=app_id)
    u_low = (username or "").strip().lower()
    for c in creds:
        if str(c.get("username") or "").strip().lower() == u_low:
            return c
    return None


def _check_access(conf: dict, payload: dict) -> Optional[str]:
    """Enforce Guild ID, Role ID, and Channel ID security locks."""
    if not int(conf.get("is_enabled") or 0):
        return "Discord Bot is currently disabled in ELITE AUTH Dashboard."

    guild_lock = (conf.get("guild_id") or "").strip()
    req_guild = str(payload.get("guild_id") or "").strip()
    if guild_lock and req_guild != guild_lock:
        return "Access denied: This bot is locked to a different Discord server."

    channel_lock = (conf.get("channel_id") or "").strip()
    req_channel = str(payload.get("channel_id") or "").strip()
    if channel_lock and req_channel != channel_lock:
        return f"Commands are restricted to channel <#{channel_lock}>."

    role_lock = (conf.get("role_id") or "").strip()
    if role_lock:
        member = payload.get("member") or {}
        roles = [str(r) for r in (member.get("roles") or [])]
        perms_raw = member.get("permissions") or "0"
        try:
            is_admin = bool(int(perms_raw) & 0x8)
        except Exception:
            is_admin = False
        if not is_admin and role_lock not in roles:
            return "Permission denied: You need the configured Manager Role (or Server Administrator) to run ELITE AUTH commands."

    return None


def sync_slash_commands(owner_user_id: int) -> tuple[bool, str, dict]:
    """Fetch application_id & verify_key from Discord and register all 10 slash commands."""
    conf = db.get_discord_bot_config(owner_user_id)
    token = (conf.get("bot_token") or "").strip()
    if not token:
        return False, "Save your Discord Bot Token first.", conf

    headers = {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }
    try:
        me = requests.get(f"{DISCORD_API}/oauth2/applications/@me", headers=headers, timeout=10)
        if me.status_code != 200:
            detail = ""
            try:
                detail = me.json().get("message") or ""
            except Exception:
                detail = me.text[:150]
            return False, f"Invalid Discord Bot Token ({me.status_code}): {detail}", conf
        app_info = me.json()
        app_id = str(app_info.get("id") or "").strip()
        verify_key = str(app_info.get("verify_key") or "").strip()
        bot_name = str(app_info.get("name") or "ELITE AUTH Bot").strip()
        if not app_id:
            return False, "Could not resolve Discord Application ID from Bot Token.", conf

        # Prevent two different platform accounts from colliding on the exact same Discord Bot App ID
        existing_app_owner = db.get_discord_bot_config_by_app_id(app_id)
        if existing_app_owner and int(existing_app_owner.get("owner_user_id") or 0) != int(owner_user_id):
            return (
                False,
                "This Discord Bot Application is already linked to another ELITE AUTH account. Please create your own Discord Bot in the Developer Portal.",
                conf,
            )

        # Persist auto-discovered application_id, verify_key (public_key), and bot_name
        updated_conf = db.save_discord_bot_config(
            owner_user_id=owner_user_id,
            bot_token=token,
            guild_id=conf.get("guild_id") or "",
            role_id=conf.get("role_id") or "",
            channel_id=conf.get("channel_id") or "",
            bot_prefix=conf.get("bot_prefix") or "!",
            is_enabled=1,
            activity_status=conf.get("activity_status") or "ELITE AUTH v2.0",
            public_key=verify_key or conf.get("public_key") or "",
            application_id=app_id,
            bot_name=bot_name,
        )

        # Register global slash commands
        synced_targets = []
        r_glob = requests.put(
            f"{DISCORD_API}/applications/{app_id}/commands",
            headers=headers,
            json=SLASH_COMMANDS,
            timeout=12,
        )
        if r_glob.status_code in (200, 201):
            synced_targets.append("Global")

        # Also register Guild-scoped slash commands for 0-second instant availability!
        guild_id = (conf.get("guild_id") or "").strip()
        if guild_id:
            r_guild = requests.put(
                f"{DISCORD_API}/applications/{app_id}/guilds/{guild_id}/commands",
                headers=headers,
                json=SLASH_COMMANDS,
                timeout=12,
            )
            if r_guild.status_code in (200, 201):
                synced_targets.append(f"Server {guild_id}")

        if not synced_targets:
            add_owner_log(owner_user_id, "error", f"Slash command sync failed (HTTP {r_glob.status_code})")
            return False, f"Discord command sync failed (HTTP {r_glob.status_code}): {r_glob.text[:200]}", updated_conf

        add_owner_log(owner_user_id, "success", f"Synced {len(SLASH_COMMANDS)} slash commands for '{bot_name}' ({', '.join(synced_targets)})")
        return (
            True,
            f"Synced {len(SLASH_COMMANDS)} slash commands for '{bot_name}' ({', '.join(synced_targets)})!",
            updated_conf,
        )
    except Exception as exc:
        return False, f"Discord API error: {exc}", conf


def handle_interaction(owner_user_id: int, payload: dict) -> dict:
    """Process verified Discord HTTP Interaction payload (PING, Autocomplete, or Slash Command)."""
    itype = int(payload.get("type") or 0)
    if itype == INTERACTION_PING:
        return {"type": CALLBACK_PONG}

    conf = db.get_discord_bot_config(owner_user_id)
    role = _owner_role(owner_user_id)

    # Autocomplete dropdown for `app` option
    if itype == INTERACTION_AUTOCOMPLETE:
        data = payload.get("data") or {}
        focused_val = ""
        for opt in (data.get("options") or []):
            if opt.get("focused"):
                focused_val = str(opt.get("value") or "").strip().lower()
                break
        apps = db.list_applications(owner_user_id, role)
        choices = []
        for a in apps:
            name = str(a.get("name") or f"App #{a['id']}")
            if not focused_val or focused_val in name.lower() or focused_val in str(a["id"]):
                choices.append({"name": name[:100], "value": name[:100]})
            if len(choices) >= 25:
                break
        return {"type": CALLBACK_AUTOCOMPLETE_RESULT, "data": {"choices": choices}}

    if itype != INTERACTION_APPLICATION_COMMAND:
        return _reply(_embed("Unsupported Interaction", "Only slash commands are supported.", 0xF59E0B), ephemeral=True)

    # Check Seller Plan / Owner permission on ELITE AUTH side
    if role != "superadmin":
        sub = db.evaluate_user_subscription(owner_user_id, auto_pause=True)
        if sub.get("is_expired") or not sub.get("discord_bot_active"):
            return _reply(_embed("Plan Required", "Discord Bot requires an active Seller Plan on ELITE AUTH.", 0xEF4444), ephemeral=True)

    # Enforce Guild / Role / Channel locks
    access_err = _check_access(conf, payload)
    if access_err:
        return _reply(_embed("Access Denied", access_err, 0xEF4444), ephemeral=True)

    data = payload.get("data") or {}
    cmd = str(data.get("name") or "").strip().lower()
    opts = {str(o.get("name") or ""): o.get("value") for o in (data.get("options") or [])}
    actor_user = ((payload.get("member") or {}).get("user") or payload.get("user") or {}).get("username") or "DiscordUser"
    add_owner_log(owner_user_id, "info", f"Executed /{cmd}", actor=str(actor_user))

    # ── /help ──
    if cmd == "help":
        return _reply(_embed(
            "ELITE AUTH — Slash Commands",
            "Control your entire ELITE AUTH licensing panel directly from Discord (24/7 Serverless).",
            0xEF233C,
            fields=[
                {"name": "📱 Applications", "value": "`/apps` — List all applications", "inline": False},
                {"name": "🔑 Licenses", "value": "`/genkey` — Generate license keys\n`/extendkey` — Extend key expiry\n`/delkey` — Delete a license key", "inline": False},
                {"name": "👤 Users", "value": "`/createuser` — Create user account\n`/resethwid` — Reset & unlock user HWID\n`/extenduser` — Extend user subscription\n`/userinfo` — Inspect user details\n`/deluser` — Delete user account", "inline": False},
            ],
        ))

    # ── /apps ──
    if cmd == "apps":
        apps = db.list_applications(owner_user_id, role)
        if not apps:
            return _reply(_embed("No Applications", "Create an application in your ELITE AUTH Dashboard first.", 0xF59E0B))
        fields = []
        for a in apps[:20]:
            st = "Paused" if a.get("paused") else "Active"
            fields.append({
                "name": f"📦 {a['name']} (ID: `{a['id']}`)",
                "value": f"Status: **{st}** · Users: `{a.get('credential_count', 0)}` · Keys: `{a.get('key_count', 0)}` · Ver: `{a.get('version', '1.0')}`",
                "inline": False,
            })
        return _reply(_embed(f"Registered Applications ({len(apps)})", "All apps synced with ELITE AUTH:", 0x22C55E, fields=fields))

    # ── /genkey ──
    if cmd == "genkey":
        app_row = _resolve_app(owner_user_id, role, str(opts.get("app") or ""))
        if not app_row:
            return _reply(_embed("Application Not Found", f"No application matched `{opts.get('app')}`. Run `/apps` to see valid names.", 0xEF4444), ephemeral=True)
        days = max(1, min(3650, int(opts.get("days") or 30)))
        count = max(1, min(25, int(opts.get("count") or 1)))
        created_keys = []
        for _ in range(count):
            k = db.create_license_key(
                owner_user_id=int(app_row["owner_user_id"]),
                application_id=int(app_row["id"]),
                days=days,
                notes="Generated via Discord Bot",
            )
            created_keys.append(k["key_value"])
        key_block = "\n".join(created_keys)
        return _reply(_embed(
            f"Generated {len(created_keys)} License Key(s)",
            f"```\n{key_block}\n```",
            0x22C55E,
            fields=[
                {"name": "Application", "value": f"`{app_row['name']}`", "inline": True},
                {"name": "Duration", "value": f"`{days} Days`", "inline": True},
            ],
        ))

    # ── /extendkey ──
    if cmd == "extendkey":
        kval = str(opts.get("key") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        krow = db.get_license_key_by_value(kval, None if role == "superadmin" else owner_user_id)
        if not krow:
            return _reply(_embed("Key Not Found", f"License key `{kval}` was not found.", 0xEF4444), ephemeral=True)
        ok = db.extend_license_key(int(krow["id"]), owner_user_id, role, days)
        if not ok:
            return _reply(_embed("Extend Failed", "Could not extend that license key.", 0xEF4444), ephemeral=True)
        return _reply(_embed("License Key Extended", f"Key `{kval}` extended by **+{days} days**.", 0x22C55E))

    # ── /delkey ──
    if cmd == "delkey":
        kval = str(opts.get("key") or "").strip()
        krow = db.get_license_key_by_value(kval, None if role == "superadmin" else owner_user_id)
        if not krow:
            return _reply(_embed("Key Not Found", f"License key `{kval}` was not found.", 0xEF4444), ephemeral=True)
        db.delete_license_key(int(krow["id"]))
        return _reply(_embed("License Key Deleted", f"Key `{kval}` has been permanently deleted.", 0xEF233C))

    # ── /createuser ──
    if cmd == "createuser":
        app_row = _resolve_app(owner_user_id, role, str(opts.get("app") or ""))
        if not app_row:
            return _reply(_embed("Application Not Found", f"No application matched `{opts.get('app')}`.", 0xEF4444), ephemeral=True)
        username = str(opts.get("username") or "").strip()
        password = str(opts.get("password") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        if not username or not password:
            return _reply(_embed("Invalid Input", "Username and password are required.", 0xEF4444), ephemeral=True)
        if db.get_credential_by_username(int(app_row["id"]), username):
            return _reply(_embed("Already Exists", f"User `{username}` already exists in `{app_row['name']}`.", 0xF59E0B), ephemeral=True)
        db.create_auth_credential(
            owner_user_id=int(app_row["owner_user_id"]),
            application_id=int(app_row["id"]),
            username=username,
            password=password,
            days=days,
            hwid="none",
            notes="Created via Discord Bot",
        )
        return _reply(_embed(
            "User Account Created",
            f"Account `{username}` is ready for login.",
            0x22C55E,
            fields=[
                {"name": "Username", "value": f"`{username}`", "inline": True},
                {"name": "Password", "value": f"`{password}`", "inline": True},
                {"name": "Duration", "value": f"`{days} Days`", "inline": True},
                {"name": "Application", "value": f"`{app_row['name']}`", "inline": True},
                {"name": "HWID Lock", "value": "`Auto-Lock (Unbound)`", "inline": True},
            ],
        ))

    # ── /resethwid ──
    if cmd == "resethwid":
        username = str(opts.get("username") or "").strip()
        cred = _resolve_cred(owner_user_id, role, username, str(opts.get("app") or ""))
        if not cred:
            return _reply(_embed("User Not Found", f"No user named `{username}` found.", 0xEF4444), ephemeral=True)
        if role != "superadmin" and "anti-crack" in str(cred.get("banned") or "").lower():
            return _reply(_embed("Owner Protected", "Cannot reset HWID on a Security Blacklisted user. Contact Main Owner.", 0xEF4444), ephemeral=True)
        db.update_credential_hwid(int(cred["id"]), "none")
        return _reply(_embed("HWID Reset", f"HWID unlocked & reset for `{cred['username']}`.", 0x22C55E))

    # ── /extenduser ──
    if cmd == "extenduser":
        username = str(opts.get("username") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        cred = _resolve_cred(owner_user_id, role, username, str(opts.get("app") or ""))
        if not cred:
            return _reply(_embed("User Not Found", f"No user named `{username}` found.", 0xEF4444), ephemeral=True)
        db.extend_auth_credential(int(cred["id"]), owner_user_id, role, days)
        return _reply(_embed("Subscription Extended", f"Added **+{days} days** to `{cred['username']}`.", 0x22C55E))

    # ── /userinfo ──
    if cmd == "userinfo":
        username = str(opts.get("username") or "").strip()
        cred = _resolve_cred(owner_user_id, role, username, str(opts.get("app") or ""))
        if not cred:
            return _reply(_embed("User Not Found", f"No user named `{username}` found.", 0xEF4444), ephemeral=True)
        is_sec_ban = "anti-crack" in str(cred.get("banned") or "").lower()
        status_str = "BLACKLISTED" if is_sec_ban else ("Banned" if cred.get("banned") else ("Active" if cred.get("active") else "Paused"))
        return _reply(_embed(
            f"User Info — {cred['username']}",
            f"Application: **{cred.get('app_name') or ('App #' + str(cred.get('application_id')))}**",
            0x3B82F6,
            fields=[
                {"name": "Status", "value": f"`{status_str}`", "inline": True},
                {"name": "Expires At", "value": f"`{cred.get('expires_at') or 'Never'}`", "inline": True},
                {"name": "Password", "value": f"`{cred.get('password') or '••••'}`", "inline": True},
                {"name": "HWID", "value": f"`{cred.get('hwid') or 'none'}`", "inline": False},
                {"name": "Created", "value": f"`{cred.get('created_at') or '—'}`", "inline": True},
            ],
        ))

    # ── /deluser ──
    if cmd == "deluser":
        username = str(opts.get("username") or "").strip()
        cred = _resolve_cred(owner_user_id, role, username, str(opts.get("app") or ""))
        if not cred:
            return _reply(_embed("User Not Found", f"No user named `{username}` found.", 0xEF4444), ephemeral=True)
        db.delete_auth_credential(int(cred["id"]), owner_user_id, role)
        return _reply(_embed("User Deleted", f"Account `{cred['username']}` permanently deleted.", 0xEF233C))

    return _reply(_embed("Unknown Command", f"Command `/{cmd}` is not recognized. Run `/help`.", 0xF59E0B), ephemeral=True)
