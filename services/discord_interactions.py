"""
ELITE AUTH — Official Discord Bot HTTP Interactions, Multi-App Seller API & 6-Month Promo Verifier
Runs 24/7 natively on Vercel Serverless (HTTP Interactions + REST Promo Channel Sync).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import quote

import requests

from database import db

DISCORD_API = "https://discord.com/api/v10"

_OWNER_BOT_LOGS: dict[int, list[dict[str, str]]] = {}
_MAX_OWNER_LOGS = 60

EMAIL_EXTRACT_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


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


# Discord Interaction Types & Callbacks
INTERACTION_PING = 1
INTERACTION_APPLICATION_COMMAND = 2
INTERACTION_AUTOCOMPLETE = 4

CALLBACK_PONG = 1
CALLBACK_CHANNEL_MESSAGE = 4
CALLBACK_AUTOCOMPLETE_RESULT = 8

OPT_STRING = 3
OPT_INTEGER = 4

SLASH_COMMANDS: list[dict[str, Any]] = [
    {
        "name": "help",
        "description": "Show all ELITE AUTH Official Discord Bot commands",
    },
    {
        "name": "manage-app",
        "description": "Add, list, or remove your Seller API applications",
        "options": [
            {
                "name": "action",
                "description": "Action to perform (add / list / remove)",
                "type": OPT_STRING,
                "required": True,
                "choices": [
                    {"name": "Add Application (Seller API)", "value": "add"},
                    {"name": "List My Applications", "value": "list"},
                    {"name": "Remove Application", "value": "remove"},
                ],
            },
            {"name": "name", "description": "Custom application name", "type": OPT_STRING, "required": False},
            {"name": "seller_key", "description": "Your ELITE AUTH Seller API key (only for add)", "type": OPT_STRING, "required": False},
        ],
    },
    {
        "name": "apps",
        "description": "List all Seller API applications you linked to ELITE AUTH Bot",
    },
    {
        "name": "genkey",
        "description": "Generate license keys for a selected application",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "days", "description": "Duration in days (default 30)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 3650},
            {"name": "count", "description": "Number of keys to generate (1-25)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 25},
        ],
    },
    {
        "name": "extendkey",
        "description": "Extend duration of an existing license key",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "key", "description": "License key value", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Extra days to add", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
        ],
    },
    {
        "name": "delkey",
        "description": "Permanently delete a license key",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "key", "description": "License key value to delete", "type": OPT_STRING, "required": True},
        ],
    },
    {
        "name": "createuser",
        "description": "Create a new user account in a selected application",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "User account username", "type": OPT_STRING, "required": True},
            {"name": "password", "description": "User account password", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Subscription duration in days (default 30)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 3650},
        ],
    },
    {
        "name": "resethwid",
        "description": "Reset and unlock HWID for a user account",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "Username to reset HWID for", "type": OPT_STRING, "required": True},
        ],
    },
    {
        "name": "extenduser",
        "description": "Extend user subscription time in days",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "Username to extend", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Extra days to add", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
        ],
    },
    {
        "name": "userinfo",
        "description": "View user account details, expiry, and HWID status",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "Username to inspect", "type": OPT_STRING, "required": True},
        ],
    },
    {
        "name": "deluser",
        "description": "Permanently delete a user account",
        "options": [
            {"name": "app", "description": "Select your registered application", "type": OPT_STRING, "required": True, "autocomplete": True},
            {"name": "username", "description": "Username to delete", "type": OPT_STRING, "required": True},
        ],
    },
]


def verify_signature(public_key_hex: str, signature_hex: str, timestamp: str, raw_body: bytes) -> bool:
    """Verify Discord Ed25519 cryptographic signature headers."""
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
        "footer": {"text": "ELITE AUTH • Official Discord Bot"},
    }
    if fields:
        emb["fields"] = fields
    return emb


def _reply(embed: dict, ephemeral: bool = False) -> dict:
    data: dict[str, Any] = {"embeds": [embed]}
    if ephemeral:
        data["flags"] = 64
    return {"type": CALLBACK_CHANNEL_MESSAGE, "data": data}


def _extract_discord_actor(payload: dict) -> tuple[str, str, str]:
    """Return (discord_user_id, discord_username, guild_id) from interaction payload."""
    user_obj = (payload.get("member") or {}).get("user") or payload.get("user") or {}
    d_uid = str(user_obj.get("id") or "").strip()
    d_name = str(user_obj.get("username") or "DiscordUser").strip()
    g_id = str(payload.get("guild_id") or "").strip()
    return d_uid, d_name, g_id


def _linked_platform_user_id(discord_user_id: str) -> int:
    if not discord_user_id:
        return 0
    try:
        u = db.get_platform_user_by_oauth("discord", discord_user_id)
        if u:
            return int(u["id"])
    except Exception:
        pass
    return 0


def sync_official_slash_commands() -> tuple[bool, str, dict]:
    """Verify Official Bot Token, resolve Client ID + Public Key, and sync all slash commands."""
    conf = db.get_official_discord_settings()
    token = (conf.get("bot_token") or "").strip()
    if not token:
        return False, "Save the Official Discord Bot Token first.", conf

    headers = {
        "Authorization": f"Bot {token}",
        "Content-Type": "application/json",
    }
    try:
        me = requests.get(f"{DISCORD_API}/oauth2/applications/@me", headers=headers, timeout=10)
        if me.status_code != 200:
            detail = me.text[:150]
            try:
                detail = me.json().get("message") or detail
            except Exception:
                pass
            return False, f"Invalid Discord Bot Token ({me.status_code}): {detail}", conf

        app_info = me.json()
        app_id = str(app_info.get("id") or "").strip()
        verify_key = str(app_info.get("verify_key") or "").strip()
        bot_name = str(app_info.get("name") or "ELITE AUTH Official").strip()
        if not app_id:
            return False, "Could not resolve Discord Application ID.", conf

        updated = db.save_official_discord_settings({
            "bot_client_id": app_id,
            "bot_public_key": verify_key or conf.get("bot_public_key") or "",
            "bot_name": bot_name,
            "bot_invite_url": conf.get("bot_invite_url") or f"https://discord.com/oauth2/authorize?client_id={app_id}&permissions=8&scope=bot%20applications.commands",
            "bot_enabled": True,
        })

        synced_targets = []
        r_glob = requests.put(
            f"{DISCORD_API}/applications/{app_id}/commands",
            headers=headers,
            json=SLASH_COMMANDS,
            timeout=12,
        )
        if r_glob.status_code in (200, 201):
            synced_targets.append("Global")

        guild_id = (updated.get("guild_id") or "").strip()
        if guild_id:
            r_guild = requests.put(
                f"{DISCORD_API}/applications/{app_id}/guilds/{guild_id}/commands",
                headers=headers,
                json=SLASH_COMMANDS,
                timeout=12,
            )
            if r_guild.status_code in (200, 201):
                synced_targets.append(f"Official Server {guild_id}")

        if not synced_targets:
            add_owner_log(1, "error", f"Official slash command sync failed ({r_glob.status_code})")
            return False, f"Command sync failed ({r_glob.status_code}): {r_glob.text[:180]}", updated

        add_owner_log(1, "success", f"Synced {len(SLASH_COMMANDS)} commands for '{bot_name}' ({', '.join(synced_targets)})")
        return True, f"Official Bot '{bot_name}' synced ({', '.join(synced_targets)})!", updated
    except Exception as exc:
        return False, f"Discord API error: {exc}", conf


def sync_slash_commands(owner_user_id: int) -> tuple[bool, str, dict]:
    """Legacy wrapper — delegates to Official Bot command sync for Owner."""
    ok, msg, updated = sync_official_slash_commands()
    return ok, msg, updated


def extract_email_candidate(text: str) -> str:
    m = EMAIL_EXTRACT_RE.search((text or "").strip())
    return m.group(0).strip().lower() if m else ""


def add_discord_reaction(bot_token: str, channel_id: str, message_id: str, emoji: str) -> bool:
    if not (bot_token and channel_id and message_id and emoji):
        return False
    encoded = quote(emoji, safe="")
    try:
        r = requests.put(
            f"{DISCORD_API}/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me",
            headers={"Authorization": f"Bot {bot_token}"},
            timeout=8,
        )
        return r.status_code in (200, 204)
    except Exception:
        return False


def poll_official_promo_channel() -> dict:
    """
    Fetch recent messages in the configured #request-to-get-6month-seller-plan channel,
    verify registered Gmail + lifetime uniqueness per Discord user / Gmail, grant 180d Seller Plan,
    and react ✅ or ❌ directly via Discord REST API.
    """
    conf = db.get_official_discord_settings()
    token = (conf.get("bot_token") or "").strip()
    channel_id = (conf.get("promo_channel_id") or "").strip()
    guild_id = (conf.get("guild_id") or "").strip()
    if not token or not channel_id:
        return {"ok": False, "processed": 0, "message": "Official Bot Token or Promo Channel ID is not configured."}

    headers = {"Authorization": f"Bot {token}"}
    params: dict[str, Any] = {"limit": 50}
    if conf.get("last_message_id"):
        params["after"] = conf["last_message_id"]

    try:
        resp = requests.get(f"{DISCORD_API}/channels/{channel_id}/messages", headers=headers, params=params, timeout=12)
        if resp.status_code != 200:
            return {"ok": False, "processed": 0, "message": f"Discord fetch failed ({resp.status_code}): {resp.text[:160]}"}
        msgs = resp.json() or []
    except Exception as exc:
        return {"ok": False, "processed": 0, "message": f"Discord REST error: {exc}"}

    if not isinstance(msgs, list) or not msgs:
        return {"ok": True, "processed": 0, "granted": 0, "rejected": 0, "message": "No new promo messages."}

    # Process oldest -> newest
    msgs_sorted = sorted(msgs, key=lambda m: int(m.get("id") or 0))
    granted = 0
    rejected = 0
    newest_id = conf.get("last_message_id") or ""

    for msg in msgs_sorted:
        mid = str(msg.get("id") or "").strip()
        if mid:
            newest_id = mid
        author = msg.get("author") or {}
        if author.get("bot"):
            continue

        # Skip if bot already reacted ✅ or ❌
        reactions = msg.get("reactions") or []
        already_reacted = any(r.get("me") and (r.get("emoji") or {}).get("name") in ("✅", "❌") for r in reactions)
        if already_reacted:
            continue

        d_uid = str(author.get("id") or "").strip()
        content = str(msg.get("content") or "").strip()
        candidate = extract_email_candidate(content) or content

        res = db.claim_discord_free_seller_plan(
            discord_user_id=d_uid,
            gmail=candidate,
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=mid,
            days=180,
        )
        add_discord_reaction(token, channel_id, mid, res["reaction"])
        if res.get("ok"):
            granted += 1
            add_owner_log(1, "success", f"Promo 6m Seller granted to {res.get('gmail')} (Discord {d_uid})", actor=str(author.get("username") or d_uid))
        else:
            rejected += 1
            add_owner_log(1, "warning", f"Promo rejected ({res.get('code')}): {res.get('gmail') or content[:40]}", actor=str(author.get("username") or d_uid))

    if newest_id and newest_id != conf.get("last_message_id"):
        db.save_official_discord_settings({"last_message_id": newest_id})

    return {
        "ok": True,
        "processed": granted + rejected,
        "granted": granted,
        "rejected": rejected,
        "message": f"Processed {granted + rejected} message(s): {granted} ✅ granted, {rejected} ❌ rejected.",
    }


def handle_official_interaction(payload: dict) -> dict:
    """Process Official ELITE AUTH Discord Bot slash commands & autocomplete using Seller API apps."""
    itype = int(payload.get("type") or 0)
    if itype == INTERACTION_PING:
        return {"type": CALLBACK_PONG}

    conf = db.get_official_discord_settings()
    if not conf.get("bot_enabled"):
        return _reply(_embed("Bot Paused", "Official ELITE AUTH Discord Bot is currently paused by administrator.", 0xEF4444), ephemeral=True)

    d_uid, d_name, g_id = _extract_discord_actor(payload)
    p_uid = _linked_platform_user_id(d_uid)

    if itype == INTERACTION_AUTOCOMPLETE:
        data = payload.get("data") or {}
        focused_val = ""
        for opt in (data.get("options") or []):
            if opt.get("focused"):
                focused_val = str(opt.get("value") or "").strip().lower()
                break
        apps = db.list_discord_managed_apps(platform_user_id=p_uid, discord_user_id=d_uid, guild_id=g_id)
        choices = []
        for a in apps:
            label = f"{a['custom_name']} ({a.get('app_name') or 'App'})"
            val = a["custom_name"]
            if not focused_val or focused_val in label.lower() or focused_val in str(a["id"]):
                choices.append({"name": label[:100], "value": val[:100]})
            if len(choices) >= 25:
                break
        return {"type": CALLBACK_AUTOCOMPLETE_RESULT, "data": {"choices": choices}}

    if itype != INTERACTION_APPLICATION_COMMAND:
        return _reply(_embed("Unsupported Interaction", "Only slash commands are supported.", 0xF59E0B), ephemeral=True)

    data = payload.get("data") or {}
    cmd = str(data.get("name") or "").strip().lower()
    opts = {str(o.get("name") or ""): o.get("value") for o in (data.get("options") or [])}
    add_owner_log(1, "info", f"Discord /{cmd} invoked", actor=f"{d_name} ({d_uid})")

    # ── /help ──
    if cmd == "help":
        return _reply(_embed(
            "ELITE AUTH — Official Discord Bot",
            "Add your Seller API applications, select any application, and generate keys or manage users in Discord.",
            0xEF233C,
            fields=[
                {"name": "1. Manage Applications (Seller API)", "value": "`/manage-app action:add name:<Name> seller_key:<Key>`\n`/manage-app action:list` · `/manage-app action:remove name:<Name>`\n`/apps` — View your linked applications", "inline": False},
                {"name": "2. Keys & Users (Select Application)", "value": "`/genkey app:<App> days:<30> count:<1>`\n`/extendkey` · `/delkey`\n`/createuser` · `/resethwid` · `/extenduser` · `/userinfo` · `/deluser`", "inline": False},
            ],
        ), ephemeral=True)

    # ── /manage-app ──
    if cmd == "manage-app":
        action = str(opts.get("action") or "list").strip().lower()
        name = str(opts.get("name") or "").strip()
        seller_key = str(opts.get("seller_key") or "").strip()

        if action == "add":
            if not name or not seller_key:
                return _reply(_embed("Missing Details", "Provide both `name` and `seller_key` when adding an application.", 0xEF4444), ephemeral=True)
            ok, msg, created = db.add_discord_managed_app(
                custom_name=name,
                seller_api_key=seller_key,
                platform_user_id=p_uid,
                discord_user_id=d_uid,
                guild_id=g_id,
            )
            if not ok or not created:
                return _reply(_embed("Failed to Add Application", msg, 0xEF4444), ephemeral=True)
            return _reply(_embed(
                "Application Added (Seller API Linked)",
                f"`{created['custom_name']}` is now ready for `/genkey` and user management.",
                0x22C55E,
                fields=[
                    {"name": "Display Name", "value": f"`{created['custom_name']}`", "inline": True},
                    {"name": "Linked App", "value": f"`{created.get('app_name') or 'App'}`", "inline": True},
                    {"name": "Seller API", "value": f"`{created['seller_api_key_masked']}`", "inline": True},
                ],
            ), ephemeral=True)

        if action == "remove":
            if not name:
                return _reply(_embed("Missing Name", "Provide the application `name` or ID to remove.", 0xEF4444), ephemeral=True)
            ok = db.delete_discord_managed_app(name, platform_user_id=p_uid, discord_user_id=d_uid)
            if not ok:
                return _reply(_embed("Not Found", f"No application named `{name}` found in your list.", 0xEF4444), ephemeral=True)
            return _reply(_embed("Application Removed", f"Removed `{name}` from your Discord Bot application list.", 0xEF233C), ephemeral=True)

        # list fallback
        cmd = "apps"

    # ── /apps ──
    if cmd == "apps":
        apps = db.list_discord_managed_apps(platform_user_id=p_uid, discord_user_id=d_uid, guild_id=g_id)
        if not apps:
            return _reply(_embed(
                "No Linked Applications",
                "Run `/manage-app action:add name:<CustomName> seller_key:<YourSellerAPIKey>` or add applications from the Website Dashboard -> **Discord Bot**.",
                0xF59E0B,
            ), ephemeral=True)
        fields = [
            {
                "name": f"{a['custom_name']} (#{a['id']})",
                "value": f"Platform App: **{a.get('app_name') or 'App'}** · Key: `{a['seller_api_key_masked']}`",
                "inline": False,
            }
            for a in apps[:20]
        ]
        return _reply(_embed(f"Linked Applications ({len(apps)})", "Select any of these names in `/genkey` or user commands:", 0x22C55E, fields=fields), ephemeral=True)

    # ── Commands requiring selected Seller API Application ──
    app_query = str(opts.get("app") or "").strip()
    ok_app, err_app, resolved = db.resolve_discord_managed_app_for_exec(
        app_query,
        platform_user_id=p_uid,
        discord_user_id=d_uid,
        guild_id=g_id,
    )
    if not ok_app or not resolved:
        return _reply(_embed("Application Selection Failed", err_app, 0xEF4444), ephemeral=True)

    app_id = int(resolved["application_id"])
    app_owner_id = int(resolved["owner_user_id"])
    display_app = f"{resolved['custom_name']} ({resolved['app_name']})"

    # ── /genkey ──
    if cmd == "genkey":
        days = max(1, min(3650, int(opts.get("days") or 30)))
        count = max(1, min(25, int(opts.get("count") or 1)))
        created_keys = [
            db.create_license_key(
                owner_user_id=app_owner_id,
                application_id=app_id,
                days=days,
                notes=f"Generated via Official Discord Bot ({d_name})",
            )["key_value"]
            for _ in range(count)
        ]
        key_block = "\n".join(created_keys)
        return _reply(_embed(
            f"Generated {len(created_keys)} License Key(s)",
            f"```\n{key_block}\n```",
            0x22C55E,
            fields=[
                {"name": "Selected App", "value": f"`{display_app}`", "inline": True},
                {"name": "Duration", "value": f"`{days} Days`", "inline": True},
            ],
        ))

    # ── /extendkey ──
    if cmd == "extendkey":
        kval = str(opts.get("key") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        krow = db.get_license_key_by_value(kval, app_owner_id)
        if not krow or int(krow.get("application_id") or 0) != app_id:
            return _reply(_embed("Key Not Found", f"License key `{kval}` was not found in `{display_app}`.", 0xEF4444), ephemeral=True)
        db.extend_license_key(int(krow["id"]), app_owner_id, "admin", days)
        return _reply(_embed("License Key Extended", f"Key `{kval}` extended by **+{days} days**.", 0x22C55E))

    # ── /delkey ──
    if cmd == "delkey":
        kval = str(opts.get("key") or "").strip()
        krow = db.get_license_key_by_value(kval, app_owner_id)
        if not krow or int(krow.get("application_id") or 0) != app_id:
            return _reply(_embed("Key Not Found", f"License key `{kval}` was not found in `{display_app}`.", 0xEF4444), ephemeral=True)
        db.delete_license_key(int(krow["id"]))
        return _reply(_embed("License Key Deleted", f"Key `{kval}` permanently deleted from `{display_app}`.", 0xEF233C))

    # ── /createuser ──
    if cmd == "createuser":
        username = str(opts.get("username") or "").strip()
        password = str(opts.get("password") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        if not username or not password:
            return _reply(_embed("Invalid Input", "Username and password are required.", 0xEF4444), ephemeral=True)
        if db.get_credential_by_username(app_id, username):
            return _reply(_embed("Already Exists", f"User `{username}` already exists in `{display_app}`.", 0xF59E0B), ephemeral=True)
        db.create_auth_credential(
            owner_user_id=app_owner_id,
            application_id=app_id,
            username=username,
            password=password,
            days=days,
            hwid="none",
            notes=f"Created via Discord Bot ({d_name})",
        )
        return _reply(_embed(
            "User Account Created",
            f"Account `{username}` created in `{display_app}`.",
            0x22C55E,
            fields=[
                {"name": "Username", "value": f"`{username}`", "inline": True},
                {"name": "Password", "value": f"`{password}`", "inline": True},
                {"name": "Duration", "value": f"`{days} Days`", "inline": True},
            ],
        ))

    # ── Credential lookup within selected app ──
    username = str(opts.get("username") or "").strip()
    cred = db.get_credential_by_username(app_id, username) if username else None
    if not cred:
        return _reply(_embed("User Not Found", f"User `{username}` not found in `{display_app}`.", 0xEF4444), ephemeral=True)

    if cmd == "resethwid":
        if "anti-crack" in str(cred.get("banned") or "").lower():
            return _reply(_embed("Owner Protected", "Cannot reset HWID on a Security Blacklisted user.", 0xEF4444), ephemeral=True)
        db.update_credential_hwid(int(cred["id"]), "none")
        return _reply(_embed("HWID Reset", f"HWID reset & unlocked for `{cred['username']}` in `{display_app}`.", 0x22C55E))

    if cmd == "extenduser":
        days = max(1, min(3650, int(opts.get("days") or 30)))
        db.extend_auth_credential(int(cred["id"]), app_owner_id, "admin", days)
        return _reply(_embed("Subscription Extended", f"Added **+{days} days** to `{cred['username']}`.", 0x22C55E))

    if cmd == "userinfo":
        is_sec_ban = "anti-crack" in str(cred.get("banned") or "").lower()
        status_str = "BLACKLISTED" if is_sec_ban else ("Banned" if cred.get("banned") else ("Active" if cred.get("active") else "Paused"))
        return _reply(_embed(
            f"User Info — {cred['username']}",
            f"Application: **{display_app}**",
            0x3B82F6,
            fields=[
                {"name": "Status", "value": f"`{status_str}`", "inline": True},
                {"name": "Expires At", "value": f"`{cred.get('expires_at') or 'Never'}`", "inline": True},
                {"name": "HWID", "value": f"`{cred.get('hwid') or 'none'}`", "inline": False},
            ],
        ))

    if cmd == "deluser":
        db.delete_auth_credential(int(cred["id"]), app_owner_id, "admin")
        return _reply(_embed("User Deleted", f"Account `{cred['username']}` deleted from `{display_app}`.", 0xEF233C))

    return _reply(_embed("Unknown Command", f"Command `/{cmd}` is not recognized. Run `/help`.", 0xF59E0B), ephemeral=True)


def handle_interaction(owner_user_id: Optional[int], payload: dict) -> dict:
    """Route interaction to Official Bot handler."""
    return handle_official_interaction(payload)
