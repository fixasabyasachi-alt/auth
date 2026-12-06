"""
ELITE AUTH — Official Discord Bot API, Multi-App Seller API Manager & 6-Month Promo Endpoints
Replaces per-user Bot Token hosting with one Official ELITE AUTH Discord Bot.
"""

from __future__ import annotations

import hmac
import io
import json
import os
import time
import zipfile
from flask import Blueprint, jsonify, request, send_file
from database import db
from routes.platform_api import _platform_user, api_login_required
from services import discord_interactions

discord_bp = Blueprint("discord_bot_api", __name__, url_prefix="/api/auth-platform/discord-bot")
discord_interactions_bp = Blueprint("discord_interactions_api", __name__)

_HOSTED_BOT_HB: dict = {"last_ts": 0.0, "host": "", "latency_ms": 0, "guilds": 0, "bot_tag": ""}


def _get_hosted_bot_status() -> dict:
    now = time.time()
    hb = dict(_HOSTED_BOT_HB)
    if os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        try:
            from services import mongo_persistence
            rc = mongo_persistence.get_runtime_config()
            rc_ts = float(rc.get("bot_hb_ts") or 0)
            if rc_ts > hb.get("last_ts", 0):
                hb = {
                    "last_ts": rc_ts,
                    "host": rc.get("bot_hb_host") or "External Host",
                    "latency_ms": int(float(rc.get("bot_hb_ms") or 0)),
                    "guilds": int(float(rc.get("bot_hb_guilds") or 0)),
                    "bot_tag": rc.get("bot_hb_tag") or "",
                }
        except Exception:
            pass
    age = int(max(0, now - float(hb.get("last_ts") or 0)))
    online = bool(hb.get("last_ts")) and age <= 95
    return {
        "online": online,
        "age_sec": age if hb.get("last_ts") else None,
        "host": hb.get("host") or "",
        "latency_ms": hb.get("latency_ms") or 0,
        "guilds": hb.get("guilds") or 0,
        "bot_tag": hb.get("bot_tag") or "",
    }


def _sync_db_async() -> None:
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass


def _interactions_url() -> str:
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    host = fwd_host or request.host or "www.eliteauth.online"
    base = f"http://{host}" if ("localhost" in host or "127.0.0.1" in host) else f"https://{host}"
    return f"{base.rstrip('/')}/api/discord/interactions"


def _verify_worker_secret() -> bool:
    conf = db.get_official_discord_settings()
    expected = (conf.get("worker_secret") or "").strip()
    if not expected:
        return False
    provided = (
        request.headers.get("X-Bot-Secret")
        or request.args.get("secret")
        or (request.get_json(silent=True) or {}).get("secret")
        or ""
    ).strip()
    return bool(provided) and hmac.compare_digest(expected, provided)


def _linked_discord_id(user: dict) -> str:
    if (user.get("oauth_provider") or "").lower() == "discord" and (user.get("oauth_id") or "").strip():
        return str(user["oauth_id"]).strip()
    return ""


def _user_promo_status(user: dict, linked_discord_id: str) -> dict:
    em = (user.get("email") or "").strip().lower()
    uid = int(user["id"])
    claimed_row = None
    with db.get_conn() as conn:
        if linked_discord_id:
            claimed_row = conn.execute(
                "SELECT * FROM discord_promo_claims WHERE platform_user_id=? OR lower(gmail)=? OR discord_user_id=? LIMIT 1",
                (uid, em, linked_discord_id),
            ).fetchone()
        else:
            claimed_row = conn.execute(
                "SELECT * FROM discord_promo_claims WHERE platform_user_id=? OR lower(gmail)=? LIMIT 1",
                (uid, em),
            ).fetchone()
    if claimed_row:
        d = dict(claimed_row)
        return {
            "claimed": True,
            "claimed_gmail": d.get("gmail") or em,
            "plan_granted": d.get("plan_granted") or "Seller",
            "days_granted": int(d.get("days_granted") or 180),
            "claimed_at": d.get("created_at") or "",
        }
    return {
        "claimed": False,
        "claimed_gmail": em,
        "plan_granted": "",
        "days_granted": 0,
        "claimed_at": "",
    }


