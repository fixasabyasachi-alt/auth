"""
SynDex / ELITE AUTH - Discord Bot API Blueprint
Endpoints for configuring, starting, stopping, and monitoring the Discord bot.
"""

from flask import Blueprint, jsonify, request
from database import db
from routes.platform_api import _platform_user, api_login_required
from services import discord_bot_service

discord_bp = Blueprint("discord_bot_api", __name__, url_prefix="/api/auth-platform/discord-bot")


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
    
    # Hide token completely for security - never send raw token to browser
    raw_token = conf.get("bot_token") or ""
    has_token = bool(raw_token)
    masked_token = "••••••••••••••••••••••••••••••••" if has_token else ""
    
    status = discord_bot_service.get_status()
    logs = discord_bot_service.get_logs()
    
    return jsonify({
        "success": True,
        "config": {
            "has_token": has_token,
            "bot_token": masked_token,
            "masked_token": masked_token,
            "guild_id": conf.get("guild_id") or "",
            "role_id": conf.get("role_id") or "",
            "channel_id": conf.get("channel_id") or "",
            "bot_prefix": conf.get("bot_prefix") or "!",
            "is_enabled": int(conf.get("is_enabled") or 0),
            "activity_status": conf.get("activity_status") or "ELITE AUTH v2.0",
        },
        "status": status,
        "logs": logs,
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
    bot_prefix = (data.get("bot_prefix") or "!").strip()
    is_enabled = 1 if data.get("is_enabled") else 0
    activity_status = (data.get("activity_status") or "ELITE AUTH v2.0").strip()
    
    # If token contains bullets, preserve existing token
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
    )
    
    # If enabled and token exists, trigger start if not running
    if is_enabled and bot_token:
        curr_status = discord_bot_service.get_status()
        if curr_status.get("status") != "online":
            discord_bot_service.start_bot(user["id"])
    elif not is_enabled:
        discord_bot_service.stop_bot()
        
    return jsonify({
        "success": True,
        "message": "Discord bot configuration saved successfully",
        "config": saved,
        "status": discord_bot_service.get_status(),
    })


@discord_bp.route("/start", methods=["POST"])
@api_login_required
def start_bot_action():
    err = _check_superadmin()
    if err:
        return err

    user = _platform_user()
    ok, msg = discord_bot_service.start_bot(user["id"])
    return jsonify({"success": ok, "message": msg, "status": discord_bot_service.get_status()})


@discord_bp.route("/stop", methods=["POST"])
@api_login_required
def stop_bot_action():
    err = _check_superadmin()
    if err:
        return err

    ok, msg = discord_bot_service.stop_bot()
    return jsonify({"success": ok, "message": msg, "status": discord_bot_service.get_status()})


@discord_bp.route("/restart", methods=["POST"])
@api_login_required
def restart_bot_action():
    err = _check_superadmin()
    if err:
        return err

    user = _platform_user()
    ok, msg = discord_bot_service.restart_bot(user["id"])
    return jsonify({"success": ok, "message": msg, "status": discord_bot_service.get_status()})


@discord_bp.route("/logs", methods=["GET"])
@api_login_required
def get_bot_logs():
    err = _check_superadmin()
    if err:
        return err

    return jsonify({
        "success": True,
        "logs": discord_bot_service.get_logs(),
        "status": discord_bot_service.get_status(),
    })
