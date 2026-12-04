"""
SynDex / ELITE AUTH - Discord Bot API & Serverless HTTP Interactions Blueprint
Supports both persistent Gateway bot (Docker/VPS) and 24/7 Serverless Slash Commands (Vercel).
"""

import os
from flask import Blueprint, jsonify, request
from database import db
from routes.platform_api import _platform_user, api_login_required
from services import discord_bot_service, discord_interactions

discord_bp = Blueprint("discord_bot_api", __name__, url_prefix="/api/auth-platform/discord-bot")
discord_interactions_bp = Blueprint("discord_interactions_api", __name__)


def _is_serverless() -> bool:
    return bool(
        os.environ.get("VERCEL")
        or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
        or not discord_bot_service.DISCORD_AVAILABLE
    )


def _interactions_url(owner_id: int) -> str:
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    host = fwd_host or request.host or "www.eliteauth.online"
    if "localhost" in host or "127.0.0.1" in host:
        base = f"http://{host}"
    else:
        base = f"https://{host}"
    return f"{base.rstrip('/')}/api/discord/interactions/{int(owner_id)}"


def _effective_status(conf: dict) -> dict:
    if not _is_serverless():
        st = dict(discord_bot_service.get_status())
        st["mode"] = "gateway"
        if conf.get("application_id") and not st.get("bot_id"):
            st["bot_id"] = conf["application_id"]
        return st
    is_on = bool(int(conf.get("is_enabled") or 0) and conf.get("bot_token") and conf.get("public_key"))
    return {
        "status": "online" if is_on else "offline",
        "mode": "serverless",
        "bot_user": conf.get("bot_name") or ("Serverless Slash Bot" if is_on else ""),
        "bot_id": conf.get("application_id") or "",
        "error_message": "",
    }


def _check_superadmin():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    if user.get("role") == "superadmin":
        return None
    if user.get("is_team_member"):
        return jsonify({"success": False, "message": "Discord Bot management requires a Seller Plan owner account."}), 403
    sub = db.evaluate_user_subscription(user["id"], auto_pause=True)
    if sub.get("is_expired") or not sub.get("discord_bot_active"):
        return jsonify({
            "success": False,
            "discord_bot_locked": True,
            "message": "Discord Bot access requires an active Seller Plan (₹399 / 30 Days or ₹1,500 / 1 Year).",
        }), 403
    return None


@discord_bp.route("", methods=["GET"])
@api_login_required
def get_bot_settings():
    err = _check_superadmin()
    if err:
        return err

    user = _platform_user()
    conf = db.get_discord_bot_config(user["id"])

    raw_token = conf.get("bot_token") or ""
    has_token = bool(raw_token)
    masked_token = "••••••••••••••••••••••••••••••••" if has_token else ""

    return jsonify({
        "success": True,
        "serverless_mode": _is_serverless(),
        "interactions_url": _interactions_url(user["id"]),
        "config": {
            "has_token": has_token,
            "bot_token": masked_token,
            "masked_token": masked_token,
            "guild_id": conf.get("guild_id") or "",
            "role_id": conf.get("role_id") or "",
            "channel_id": conf.get("channel_id") or "",
            "public_key": conf.get("public_key") or "",
            "application_id": conf.get("application_id") or "",
            "bot_name": conf.get("bot_name") or "",
            "bot_prefix": conf.get("bot_prefix") or "!",
            "is_enabled": int(conf.get("is_enabled") or 0),
            "activity_status": conf.get("activity_status") or "ELITE AUTH v2.0",
        },
        "status": _effective_status(conf),
        "logs": discord_interactions.get_owner_logs(user["id"]) if _is_serverless() else discord_bot_service.get_logs(),
    })


@discord_bp.route("", methods=["POST"])
@api_login_required
def save_bot_settings():
    err = _check_superadmin()
    if err:
        return err

    user = _platform_user()
    data = request.json or {}

    bot_token = (data.get("bot_token") or "").strip()
    guild_id = (data.get("guild_id") or "").strip()
    role_id = (data.get("role_id") or "").strip()
    channel_id = (data.get("channel_id") or "").strip()
    public_key = data.get("public_key")
    bot_prefix = (data.get("bot_prefix") or "!").strip()
    is_enabled = 1 if data.get("is_enabled") else 0
    activity_status = (data.get("activity_status") or "ELITE AUTH v2.0").strip()

    if "••••" in bot_token or not bot_token:
        old_conf = db.get_discord_bot_config(user["id"])
        if not bot_token and old_conf.get("bot_token"):
            bot_token = old_conf.get("bot_token")
        elif "••••" in bot_token:
            bot_token = old_conf.get("bot_token") or ""

    saved = db.save_discord_bot_config(
        owner_user_id=user["id"],
        bot_token=bot_token,
        guild_id=guild_id,
        role_id=role_id,
        channel_id=channel_id,
        bot_prefix=bot_prefix,
        is_enabled=is_enabled,
        activity_status=activity_status,
        public_key=(str(public_key).strip() if public_key is not None and str(public_key).strip() else None),
    )

    msg = "Discord bot configuration saved successfully!"
    if is_enabled and bot_token:
        if _is_serverless():
            ok_sync, sync_msg, saved = discord_interactions.sync_slash_commands(user["id"])
            msg = sync_msg if ok_sync else f"Saved, but command sync notice: {sync_msg}"
        else:
            curr_status = discord_bot_service.get_status()
            if curr_status.get("status") != "online":
                discord_bot_service.start_bot(user["id"])
    elif not is_enabled and not _is_serverless():
        discord_bot_service.stop_bot()

    return jsonify({
        "success": True,
        "message": msg,
        "interactions_url": _interactions_url(user["id"]),
        "config": {
            **saved,
            "bot_token": "••••••••••••••••••••••••••••••••" if saved.get("bot_token") else "",
        },
        "status": _effective_status(saved),
    })