def _build_overview_payload(user: dict) -> dict:
    is_owner = (user.get("role") or "").lower() == "superadmin"
    sub = db.evaluate_user_subscription(user["id"], auto_pause=True)
    off = db.get_official_discord_settings()
    d_uid = _linked_discord_id(user)
    managed = db.list_discord_managed_apps(platform_user_id=user["id"], discord_user_id=d_uid)

    # Helpful Seller API keys belonging to this user's apps so they can link quickly
    own_keys = []
    if is_owner or sub.get("seller_api_active"):
        apps = db.list_applications(user["id"], user.get("role") or "free_user")
        for a in apps[:20]:
            try:
                kinfo = db.get_or_create_app_api_key(int(a["owner_user_id"]), int(a["id"]))
                own_keys.append({
                    "application_id": int(a["id"]),
                    "app_name": a["name"],
                    "key_value": kinfo.get("key_value") or "",
                })
            except Exception:
                pass

    bot_configured = bool(off.get("bot_token") and off.get("bot_client_id"))
    default_invite = "https://discord.com/oauth2/authorize?client_id=1578885162849140886&permissions=8&integration_type=0&scope=bot%20applications.commands"
    payload = {
        "success": True,
        "is_owner": is_owner,
        "official_bot": {
            "name": off.get("bot_name") or "ELITE AUTH Official",
            "online": bool(off.get("bot_enabled") and bot_configured),
            "configured": bot_configured,
            "invite_url": off.get("bot_invite_url") or default_invite,
            "server_invite": off.get("server_invite") or "https://discord.gg/FaGsjCRHfZ",
            "promo_channel_name": "#request-to-get-6month-seller-plan",
            "promo_enabled": bool(off.get("promo_enabled", True)),
            "promo_plan": off.get("promo_plan") or "Seller",
            "promo_days": int(off.get("promo_days") or 180),
            "required_role": discord_interactions.REQUIRED_ROLE_NAME,
        },
        "linked_discord_id": d_uid,
        "subscription": sub,
        "promo_status": _user_promo_status(user, d_uid),
        "managed_apps": managed,
        "own_seller_keys": own_keys,
        "logs": discord_interactions.get_owner_logs(1) if is_owner else [],
    }

    if is_owner:
        tok = off.get("bot_token") or ""
        fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
        host = fwd_host or request.host or "www.eliteauth.online"
        api_base = f"http://{host}" if ("localhost" in host or "127.0.0.1" in host) else f"https://{host}"
        payload["owner_config"] = {
            "has_token": bool(tok),
            "masked_token": "••••••••••••••••••••••••••••••••" if tok else "",
            "bot_client_id": off.get("bot_client_id") or "",
            "bot_public_key": off.get("bot_public_key") or "",
            "bot_name": off.get("bot_name") or "ELITE AUTH Official",
            "bot_invite_url": off.get("bot_invite_url") or "",
            "server_invite": off.get("server_invite") or "https://discord.gg/FaGsjCRHfZ",
            "guild_id": off.get("guild_id") or "",
            "promo_channel_id": off.get("promo_channel_id") or "",
            "promo_role_id": off.get("promo_role_id") or "",
            "promo_enabled": bool(off.get("promo_enabled", True)),
            "promo_plan": off.get("promo_plan") or "Seller",
            "promo_days": int(off.get("promo_days") or 180),
            "promo_whitelist": db.get_promo_whitelist_ids(),
            "bot_enabled": bool(off.get("bot_enabled")),
            "interactions_url": _interactions_url(),
            "api_base": api_base.rstrip("/"),
            "worker_secret": off.get("worker_secret") or "",
            "promo_claims": db.list_discord_promo_claims(100),
            "hosted_bot_status": _get_hosted_bot_status(),
        }

    return payload


@discord_bp.route("", methods=["GET"])
@api_login_required
def get_discord_overview():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    return jsonify(_build_overview_payload(user))


# ── User Multi-App Management (Custom Name + Seller API Key) & Key Gen ────────

@discord_bp.route("/apps", methods=["POST"])
@api_login_required
def add_managed_app_route():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    body = request.json or {}
    custom_name = (body.get("custom_name") or body.get("name") or "").strip()
    seller_key = (body.get("seller_api_key") or body.get("seller_key") or "").strip()
    d_uid = _linked_discord_id(user)

    ok, msg, created = db.add_discord_managed_app(
        custom_name=custom_name,
        seller_api_key=seller_key,
        platform_user_id=user["id"],
        discord_user_id=d_uid,
    )
    if ok:
        _sync_db_async()
    return jsonify({
        "success": ok,
        "message": msg,
        "app": created,
        "managed_apps": db.list_discord_managed_apps(platform_user_id=user["id"], discord_user_id=d_uid),
    }), (200 if ok else 400)


