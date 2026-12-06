"""
ELITE AUTH — Official Multi-Server Discord Bot (HTTP Interactions + 6-Month Promo Verifier)
Supports thousands of independent Discord servers on one Official Bot, strictly isolated per Server ID:
  - Requires exact uppercase `ELITE_AUTH` role on invoking Discord member
  - Per-server locked admin command channel via `/set_channel`
  - Multi-app Seller API support via `/add_application` + `/select_application`
  - Full key & user lifecycle: `/genkey` (named/un-named + HWID on/off + days), `/delkey`, `/pausekey`,
    `/extendkey`, `/resethwid`, `/banuser`, `/userinfo`
"""

from __future__ import annotations

import re
import secrets
import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import quote

import requests

from database import db

DISCORD_API = "https://discord.com/api/v10"
REQUIRED_ROLE_NAME = "ELITE AUTH"

_OWNER_BOT_LOGS: dict[int, list[dict[str, str]]] = {}
_MAX_OWNER_LOGS = 60

# Cache: guild_id -> (expires_epoch, { role_id_str: role_name_str })
_GUILD_ROLES_CACHE: dict[str, tuple[float, dict[str, str]]] = {}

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


# Discord Interaction & Option Types
INTERACTION_PING = 1
INTERACTION_APPLICATION_COMMAND = 2
INTERACTION_AUTOCOMPLETE = 4

CALLBACK_PONG = 1
CALLBACK_CHANNEL_MESSAGE = 4
CALLBACK_AUTOCOMPLETE_RESULT = 8

OPT_STRING = 3
OPT_INTEGER = 4
OPT_BOOLEAN = 5
OPT_CHANNEL = 7