@discord_bp.route("/sync-commands", methods=["POST"])
@api_login_required
def sync_bot_commands_action():
    err = _check_superadmin()
    if err:
        return err
    user = _platform_user()
    ok, msg, conf = discord_interactions.sync_slash_commands(user["id"])
    return jsonify({
        "success": ok,
        "message": msg,
        "interactions_url": _interactions_url(user["id"]),
        "status": _effective_status(conf),
    }), (200 if ok else 400)


@discord_bp.route("/start", methods=["POST"])
@api_login_required
def start_bot_action():
    err = _check_superadmin()
    if err:
        return err
    user = _platform_user()
    if _is_serverless():
        ok, msg, conf = discord_interactions.sync_slash_commands(user["id"])
        return jsonify({"success": ok, "message": msg, "status": _effective_status(conf)})
    ok, msg = discord_bot_service.start_bot(user["id"])
    conf = db.get_discord_bot_config(user["id"])
    return jsonify({"success": ok, "message": msg, "status": _effective_status(conf)})


@discord_bp.route("/stop", methods=["POST"])
@api_login_required
def stop_bot_action():
    err = _check_superadmin()
    if err:
        return err
    user = _platform_user()
    if _is_serverless():
        conf = db.get_discord_bot_config(user["id"])
        saved = db.save_discord_bot_config(
            owner_user_id=user["id"],
            bot_token=conf.get("bot_token") or "",
            guild_id=conf.get("guild_id") or "",
            role_id=conf.get("role_id") or "",
            channel_id=conf.get("channel_id") or "",
            bot_prefix=conf.get("bot_prefix") or "!",
            is_enabled=0,
            activity_status=conf.get("activity_status") or "ELITE AUTH v2.0",
        )
        return jsonify({"success": True, "message": "Serverless Discord Bot paused.", "status": _effective_status(saved)})
    ok, msg = discord_bot_service.stop_bot()
    conf = db.get_discord_bot_config(user["id"])
    return jsonify({"success": ok, "message": msg, "status": _effective_status(conf)})


@discord_bp.route("/restart", methods=["POST"])
@api_login_required
def restart_bot_action():
    err = _check_superadmin()
    if err:
        return err
    user = _platform_user()
    if _is_serverless():
        ok, msg, conf = discord_interactions.sync_slash_commands(user["id"])
        return jsonify({"success": ok, "message": msg, "status": _effective_status(conf)})
    ok, msg = discord_bot_service.restart_bot(user["id"])
    conf = db.get_discord_bot_config(user["id"])
    return jsonify({"success": ok, "message": msg, "status": _effective_status(conf)})


@discord_bp.route("/logs", methods=["GET"])
@api_login_required
def get_bot_logs():
    err = _check_superadmin()
    if err:
        return err
    user = _platform_user()
    conf = db.get_discord_bot_config(user["id"])
    return jsonify({
        "success": True,
        "logs": discord_interactions.get_owner_logs(user["id"]) if _is_serverless() else discord_bot_service.get_logs(),
        "status": _effective_status(conf),
    })


# ── Public Discord HTTP Interactions Endpoint (Ed25519 Signed, Strictly Per-User Isolated) ──

@discord_interactions_bp.route("/api/discord/interactions", methods=["POST"])
@discord_interactions_bp.route("/api/discord/interactions/<int:owner_id>", methods=["POST"])
def discord_interactions_endpoint(owner_id=None):
    raw_body = request.get_data(cache=True) or b""
    sig = request.headers.get("X-Signature-Ed25519", "")
    ts = request.headers.get("X-Signature-Timestamp", "")
    payload = request.get_json(silent=True) or {}

    conf = None
    if owner_id is not None:
        conf = db.get_discord_bot_config(int(owner_id))
        # Extra isolation guard: if payload carries application_id and config has one, they must match!
        req_app_id = str(payload.get("application_id") or "").strip()
        cfg_app_id = str((conf or {}).get("application_id") or "").strip()
        if req_app_id and cfg_app_id and req_app_id != cfg_app_id:
            return jsonify({"error": "Application ID mismatch for this tenant endpoint"}), 401
    else:
        app_id = str(payload.get("application_id") or "").strip()
        if app_id:
            conf = db.get_discord_bot_config_by_app_id(app_id)

    if not conf or not (conf.get("public_key") or "").strip():
        return jsonify({"error": "Discord bot public key not configured"}), 401

    if not discord_interactions.verify_signature(conf["public_key"], sig, ts, raw_body):
        return jsonify({"error": "Invalid request signature"}), 401

    result = discord_interactions.handle_interaction(int(conf["owner_user_id"]), payload)
    return jsonify(result), 200