@discord_bp.route("/apps/<int:entry_id>", methods=["DELETE"])
@api_login_required
def delete_managed_app_route(entry_id: int):
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    d_uid = _linked_discord_id(user)
    is_sa = (user.get("role") or "").lower() == "superadmin"
    ok = db.delete_discord_managed_app(
        entry_id,
        platform_user_id=user["id"],
        discord_user_id=d_uid,
        is_superadmin=is_sa,
    )
    if ok:
        _sync_db_async()
    return jsonify({
        "success": ok,
        "message": "Application removed." if ok else "Application entry not found.",
        "managed_apps": db.list_discord_managed_apps(platform_user_id=user["id"], discord_user_id=d_uid),
    }), (200 if ok else 404)


@discord_bp.route("/genkey", methods=["POST"])
@api_login_required
def genkey_from_managed_app():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    body = request.json or {}
    app_sel = str(body.get("entry_id") or body.get("app") or "").strip()
    if not app_sel:
        return jsonify({"success": False, "message": "Select an application first."}), 400

    try:
        days = max(1, min(3650, int(body.get("days") or 30)))
        count = max(1, min(25, int(body.get("count") or 1)))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Days and count must be valid integers."}), 400

    notes = (body.get("notes") or f"Generated via Discord Bot Panel ({user['username']})").strip()[:120]
    d_uid = _linked_discord_id(user)
    ok, msg, resolved = db.resolve_discord_managed_app_for_exec(
        app_sel,
        platform_user_id=user["id"],
        discord_user_id=d_uid,
    )
    if not ok or not resolved:
        return jsonify({"success": False, "message": msg}), 400

    keys = [
        db.create_license_key(
            owner_user_id=int(resolved["owner_user_id"]),
            application_id=int(resolved["application_id"]),
            days=days,
            notes=notes,
        )["key_value"]
        for _ in range(count)
    ]
    _sync_db_async()
    return jsonify({
        "success": True,
        "message": f"Generated {len(keys)} key(s) for '{resolved['custom_name']}'.",
        "keys": keys,
        "app_name": resolved["custom_name"],
        "platform_app": resolved["app_name"],
        "days": days,
    })


@discord_bp.route("/link-discord", methods=["POST"])
@api_login_required
def link_discord_user_id():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    body = request.json or {}
    d_uid = (body.get("discord_user_id") or "").strip()
    if d_uid and not d_uid.isdigit():
        return jsonify({"success": False, "message": "Discord User ID must contain digits only."}), 400
    with db.get_conn() as conn:
        if d_uid:
            other = conn.execute(
                "SELECT id FROM platform_users WHERE oauth_provider='discord' AND oauth_id=? AND id!=?",
                (d_uid, int(user["id"])),
            ).fetchone()
            if other:
                return jsonify({"success": False, "message": "This Discord User ID is already linked to another account."}), 409
            conn.execute(
                "UPDATE platform_users SET oauth_provider='discord', oauth_id=? WHERE id=?",
                (d_uid, int(user["id"])),
            )
            # Attach existing Discord-only managed apps of that Discord user to this platform account too
            conn.execute(
                "UPDATE discord_managed_apps SET platform_user_id=? WHERE discord_user_id=? AND platform_user_id=0",
                (int(user["id"]), d_uid),
            )
        else:
            conn.execute(
                "UPDATE platform_users SET oauth_id='' WHERE id=? AND oauth_provider='discord'",
                (int(user["id"]),),
            )
    db.notify_db_write()
    _sync_db_async()
    return jsonify({
        "success": True,
        "message": "Discord User ID updated!" if d_uid else "Discord User ID unlinked.",
        "linked_discord_id": d_uid,
        "managed_apps": db.list_discord_managed_apps(platform_user_id=user["id"], discord_user_id=d_uid),
    })


# ── Main Owner Official Bot Setup Routes (Strictly Superadmin Only) ───────────