SLASH_COMMANDS: list[dict[str, Any]] = [
    {
        "name": "select_application",
        "description": "Select the active application for key generation & user commands",
        "options": [
            {"name": "app", "description": "Application to activate", "type": OPT_STRING, "required": True, "autocomplete": True},
        ],
    },
    {
        "name": "add_application",
        "description": "Add an application to this server using its Seller API Key",
        "options": [
            {"name": "name", "description": "Custom display name for this application", "type": OPT_STRING, "required": True},
            {"name": "seller_key", "description": "Your ELITE AUTH Seller API key", "type": OPT_STRING, "required": True},
        ],
    },
    {
        "name": "genkey",
        "description": "Generate license key(s) or named user account with HWID On/Off & days",
        "options": [
            {"name": "days", "description": "Validity duration in days (e.g. 30, 180)", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
            {"name": "count", "description": "How many keys to generate (1-25, when not creating a named user)", "type": OPT_INTEGER, "required": False, "min_value": 1, "max_value": 25},
            {"name": "username", "description": "Optional: create named user directly instead of raw key", "type": OPT_STRING, "required": False},
            {"name": "password", "description": "Optional password for named user (auto-generated if blank)", "type": OPT_STRING, "required": False},
            {"name": "hwid_lock", "description": "Enable HWID Lock (True = ON, False = OFF/Multi-PC)", "type": OPT_BOOLEAN, "required": False},
            {"name": "app", "description": "Optional app override (defaults to /select_application)", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "resethwid",
        "description": "Reset & unlock HWID for a user account",
        "options": [
            {"name": "username", "description": "Username to reset HWID for", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "banuser",
        "description": "Ban or unban a user account in your selected application",
        "options": [
            {"name": "username", "description": "Username to ban/unban", "type": OPT_STRING, "required": True},
            {
                "name": "action",
                "description": "Ban or Unban",
                "type": OPT_STRING,
                "required": True,
                "choices": [
                    {"name": "Ban User", "value": "ban"},
                    {"name": "Unban User", "value": "unban"},
                ],
            },
            {"name": "reason", "description": "Optional ban reason", "type": OPT_STRING, "required": False},
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "help",
        "description": "Show ELITE AUTH Official Discord Bot setup & commands",
    },
    {
        "name": "set_channel",
        "description": "Lock bot commands in this server to a specific admin channel",
        "options": [
            {"name": "channel", "description": "Channel to allow commands in (defaults to current channel)", "type": OPT_CHANNEL, "required": False},
        ],
    },
    {
        "name": "remove_application",
        "description": "Remove an added application from this server",
        "options": [
            {"name": "app", "description": "Select application to remove", "type": OPT_STRING, "required": True, "autocomplete": True},
        ],
    },
    {
        "name": "applications",
        "description": "List all Seller API applications registered in this server",
    },
    {
        "name": "delkey",
        "description": "Permanently delete a license key or user account",
        "options": [
            {"name": "target", "description": "License key or username to delete", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "pausekey",
        "description": "Pause or unpause a license key or user account",
        "options": [
            {"name": "target", "description": "License key or username", "type": OPT_STRING, "required": True},
            {
                "name": "action",
                "description": "Pause or Unpause",
                "type": OPT_STRING,
                "required": True,
                "choices": [
                    {"name": "Pause", "value": "pause"},
                    {"name": "Unpause / Resume", "value": "unpause"},
                ],
            },
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "extendkey",
        "description": "Extend days on a license key or user account",
        "options": [
            {"name": "target", "description": "License key or username", "type": OPT_STRING, "required": True},
            {"name": "days", "description": "Extra days to add", "type": OPT_INTEGER, "required": True, "min_value": 1, "max_value": 3650},
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
    {
        "name": "userinfo",
        "description": "View user account details, expiry, ban/pause, and HWID status",
        "options": [
            {"name": "username", "description": "Username to inspect", "type": OPT_STRING, "required": True},
            {"name": "app", "description": "Optional app override", "type": OPT_STRING, "required": False, "autocomplete": True},
        ],
    },
]


def verify_signature(public_key_hex: str, signature_hex: str, timestamp: str, raw_body: bytes) -> bool:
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
        "footer": {"text": "ELITE AUTH • Official Multi-Server Bot"},
    }
    if fields:
        emb["fields"] = fields
    return emb


def _reply(embed: dict, ephemeral: bool = False) -> dict:
    data: dict[str, Any] = {"embeds": [embed]}
    if ephemeral:
        data["flags"] = 64
    return {"type": CALLBACK_CHANNEL_MESSAGE, "data": data}


def _extract_discord_actor(payload: dict) -> tuple[str, str, str, str]:
    member = payload.get("member") or {}
    user_obj = member.get("user") or payload.get("user") or {}
    d_uid = str(user_obj.get("id") or "").strip()
    d_name = str(user_obj.get("username") or "DiscordUser").strip()
    g_id = str(payload.get("guild_id") or "").strip()
    c_id = str(payload.get("channel_id") or "").strip()
    return d_uid, d_name, g_id, c_id


def _get_guild_roles_map(guild_id: str, bot_token: str, force_refresh: bool = False) -> dict[str, str]:
    now = time.time()
    cached = _GUILD_ROLES_CACHE.get(guild_id)
    if cached and not force_refresh and now < cached[0]:
        return cached[1]
    if not bot_token or not guild_id:
        return cached[1] if cached else {}
    try:
        resp = requests.get(
            f"{DISCORD_API}/guilds/{guild_id}/roles",
            headers={"Authorization": f"Bot {bot_token}"},
            timeout=1.8,
        )
        if resp.status_code == 200 and isinstance(resp.json(), list):
            rmap = {str(r["id"]): str(r.get("name") or "") for r in resp.json() if r.get("id")}
            _GUILD_ROLES_CACHE[guild_id] = (now + 300.0, rmap)
            return rmap
    except Exception:
        pass
    return cached[1] if cached else {}


def _check_guild_role_and_channel(payload: dict, conf: dict, cmd: str) -> Optional[str]:
    guild_id = str(payload.get("guild_id") or "").strip()
    channel_id = str(payload.get("channel_id") or "").strip()
    if not guild_id:
        return "ELITE AUTH Bot commands only work inside a Discord Server (not in DMs)."

    member = payload.get("member") or {}
    member_roles = [str(r) for r in (member.get("roles") or [])]

    # Check if caller explicitly holds the exact uppercase `ELITE_AUTH` role
    token = (conf.get("bot_token") or "").strip()
    roles_map = _get_guild_roles_map(guild_id, token)
    has_role = any(roles_map.get(rid) == REQUIRED_ROLE_NAME for rid in member_roles)
    if not has_role and token:
        # Refresh once in case the role was just created
        roles_map = _get_guild_roles_map(guild_id, token, force_refresh=True)
        has_role = any(roles_map.get(rid) == REQUIRED_ROLE_NAME for rid in member_roles)

    if not has_role:
        return (
            f"Access Denied: You must have the exact uppercase role **`{REQUIRED_ROLE_NAME}`** "
            f"in this Discord server to run ELITE AUTH Bot commands."
        )

    # Check per-server command channel lock (/set_channel)
    if cmd not in ("set_channel", "help"):
        gsettings = db.get_discord_guild_settings(guild_id)
        allowed_ch = (gsettings.get("allowed_channel_id") or "").strip()
        if not allowed_ch:
            return "Channel Setup Required: First run `/set_channel` inside your dedicated admin commands channel."
        if channel_id and channel_id != allowed_ch:
            return f"Channel Locked: ELITE AUTH Bot commands can only be used in <#{allowed_ch}>."

    return None


def sync_official_slash_commands() -> tuple[bool, str, dict]:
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
            "bot_invite_url": f"https://discord.com/oauth2/authorize?client_id={app_id}&permissions=8&integration_type=0&scope=bot%20applications.commands",
            "bot_enabled": True,
        })

        # Register ONLY Global slash commands (prevents duplicate commands in Official Guild)
        synced_targets = []
        r_glob = requests.put(
            f"{DISCORD_API}/applications/{app_id}/commands",
            headers=headers,
            json=SLASH_COMMANDS,
            timeout=12,
        )
        if r_glob.status_code in (200, 201):
            synced_targets.append("Global")

        # Clear any legacy guild-scoped commands so commands never appear twice
        guild_id = (updated.get("guild_id") or "").strip()
        if guild_id:
            try:
                requests.put(
                    f"{DISCORD_API}/applications/{app_id}/guilds/{guild_id}/commands",
                    headers=headers,
                    json=[],
                    timeout=8,
                )
            except Exception:
                pass

        if not synced_targets:
            add_owner_log(1, "error", f"Official slash command sync failed ({r_glob.status_code})")
            return False, f"Command sync failed ({r_glob.status_code}): {r_glob.text[:180]}", updated

        add_owner_log(1, "success", f"Synced {len(SLASH_COMMANDS)} commands for '{bot_name}' ({', '.join(synced_targets)})")
        return True, f"Official Bot '{bot_name}' synced ({', '.join(synced_targets)})!", updated
    except Exception as exc:
        return False, f"Discord API error: {exc}", conf


def sync_slash_commands(owner_user_id: int) -> tuple[bool, str, dict]:
    return sync_official_slash_commands()


def extract_email_candidate(text: str) -> str:
    m = EMAIL_EXTRACT_RE.search((text or "").strip())
    return m.group(0).strip().lower() if m else ""


def build_promo_reply_payload(
    res: dict,
    raw_input: str,
    discord_user_id: str,
    plan_name: Optional[str] = None,
    days: Optional[int] = None,
    role_assigned: bool = False,
) -> dict:
    """Build ELITE AUTH native crimson/emerald card embed reply for Discord promo claims."""
    p_name = str(plan_name or res.get("plan") or "Seller").strip()
    d_cnt = int(days if days is not None else (res.get("days") or 180))
    d_uid = str(discord_user_id or res.get("discord_user_id") or "").strip()
    mention = f"<@{d_uid}>" if d_uid else "User"
    raw_disp = (raw_input or "(empty)").strip().replace("`", "'")[:300] or "(empty)"
    now_iso = datetime.now(timezone.utc).isoformat()
    icon_url = "https://www.eliteauth.online/static/img/favicon-v8.png"

    if res.get("ok"):
        gm = str(res.get("gmail") or raw_disp).strip()
        exp = str(res.get("expires_at") or "").strip()
        fields = [
            {"name": "👤 Member", "value": mention, "inline": True},
            {"name": "💎 Tier Unlocked", "value": f"**{p_name} Plan**", "inline": True},
            {"name": "⏳ Validity", "value": f"`{d_cnt} Days` (Until `{exp}`)", "inline": True},
            {"name": "✉️ Registered Gmail", "value": f"`{gm}`", "inline": False},
        ]
        if role_assigned:
            fields.append({"name": "🛡️ Discord Role", "value": "Synced & assigned automatically", "inline": False})
        return {
            "content": f"<a:Rocket:1579085600647151726> {mention} **Plan Upgraded!**",
            "embeds": [{
                "author": {"name": "ELITE AUTH • Instant Activation", "url": "https://www.eliteauth.online", "icon_url": icon_url},
                "title": f"{p_name} Access Active ({d_cnt} Days)",
                "description": "Your dashboard account has been upgraded in real time.",
                "fields": fields,
                "thumbnail": {"url": icon_url},
                "color": 0x10B981,
                "footer": {"text": "ELITE AUTH Cloud • www.eliteauth.online", "icon_url": icon_url},
                "timestamp": now_iso,
            }],
        }

    code = str(res.get("code") or "error").strip()
    err_msg = str(res.get("message") or "Could not verify your submission.").strip()
    guide_map = {
        "invalid_gmail": (
            "Bad Input Format",
            "• Post **only** your registered `@gmail.com` email\n"
            "• Emojis, stickers, or chat messages cannot be claimed\n"
            "• Need an account? Create one free at [eliteauth.online/register](https://www.eliteauth.online/register)",
        ),
        "gmail_not_registered": (
            "Email Not Registered",
            "• No ELITE AUTH account uses that Gmail yet\n"
            "• Verify spelling or register free at [eliteauth.online/register](https://www.eliteauth.online/register)\n"
            "• After signing up, drop your exact Gmail here",
        ),
        "discord_already_claimed": (
            "Discord Limit Reached",
            "• Each Discord user gets **1 free promo activation**\n"
            "• Open a ticket on [eliteauth.online](https://www.eliteauth.online) for manual review",
        ),
        "gmail_already_claimed": (
            "Account Already Claimed",
            "• This Gmail already received its free plan upgrade\n"
            "• Sign in at [eliteauth.online/login](https://www.eliteauth.online/login) to manage apps",
        ),
        "already_has_plan": (
            "Paid Subscription Active",
            "• Promo claims apply only to **Free Tier** accounts\n"
            "• Manage your active tier in [eliteauth.online/dashboard](https://www.eliteauth.online/dashboard)",
        ),
        "promo_paused": (
            "Claims Paused",
            "• Owner has temporarily paused Discord promo grants\n"
            "• Wait for the next announcement before retrying",
        ),
    }
    status_label, fix_steps = guide_map.get(
        code,
        (
            "Verification Issue",
            "• Check your Gmail address and try again\n"
            "• Or register at [eliteauth.online/register](https://www.eliteauth.online/register)",
        ),
    )
    return {
        "content": f"<a:ban:1579086092760784960> {mention} **Claim Rejected** — check the card below:",
        "embeds": [{
            "author": {"name": "ELITE AUTH • Verification Guard", "url": "https://www.eliteauth.online", "icon_url": icon_url},
            "title": f"{p_name} Promo • {status_label}",
            "fields": [
                {"name": "📝 You Sent", "value": f"```text\n{raw_disp}\n```", "inline": False},
                {"name": "🔒 Target Plan", "value": f"`{p_name} ({d_cnt}d)`", "inline": True},
                {"name": "📡 Status", "value": f"`{status_label}`", "inline": True},
                {"name": "❗ Reason", "value": err_msg, "inline": False},
                {"name": "⚡ How to Fix", "value": fix_steps, "inline": False},
            ],
            "thumbnail": {"url": icon_url},
            "color": 0xE11D48,
            "footer": {"text": "ELITE AUTH Cloud • www.eliteauth.online", "icon_url": icon_url},
            "timestamp": now_iso,
        }],
    }


def post_discord_channel_reply(
    bot_token: str,
    channel_id: str,
    reply_to_message_id: str,
    reply_payload: dict,
) -> bool:
    if not (bot_token and channel_id and reply_payload):
        return False
    body: dict[str, Any] = {
        "content": reply_payload.get("content") or "",
        "embeds": reply_payload.get("embeds") or [],
        "allowed_mentions": {"parse": ["users"]},
    }
    if reply_to_message_id:
        body["message_reference"] = {"message_id": str(reply_to_message_id), "fail_if_not_exists": False}
    try:
        r = requests.post(
            f"{DISCORD_API}/channels/{channel_id}/messages",
            headers={"Authorization": f"Bot {bot_token}", "Content-Type": "application/json"},
            json=body,
            timeout=8,
        )
        return r.status_code in (200, 201)
    except Exception:
        return False


def add_discord_reaction(bot_token: str, channel_id: str, message_id: str, emoji: str) -> bool:
    if not (bot_token and channel_id and message_id and emoji):
        return False
    clean = emoji.strip()
    is_custom = False
    if clean.startswith("<") and clean.endswith(">"):
        inner = clean[1:-1]
        if inner.startswith("a:"):
            inner = inner[2:]
        elif inner.startswith(":"):
            inner = inner[1:]
        clean = inner
        is_custom = True
    encoded = quote(clean, safe=":" if is_custom else "")
    try:
        r = requests.put(
            f"{DISCORD_API}/channels/{channel_id}/messages/{message_id}/reactions/{encoded}/@me",
            headers={"Authorization": f"Bot {bot_token}"},
            timeout=8,
        )
        if r.status_code in (200, 204):
            return True
        if is_custom:
            fallback = "✅" if ("rocket" in clean.lower() or "1579085600647151726" in clean) else "❌"
            r2 = requests.put(
                f"{DISCORD_API}/channels/{channel_id}/messages/{message_id}/reactions/{quote(fallback, safe='')}/@me",
                headers={"Authorization": f"Bot {bot_token}"},
                timeout=8,
            )
            return r2.status_code in (200, 204)
        return False
    except Exception:
        return False


def build_discord_avatar_url(discord_user_id: str, avatar_hash: str = "", discriminator: str = "0") -> str:
    d_uid = str(discord_user_id or "").strip()
    av = str(avatar_hash or "").strip()
    if av and d_uid:
        ext = "gif" if av.startswith("a_") else "png"
        return f"https://cdn.discordapp.com/avatars/{d_uid}/{av}.{ext}?size=128"
    if d_uid.isdigit():
        idx = (int(d_uid) >> 22) % 6
    else:
        try:
            idx = int(discriminator or 0) % 5
        except Exception:
            idx = 0
    return f"https://cdn.discordapp.com/embed/avatars/{idx}.png"


def fetch_discord_user_profile(bot_token: str, discord_user_id: str) -> dict:
    tok = (bot_token or "").strip()
    d_uid = str(discord_user_id or "").strip()
    if not tok or not d_uid:
        return {"username": "", "avatar_url": ""}
    try:
        r = requests.get(
            f"{DISCORD_API}/users/{d_uid}",
            headers={"Authorization": f"Bot {tok}"},
            timeout=2.5,
        )
        if r.status_code == 200:
            u = r.json() or {}
            uname = (u.get("global_name") or u.get("username") or "").strip()
            av_url = build_discord_avatar_url(d_uid, u.get("avatar") or "", u.get("discriminator") or "0")
            return {"username": uname, "avatar_url": av_url}
    except Exception:
        pass
    return {"username": "", "avatar_url": ""}


def assign_promo_seller_role(bot_token: str, guild_id: str, discord_user_id: str, role_id: str) -> bool:
    tok = (bot_token or "").strip()
    gid = str(guild_id or "").strip()
    uid = str(discord_user_id or "").strip()
    rid = str(role_id or "").strip()
    if not (tok and gid and uid and rid):
        return False
    try:
        r = requests.put(
            f"{DISCORD_API}/guilds/{gid}/members/{uid}/roles/{rid}",
            headers={
                "Authorization": f"Bot {tok}",
                "X-Audit-Log-Reason": "ELITE AUTH 6-Month Free Seller Plan Auto-Role",
            },
            timeout=3.5,
        )
        return r.status_code in (200, 204)
    except Exception:
        return False


def poll_official_promo_channel() -> dict:
    conf = db.get_official_discord_settings()
    token = (conf.get("bot_token") or "").strip()
    channel_id = (conf.get("promo_channel_id") or "").strip()
    guild_id = (conf.get("guild_id") or "").strip()
    promo_role_id = (conf.get("promo_role_id") or "").strip()
    if not token or not channel_id:
        return {"ok": False, "processed": 0, "message": "Official Bot Token or Promo Channel ID is not configured."}

    headers = {"Authorization": f"Bot {token}"}
    params: dict[str, Any] = {"limit": 35}

    try:
        resp = requests.get(f"{DISCORD_API}/channels/{channel_id}/messages", headers=headers, params=params, timeout=12)
        if resp.status_code != 200:
            return {"ok": False, "processed": 0, "message": f"Discord fetch failed ({resp.status_code}): {resp.text[:160]}"}
        msgs = resp.json() or []
    except Exception as exc:
        return {"ok": False, "processed": 0, "message": f"Discord REST error: {exc}"}

    if not isinstance(msgs, list) or not msgs:
        return {"ok": True, "processed": 0, "granted": 0, "rejected": 0, "message": "No new promo messages."}

    msgs_sorted = sorted(msgs, key=lambda m: int(m.get("id") or 0))
    granted = 0
    rejected = 0
    newest_id = conf.get("last_message_id") or ""

    for msg in msgs_sorted:
        if msg.get("type") not in (None, 0, 19):
            continue
        mid = str(msg.get("id") or "").strip()
        if mid:
            newest_id = mid
        author = msg.get("author") or {}
        if author.get("bot"):
            continue

        reactions = msg.get("reactions") or []
        already_reacted = any(
            r.get("me") and (
                (r.get("emoji") or {}).get("name") in ("✅", "❌", "Rocket", "ban")
                or str((r.get("emoji") or {}).get("id") or "") in ("1579085600647151726", "1579086092760784960")
            )
            for r in reactions
        )
        if already_reacted:
            continue

        d_uid = str(author.get("id") or "").strip()
        d_uname = str(author.get("global_name") or author.get("username") or "").strip()
        d_avatar = build_discord_avatar_url(d_uid, author.get("avatar") or "", author.get("discriminator") or "0")
        content = str(msg.get("content") or "").strip()
        candidate = extract_email_candidate(content) or content

        res = db.claim_discord_free_seller_plan(
            discord_user_id=d_uid,
            gmail=candidate,
            discord_username=d_uname,
            discord_avatar=d_avatar,
            guild_id=guild_id,
            channel_id=channel_id,
            message_id=mid,
        )
        add_discord_reaction(token, channel_id, mid, res["reaction"])
        role_assigned = False
        if res.get("ok"):
            granted += 1
            if promo_role_id and guild_id:
                role_assigned = assign_promo_seller_role(token, guild_id, d_uid, promo_role_id)
            add_owner_log(
                1,
                "success",
                f"Promo {res.get('days')}d {res.get('plan')} granted to {res.get('gmail')} (Discord {d_uname or d_uid}){' + Role assigned' if role_assigned else ''}",
                actor=d_uname or d_uid,
            )
        else:
            rejected += 1
            add_owner_log(1, "warning", f"Promo rejected ({res.get('code')}): {res.get('gmail') or content[:40]}", actor=d_uname or d_uid)
        reply_payload = build_promo_reply_payload(
            res,
            content or "(empty)",
            d_uid,
            plan_name=res.get("plan") or conf.get("promo_plan"),
            days=res.get("days") or conf.get("promo_days"),
            role_assigned=role_assigned,
        )
        post_discord_channel_reply(token, channel_id, mid, reply_payload)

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
    itype = int(payload.get("type") or 0)
    if itype == INTERACTION_PING:
        return {"type": CALLBACK_PONG}

    conf = db.get_official_discord_settings()
    if not conf.get("bot_enabled"):
        return _reply(_embed("Bot Paused", "Official ELITE AUTH Discord Bot is currently paused by administrator.", 0xEF4444), ephemeral=True)

    d_uid, d_name, g_id, c_id = _extract_discord_actor(payload)

    # Live autocomplete for `app` strictly scoped to this Discord server (`guild_id`)
    if itype == INTERACTION_AUTOCOMPLETE:
        data = payload.get("data") or {}
        focused_val = ""
        for opt in (data.get("options") or []):
            if opt.get("focused"):
                focused_val = str(opt.get("value") or "").strip().lower()
                break
        apps = db.list_discord_managed_apps(guild_id=g_id) if g_id else []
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

    # Strict ELITE_AUTH Role + Guild Channel Security Gate
    sec_err = _check_guild_role_and_channel(payload, conf, cmd)
    if sec_err:
        return _reply(_embed("Access Restricted", sec_err, 0xEF4444), ephemeral=True)

    add_owner_log(1, "info", f"Guild {g_id}: /{cmd}", actor=f"{d_name} ({d_uid})")

    # ── /help ──
    if cmd == "help":
        return _reply(_embed(
            "ELITE AUTH — Official Multi-Server Bot",
            f"Only members holding the exact uppercase role **`{REQUIRED_ROLE_NAME}`** can use these commands.",
            0xEF233C,
            fields=[
                {"name": "1. Server Setup", "value": "`/set_channel` — Lock bot commands to your private admin channel\n`/add_application name:<Name> seller_key:<Key>` — Link Seller API app\n`/select_application app:<Name>` — Set active app\n`/applications` · `/remove_application`", "inline": False},
                {"name": "2. Keys & Users", "value": "`/genkey days:<Days> [count] [username] [password] [hwid_lock]`\n`/delkey target:<Key/User>` · `/pausekey target:<Key/User> action:<pause/unpause>`\n`/extendkey target:<Key/User> days:<Extra>`\n`/resethwid username:<User>` · `/banuser` · `/userinfo`", "inline": False},
            ],
        ), ephemeral=True)

    # ── /set_channel ──
    if cmd == "set_channel":
        target_ch = str(opts.get("channel") or c_id or "").strip()
        if not target_ch:
            return _reply(_embed("Invalid Channel", "Could not detect channel ID.", 0xEF4444), ephemeral=True)
        db.set_discord_guild_channel(g_id, target_ch, actor_discord_id=d_uid)
        return _reply(_embed(
            "Command Channel Locked",
            f"All ELITE AUTH commands in this server are now locked to <#{target_ch}> for members with **`{REQUIRED_ROLE_NAME}`** role.",
            0x22C55E,
        ))

    # ── /add_application ──
    if cmd == "add_application":
        name = str(opts.get("name") or "").strip()
        seller_key = str(opts.get("seller_key") or "").strip()
        if not name or not seller_key:
            return _reply(_embed("Missing Details", "Provide both `name` and `seller_key`.", 0xEF4444), ephemeral=True)
        ok, msg, created = db.add_discord_managed_app(
            custom_name=name,
            seller_api_key=seller_key,
            discord_user_id=d_uid,
            guild_id=g_id,
        )
        if not ok or not created:
            return _reply(_embed("Failed to Add Application", msg, 0xEF4444), ephemeral=True)
        return _reply(_embed(
            "Application Added to This Server",
            f"`{created['custom_name']}` is now linked via Seller API.",
            0x22C55E,
            fields=[
                {"name": "Display Name", "value": f"`{created['custom_name']}`", "inline": True},
                {"name": "Platform App", "value": f"`{created.get('app_name') or 'App'}`", "inline": True},
                {"name": "Seller API", "value": f"`{created['seller_api_key_masked']}`", "inline": True},
            ],
        ), ephemeral=True)

    # ── /remove_application ──
    if cmd == "remove_application":
        target_app = str(opts.get("app") or "").strip()
        ok = db.delete_discord_managed_app(target_app, discord_user_id=d_uid, guild_id=g_id)
        if not ok:
            return _reply(_embed("Not Found", f"No application named `{target_app}` in this server.", 0xEF4444), ephemeral=True)
        return _reply(_embed("Application Removed", f"Removed `{target_app}` from this server.", 0xEF233C), ephemeral=True)

    # ── /applications ──
    if cmd == "applications":
        apps = db.list_discord_managed_apps(guild_id=g_id)
        if not apps:
            return _reply(_embed("No Applications Added", "Run `/add_application name:<Name> seller_key:<Key>` first.", 0xF59E0B), ephemeral=True)
        active_id = int(db.get_discord_guild_settings(g_id).get("active_managed_app_id") or 0)
        fields = []
        for a in apps[:20]:
            is_act = int(a["id"]) == active_id
            fields.append({
                "name": f"{'✅ ' if is_act else ''}{a['custom_name']} (#{a['id']}){' — ACTIVE' if is_act else ''}",
                "value": f"Platform App: **{a.get('app_name') or 'App'}** · Key: `{a['seller_api_key_masked']}`",
                "inline": False,
            })
        return _reply(_embed(f"Server Applications ({len(apps)})", "Run `/select_application` to switch active app.", 0x22C55E, fields=fields), ephemeral=True)

    # ── /select_application ──
    if cmd == "select_application":
        app_query = str(opts.get("app") or "").strip()
        ok_app, err_app, resolved = db.resolve_discord_managed_app_for_exec(app_query, guild_id=g_id)
        if not ok_app or not resolved:
            return _reply(_embed("Application Not Found", err_app, 0xEF4444), ephemeral=True)
        db.set_discord_guild_active_app(g_id, int(resolved["entry_id"]), actor_discord_id=d_uid)
        return _reply(_embed(
            "Active Application Selected",
            f"All key & user commands in this server now target **`{resolved['custom_name']}`** ({resolved['app_name']}).",
            0x22C55E,
        ))

    # ── Resolve active or specified application in THIS guild ──
    app_query = str(opts.get("app") or "").strip()
    ok_app, err_app, resolved = db.resolve_discord_managed_app_for_exec(app_query, guild_id=g_id)
    if not ok_app or not resolved:
        return _reply(_embed("Application Error", err_app, 0xEF4444), ephemeral=True)

    app_id = int(resolved["application_id"])
    app_owner_id = int(resolved["owner_user_id"])
    display_app = f"{resolved['custom_name']} ({resolved['app_name']})"

    def _clear_active_app():
        if g_id:
            db.set_discord_guild_active_app(g_id, 0, actor_discord_id=d_uid)

    # ── /genkey ──
    if cmd == "genkey":
        days = max(1, min(3650, int(opts.get("days") or 30)))
        count = max(1, min(25, int(opts.get("count") or 1)))
        username = str(opts.get("username") or "").strip()
        password = str(opts.get("password") or "").strip()
        hwid_lock = bool(opts.get("hwid_lock") if opts.get("hwid_lock") is not None else True)

        if username:
            if not password:
                password = secrets.token_urlsafe(8)
            if db.get_credential_by_username(app_id, username):
                return _reply(_embed("Already Exists", f"User `{username}` already exists in `{display_app}`.", 0xF59E0B), ephemeral=True)
            initial_hw = "single" if hwid_lock else "unlocked"
            db.create_auth_credential(
                owner_user_id=app_owner_id,
                application_id=app_id,
                username=username,
                password=password,
                days=days,
                hwid=initial_hw,
                notes=f"Created via Discord Bot ({d_name})",
            )
            _clear_active_app()
            return _reply(_embed(
                "User Account Generated",
                f"Created in **{display_app}**\n*Active app cleared — run `/select_application` before your next command.*",
                0x22C55E,
                fields=[
                    {"name": "Username", "value": f"`{username}`", "inline": True},
                    {"name": "Password", "value": f"`{password}`", "inline": True},
                    {"name": "Duration", "value": f"`{days} Days`", "inline": True},
                    {"name": "HWID Lock", "value": "`ON (Locks First PC)`" if hwid_lock else "`OFF (Multi-PC)`", "inline": True},
                ],
            ))

        created_keys = [
            db.create_license_key(
                owner_user_id=app_owner_id,
                application_id=app_id,
                days=days,
                notes=f"Generated via Discord Bot ({d_name})",
                hwid_lock=(1 if hwid_lock else 0),
            )["key_value"]
            for _ in range(count)
        ]
        _clear_active_app()
        key_block = "\n".join(created_keys)
        return _reply(_embed(
            f"Generated {len(created_keys)} License Key(s)",
            f"```\n{key_block}\n```\n*Active app cleared — run `/select_application` before your next command.*",
            0x22C55E,
            fields=[
                {"name": "Application", "value": f"`{display_app}`", "inline": True},
                {"name": "Duration", "value": f"`{days} Days`", "inline": True},
                {"name": "HWID Lock", "value": "`ON`" if hwid_lock else "`OFF (Multi-PC)`", "inline": True},
            ],
        ))

    # ── /delkey ──
    if cmd == "delkey":
        target = str(opts.get("target") or "").strip()
        krow = db.get_license_key_by_value(target, app_owner_id)
        if krow and int(krow.get("application_id") or 0) == app_id:
            db.delete_license_key(int(krow["id"]))
            _clear_active_app()
            return _reply(_embed("License Key Deleted", f"Key `{target}` deleted from `{display_app}`.", 0xEF233C))
        cred = db.get_credential_by_username(app_id, target)
        if cred:
            db.delete_auth_credential(int(cred["id"]), app_owner_id, "admin")
            _clear_active_app()
            return _reply(_embed("User Account Deleted", f"User `{target}` deleted from `{display_app}`.", 0xEF233C))
        return _reply(_embed("Not Found", f"No key or user `{target}` found in `{display_app}`.", 0xEF4444), ephemeral=True)

    # ── /pausekey ──
    if cmd == "pausekey":
        target = str(opts.get("target") or "").strip()
        action = str(opts.get("action") or "pause").strip().lower()
        want_pause = action == "pause"
        krow = db.get_license_key_by_value(target, app_owner_id)
        if krow and int(krow.get("application_id") or 0) == app_id:
            db.set_license_key_paused(int(krow["id"]), 1 if want_pause else 0)
            cred_linked = db.get_credential_by_username(app_id, target)
            if cred_linked:
                db.set_auth_credential_active(int(cred_linked["id"]), 0 if want_pause else 1)
            _clear_active_app()
            return _reply(_embed(
                f"Key {'Paused' if want_pause else 'Unpaused'}",
                f"License key `{target}` is now **{'PAUSED' if want_pause else 'ACTIVE'}**.",
                0xF59E0B if want_pause else 0x22C55E,
            ))
        cred = db.get_credential_by_username(app_id, target)
        if cred:
            db.set_auth_credential_active(int(cred["id"]), 0 if want_pause else 1)
            _clear_active_app()
            return _reply(_embed(
                f"User {'Paused' if want_pause else 'Resumed'}",
                f"User `{target}` is now **{'PAUSED' if want_pause else 'ACTIVE'}**.",
                0xF59E0B if want_pause else 0x22C55E,
            ))
        return _reply(_embed("Not Found", f"No key or user `{target}` found in `{display_app}`.", 0xEF4444), ephemeral=True)

    # ── /extendkey ──
    if cmd == "extendkey":
        target = str(opts.get("target") or "").strip()
        days = max(1, min(3650, int(opts.get("days") or 30)))
        krow = db.get_license_key_by_value(target, app_owner_id)
        if krow and int(krow.get("application_id") or 0) == app_id:
            db.extend_license_key(int(krow["id"]), app_owner_id, "admin", days)
            cred_linked = db.get_credential_by_username(app_id, target)
            if cred_linked:
                db.extend_auth_credential(int(cred_linked["id"]), app_owner_id, "admin", days)
            _clear_active_app()
            return _reply(_embed("License Key Extended", f"Added **+{days} days** to key `{target}`.", 0x22C55E))
        cred = db.get_credential_by_username(app_id, target)
        if cred:
            db.extend_auth_credential(int(cred["id"]), app_owner_id, "admin", days)
            _clear_active_app()
            return _reply(_embed("Subscription Extended", f"Added **+{days} days** to `{target}`.", 0x22C55E))
        return _reply(_embed("Not Found", f"No key or user `{target}` found in `{display_app}`.", 0xEF4444), ephemeral=True)

    # ── User-only commands ──
    username = str(opts.get("username") or "").strip()
    cred = db.get_credential_by_username(app_id, username) if username else None
    if not cred:
        return _reply(_embed("User Not Found", f"No user named `{username}` found in `{display_app}`.", 0xEF4444), ephemeral=True)

    if cmd == "resethwid":
        if "anti-crack" in str(cred.get("banned") or "").lower():
            return _reply(_embed("Owner Protected", "Cannot reset HWID on a Security Blacklisted user.", 0xEF4444), ephemeral=True)
        db.update_credential_hwid(int(cred["id"]), "single")
        _clear_active_app()
        return _reply(_embed("HWID Reset", f"HWID unlocked & ready to bind next login for `{cred['username']}`.", 0x22C55E))

    if cmd == "banuser":
        action = str(opts.get("action") or "ban").strip().lower()
        reason = str(opts.get("reason") or "Banned via Discord Bot").strip()
        is_banned_now = bool(cred.get("banned"))
        if action == "ban" and not is_banned_now:
            db.ban_auth_credential(int(cred["id"]), app_owner_id, "admin", reason=reason)
            _clear_active_app()
            return _reply(_embed("User Banned", f"`{cred['username']}` banned.\nReason: `{reason}`", 0xEF233C))
        if action == "unban" and is_banned_now:
            if "anti-crack" in str(cred.get("banned") or "").lower():
                return _reply(_embed("Owner Protected", "Security Blacklisted users can only be unbanned by Main Owner.", 0xEF4444), ephemeral=True)
            db.ban_auth_credential(int(cred["id"]), app_owner_id, "admin")
            _clear_active_app()
            return _reply(_embed("User Unbanned", f"`{cred['username']}` has been unbanned and reactivated.", 0x22C55E))
        return _reply(_embed("No Change", f"User `{cred['username']}` is already {'banned' if is_banned_now else 'unbanned'}.", 0xF59E0B), ephemeral=True)

    if cmd == "userinfo":
        is_sec_ban = "anti-crack" in str(cred.get("banned") or "").lower()
        status_str = "BLACKLISTED" if is_sec_ban else (f"Banned ({cred.get('banned')})" if cred.get("banned") else ("Active" if cred.get("active") else "Paused"))
        hw = cred.get("hwid") or "none"
        hw_mode = "HWID Lock OFF (Multi-PC)" if hw in ("unlocked", "multi") else hw
        return _reply(_embed(
            f"User Info — {cred['username']}",
            f"Application: **{display_app}**",
            0x3B82F6,
            fields=[
                {"name": "Status", "value": f"`{status_str}`", "inline": True},
                {"name": "Expires At", "value": f"`{cred.get('expires_at') or 'Never'}`", "inline": True},
                {"name": "HWID", "value": f"`{hw_mode}`", "inline": False},
            ],
        ))

    return _reply(_embed("Unknown Command", f"Command `/{cmd}` is not recognized. Run `/help`.", 0xF59E0B), ephemeral=True)


def handle_interaction(owner_user_id: Optional[int], payload: dict) -> dict:
    return handle_official_interaction(payload)