@discord_bp.route("/owner-config", methods=["POST"])
@api_login_required
def save_owner_official_bot_config():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    body = request.json or {}
    update_fields: dict = {}
    for k in (
        "server_invite",
        "bot_token",
        "bot_client_id",
        "bot_public_key",
        "bot_name",
        "bot_invite_url",
        "guild_id",
        "promo_channel_id",
        "promo_role_id",
        "bot_enabled",
        "rotate_worker_secret",
    ):
        if k in body:
            update_fields[k] = body[k]

    saved = db.save_official_discord_settings(update_fields)
    msg = "Official Discord Bot configuration saved!"
    if saved.get("bot_enabled") and saved.get("bot_token"):
        ok_sync, sync_msg, saved = discord_interactions.sync_official_slash_commands()
        msg = sync_msg if ok_sync else f"Saved, notice: {sync_msg}"
    _sync_db_async()
    refreshed = _build_overview_payload(user)
    refreshed["message"] = msg
    return jsonify(refreshed)


@discord_bp.route("/sync-commands", methods=["POST"])
@api_login_required
def sync_official_commands_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    ok, msg, _ = discord_interactions.sync_official_slash_commands()
    _sync_db_async()
    return jsonify({"success": ok, "message": msg, "interactions_url": _interactions_url()}), (200 if ok else 400)


@discord_bp.route("/poll-promo", methods=["POST"])
def poll_promo_channel_route():
    user = _platform_user()
    is_sa = bool(user and (user.get("role") or "").lower() == "superadmin")
    if not (is_sa or _verify_worker_secret()):
        return jsonify({"success": False, "message": "Access denied: Owner or Bot Secret required."}), 403
    res = discord_interactions.poll_official_promo_channel()
    if res.get("granted") or res.get("processed"):
        _sync_db_async()
    return jsonify({"success": bool(res.get("ok")), **res}), (200 if res.get("ok") else 400)


@discord_bp.route("/logs", methods=["GET"])
@api_login_required
def get_official_logs_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": True, "logs": []})
    return jsonify({"success": True, "logs": discord_interactions.get_owner_logs(1)})


@discord_bp.route("/promo-claims", methods=["GET"])
@api_login_required
def list_promo_claims_owner_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    off = db.get_official_discord_settings()
    claims = db.list_discord_promo_claims(200)
    bot_token = (off.get("bot_token") or "").strip()
    if bot_token:
        enriched = 0
        for row in claims:
            if enriched >= 8:
                break
            if not row.get("discord_username") or not row.get("discord_avatar"):
                prof = discord_interactions.fetch_discord_user_profile(bot_token, row.get("discord_user_id") or "")
                if prof.get("username") or prof.get("avatar_url"):
                    row["discord_username"] = prof.get("username") or row.get("discord_username") or ""
                    row["discord_avatar"] = prof.get("avatar_url") or row.get("discord_avatar") or ""
                    try:
                        db.update_discord_promo_claim_profile(int(row["id"]), row["discord_username"], row["discord_avatar"])
                    except Exception:
                        pass
                    enriched += 1
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    host = fwd_host or request.host or "www.eliteauth.online"
    base = f"http://{host}" if ("localhost" in host or "127.0.0.1" in host) else f"https://{host}"
    cron_sync_url = f"{base.rstrip('/')}/api/discord/promo-sync?secret={off.get('worker_secret') or ''}"
    return jsonify({
        "success": True,
        "claims": claims,
        "whitelist": db.get_promo_whitelist_ids(),
        "promo_role_id": off.get("promo_role_id") or "",
        "promo_enabled": bool(off.get("promo_enabled", True)),
        "promo_plan": off.get("promo_plan") or "Seller",
        "promo_days": int(off.get("promo_days") or 180),
        "guild_id": off.get("guild_id") or "",
        "promo_channel_id": off.get("promo_channel_id") or "",
        "has_bot_token": bool(bot_token),
        "cron_sync_url": cron_sync_url,
    })


@discord_bp.route("/promo-claims/<int:claim_id>/reset", methods=["POST"])
@api_login_required
def reset_promo_claim_owner_route(claim_id):
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    ok, msg, old_row = db.reset_discord_promo_claim(claim_id)
    if not ok:
        return jsonify({"success": False, "message": msg}), 404
    discord_interactions.add_owner_log(
        1,
        "info",
        f"Owner reset Free Plan claim limit for {old_row.get('gmail')} (Discord {old_row.get('discord_user_id')})",
        actor=user.get("username") or "Owner",
    )
    _sync_db_async()
    return jsonify({"success": True, "message": msg, "claims": db.list_discord_promo_claims(200)})


@discord_bp.route("/promo-whitelist", methods=["POST"])
@api_login_required
def manage_promo_whitelist_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    body = request.get_json(silent=True) or {}
    action = (body.get("action") or "add").strip().lower()
    d_uid = (body.get("discord_user_id") or "").strip()
    if action == "remove":
        wl = db.remove_promo_whitelist_id(d_uid)
        _sync_db_async()
        return jsonify({"success": True, "message": f"Removed {d_uid} from testing whitelist.", "whitelist": wl})
    if not d_uid or not d_uid.isdigit():
        return jsonify({"success": False, "message": "Enter a valid numeric Discord User ID."}), 400
    wl = db.add_promo_whitelist_id(d_uid)
    discord_interactions.add_owner_log(1, "info", f"Whitelisted Discord ID {d_uid} for unlimited promo testing", actor=user.get("username") or "Owner")
    _sync_db_async()
    return jsonify({"success": True, "message": f"Whitelisted Discord ID {d_uid} for unlimited promo testing!", "whitelist": wl})


@discord_bp.route("/promo-role", methods=["POST"])
@api_login_required
def save_promo_role_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    body = request.get_json(silent=True) or {}
    role_id = (body.get("promo_role_id") or "").strip()
    if role_id and not role_id.isdigit():
        return jsonify({"success": False, "message": "Discord Role ID must contain digits only."}), 400
    saved = db.save_official_discord_settings({"promo_role_id": role_id})
    _sync_db_async()
    msg = f"Auto-assign Seller Role saved ({role_id})!" if role_id else "Auto-assign Seller Role cleared."
    return jsonify({"success": True, "message": msg, "promo_role_id": saved.get("promo_role_id") or ""})


@discord_bp.route("/promo-settings", methods=["POST"])
@api_login_required
def save_promo_settings_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403
    body = request.get_json(silent=True) or {}
    updates: dict = {}
    if "promo_enabled" in body:
        updates["promo_enabled"] = bool(body.get("promo_enabled"))
    if "promo_plan" in body:
        raw_p = str(body.get("promo_plan") or "Seller").strip().lower()
        updates["promo_plan"] = "Developer" if raw_p == "developer" else "Seller"
    if "promo_days" in body:
        try:
            days_val = int(body.get("promo_days"))
        except Exception:
            return jsonify({"success": False, "message": "Days must be a number between 1 and 3650."}), 400
        if days_val < 1 or days_val > 3650:
            return jsonify({"success": False, "message": "Days must be between 1 and 3650."}), 400
        updates["promo_days"] = days_val
    saved = db.save_official_discord_settings(updates)
    discord_interactions.add_owner_log(
        1,
        "info",
        f"Promo config updated: {'ACTIVE' if saved.get('promo_enabled') else 'PAUSED'} · {saved.get('promo_plan')} ({saved.get('promo_days')}d)",
        actor=user.get("username") or "Owner",
    )
    _sync_db_async()
    return jsonify({
        "success": True,
        "message": f"Discord Promo updated: {'ACTIVE' if saved.get('promo_enabled') else 'PAUSED'} — {saved.get('promo_plan')} Plan ({saved.get('promo_days')} Days)",
        "promo_enabled": bool(saved.get("promo_enabled", True)),
        "promo_plan": saved.get("promo_plan") or "Seller",
        "promo_days": int(saved.get("promo_days") or 180),
    })


@discord_bp.route("/download-bot-zip", methods=["GET"])
@api_login_required
def download_hosted_bot_zip_route():
    user = _platform_user()
    if not user or (user.get("role") or "").lower() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Main Owner only."}), 403

    off = db.get_official_discord_settings()
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    host = fwd_host or request.host or "www.eliteauth.online"
    api_base = f"http://{host}" if ("localhost" in host or "127.0.0.1" in host) else f"https://{host}"
    cfg_json = json.dumps(
        {
            "api_base": api_base.rstrip("/"),
            "bot_secret": off.get("worker_secret") or "",
            "host_label": "Free Python Host",
        },
        indent=2,
    )

    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    bot_dir = os.path.join(root_dir, "bot_host")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for fname in ("bot.py", "main.py", "requirements.txt"):
            fpath = os.path.join(bot_dir, fname)
            if os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    zf.writestr(fname, f.read())
        zf.writestr("config.json", cfg_json.encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        mimetype="application/zip",
        as_attachment=True,
        download_name="eliteauth-bot-host.zip",
    )


# ── Gateway Bot Runner -> Live Backend Bridge (Secret-Authenticated) ──────────

@discord_interactions_bp.route("/api/discord-bot/bootstrap", methods=["GET"])
def bot_runner_bootstrap():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    off = db.get_official_discord_settings()
    return jsonify({
        "success": True,
        "bot_token": off.get("bot_token") or "",
        "bot_client_id": off.get("bot_client_id") or "",
        "bot_name": off.get("bot_name") or "ELITE AUTH Official",
        "guild_id": off.get("guild_id") or "1578812379578372209",
        "promo_channel_id": off.get("promo_channel_id") or "1578914696059289632",
        "promo_role_id": off.get("promo_role_id") or "",
        "server_invite": off.get("server_invite") or "https://discord.gg/FaGsjCRHfZ",
        "bot_enabled": bool(off.get("bot_enabled")),
    }), 200


@discord_interactions_bp.route("/api/discord-bot/heartbeat", methods=["POST"])
def bot_runner_heartbeat():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    body = request.get_json(silent=True) or {}
    now = time.time()
    host_name = str(body.get("host") or "External Bot Host").strip()[:60]
    lat = int(body.get("latency_ms") or 0)
    guilds = int(body.get("guilds") or 0)
    tag = str(body.get("bot_tag") or "").strip()[:60]
    _HOSTED_BOT_HB.update({
        "last_ts": now,
        "host": host_name,
        "latency_ms": lat,
        "guilds": guilds,
        "bot_tag": tag,
    })
    if os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        try:
            from services import mongo_persistence
            mongo_persistence.set_runtime_config({
                "bot_hb_ts": str(now),
                "bot_hb_host": host_name,
                "bot_hb_ms": str(lat),
                "bot_hb_guilds": str(guilds),
                "bot_hb_tag": tag,
            })
        except Exception:
            pass
    off = db.get_official_discord_settings()
    return jsonify({
        "success": True,
        "bot_enabled": bool(off.get("bot_enabled")),
        "guild_id": off.get("guild_id") or "",
        "promo_channel_id": off.get("promo_channel_id") or "",
        "promo_role_id": off.get("promo_role_id") or "",
    }), 200


@discord_interactions_bp.route("/api/discord-bot/promo-claim", methods=["POST"])
def bot_runner_promo_claim():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    body = request.get_json(silent=True) or {}
    d_uid = str(body.get("discord_user_id") or "").strip()
    d_uname = str(body.get("discord_username") or "").strip()
    d_avatar = str(body.get("discord_avatar") or "").strip()
    content = str(body.get("content") or body.get("gmail") or "").strip()
    guild_id = str(body.get("guild_id") or "").strip()
    channel_id = str(body.get("channel_id") or "").strip()
    message_id = str(body.get("message_id") or "").strip()

    off = db.get_official_discord_settings()
    bot_token = (off.get("bot_token") or "").strip()
    if d_uid and bot_token and (not d_uname or not d_avatar):
        prof = discord_interactions.fetch_discord_user_profile(bot_token, d_uid)
        d_uname = d_uname or prof.get("username") or ""
        d_avatar = d_avatar or prof.get("avatar_url") or ""

    candidate = discord_interactions.extract_email_candidate(content) or content
    res = db.claim_discord_free_seller_plan(
        discord_user_id=d_uid,
        gmail=candidate,
        discord_username=d_uname,
        discord_avatar=d_avatar,
        guild_id=guild_id,
        channel_id=channel_id,
        message_id=message_id,
    )
    role_assigned = False
    if res.get("ok"):
        target_guild = guild_id or (off.get("guild_id") or "").strip()
        promo_role_id = (off.get("promo_role_id") or "").strip()
        if bot_token and target_guild and promo_role_id:
            role_assigned = discord_interactions.assign_promo_seller_role(bot_token, target_guild, d_uid, promo_role_id)
        discord_interactions.add_owner_log(
            1,
            "success",
            f"Gateway Promo ✅: {res.get('gmail')} -> {res.get('plan')} ({res.get('days')}d) (Discord {d_uname or d_uid}){' + Role assigned' if role_assigned else ''}",
            actor="GatewayBot",
        )
    else:
        discord_interactions.add_owner_log(1, "warning", f"Gateway Promo ❌ ({res.get('code')}): {res.get('gmail') or content[:40]}", actor="GatewayBot")
    reply_payload = discord_interactions.build_promo_reply_payload(
        res,
        content or "(empty)",
        d_uid,
        plan_name=res.get("plan") or off.get("promo_plan"),
        days=res.get("days") or off.get("promo_days"),
        role_assigned=role_assigned,
    )
    _sync_db_async()
    return jsonify({"success": True, **res, "role_assigned": role_assigned, "reply_payload": reply_payload}), 200


@discord_interactions_bp.route("/api/discord-bot/interactions-bridge", methods=["POST"])
def bot_runner_interactions_bridge():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    payload = request.get_json(silent=True) or {}
    result = discord_interactions.handle_official_interaction(payload)
    _sync_db_async()
    return jsonify(result), 200


@discord_interactions_bp.route("/api/discord-bot/sync-commands-bridge", methods=["POST"])
def bot_runner_sync_commands_bridge():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    ok, msg, _ = discord_interactions.sync_official_slash_commands()
    _sync_db_async()
    return jsonify({"success": ok, "message": msg}), (200 if ok else 400)


@discord_interactions_bp.route("/api/discord/promo-sync", methods=["POST", "GET"])
def public_cron_promo_sync():
    if not _verify_worker_secret():
        return jsonify({"success": False, "message": "Invalid bot secret"}), 401
    res = discord_interactions.poll_official_promo_channel()
    if res.get("processed"):
        _sync_db_async()
    return jsonify(res), (200 if res.get("ok") else 400)


# ── Public Discord HTTP Interactions Endpoint (Ed25519 Signed) ──────────────

_DEFAULT_OFFICIAL_PUBLIC_KEY = (
    os.environ.get("DISCORD_PUBLIC_KEY")
    or "c2aef012d6f3ee9b18927905063fb9f34bd1fb8fe6c6e8130f1fdd6ab569f567"
).strip()


@discord_interactions_bp.route("/api/discord/interactions", methods=["POST"])
@discord_interactions_bp.route("/api/discord/interactions/<int:owner_id>", methods=["POST"])
def discord_interactions_endpoint(owner_id=None):
    raw_body = request.get_data(cache=True) or b""
    sig = request.headers.get("X-Signature-Ed25519", "")
    ts = request.headers.get("X-Signature-Timestamp", "")
    payload = request.get_json(silent=True) or {}

    try:
        pub_key = (db.get_setting("official_discord_bot_public_key", "") or "").strip()
    except Exception:
        pub_key = ""

    # Fallback to legacy per-owner config if Official Bot public key isn't set yet
    if not pub_key and owner_id is not None:
        try:
            legacy = db.get_discord_bot_config(int(owner_id))
            pub_key = (legacy.get("public_key") or "").strip()
        except Exception:
            pass

    if not pub_key:
        pub_key = _DEFAULT_OFFICIAL_PUBLIC_KEY

    if not pub_key:
        return jsonify({"error": "Official Discord bot public key not configured"}), 401

    if not discord_interactions.verify_signature(pub_key, sig, ts, raw_body):
        return jsonify({"error": "Invalid request signature"}), 401

    # Fast-path PING (type=1) immediately so Discord's 3-second verifier never times out
    if int(payload.get("type") or 0) == discord_interactions.INTERACTION_PING:
        return jsonify({"type": discord_interactions.CALLBACK_PONG}), 200

    result = discord_interactions.handle_official_interaction(payload)
    # Only mark dirty/sync if a mutation occurred (read-only commands stay <0.4s)
    itype = int(payload.get("type") or 0)
    cmd_name = str((payload.get("data") or {}).get("name") or "").strip().lower()
    if itype == discord_interactions.INTERACTION_APPLICATION_COMMAND and cmd_name not in ("help", "applications", "userinfo"):
        _sync_db_async()
    return jsonify(result), 200
