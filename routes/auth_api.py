"""
SynDex Auth Platform - Authentication & OAuth API routes
"""

import os
import requests
import secrets
from functools import wraps
from flask import Blueprint, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from config import (
    GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET,
    DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET
)

auth_bp = Blueprint("auth_api", __name__)


# ── Decorators ────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "Authentication required"}), 401
            return redirect(url_for("pages.login_page"))
        return f(*args, **kwargs)
    return decorated


def superadmin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"success": False, "message": "Authentication required"}), 401
        if session.get("role") != "superadmin":
            return jsonify({"success": False, "message": "Superadmin role required"}), 403
        return f(*args, **kwargs)
    return decorated


# ── Session API ───────────────────────────────────────────────────────────────

@auth_bp.route("/api/auth/login", methods=["POST"])
def login_api():
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required"}), 400

    user = db.get_platform_user_by_username(username)
    if not user:
        # Check if it's an application team member
        member = db.get_team_member_by_username(username)
        if member and check_password_hash(member["password_hash"], password):
            assigned_ids = member.get("assigned_app_ids") or str(member.get("application_id") or "all")
            session.clear()
            session["user_id"] = member["owner_user_id"]
            session["is_team_member"] = True
            session["team_member_id"] = member["id"]
            session["username"] = member["username"]
            session["display_name"] = member["username"]
            session["role"] = "team_member"
            session["assigned_app_ids"] = assigned_ids
            session["assigned_app_id"] = member.get("application_id")
            session["permissions"] = member["permissions"]
            session["ap_user"] = member["username"]
            session["ap_role"] = "team_member"

            return jsonify({
                "success": True,
                "message": "Login successful",
                "user": {
                    "id": member["id"],
                    "username": member["username"],
                    "display_name": member["username"],
                    "role": "team_member",
                    "role_title": member["role_title"],
                    "is_team_member": True,
                    "assigned_app_ids": assigned_ids,
                    "assigned_app_id": member.get("application_id"),
                    "permissions": member["permissions"],
                    "credits": 9999,
                    "plan": "Team"
                }
            })
        return jsonify({"success": False, "message": "Invalid username or password"}), 401

    if not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid username or password"}), 401

    if user.get("banned"):
        return jsonify({"success": False, "message": "Account suspended: " + str(user.get("banned"))}), 403

    # Set session (clear first to prevent session fixation)
    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["display_name"] = user.get("display_name") or user["username"]
    session["ap_user"] = user["username"]
    session["ap_role"] = user["role"]

    # Also keep plain_password updated if not set
    if not user.get("plain_password"):
        db.update_platform_user(user["id"], plain_password=password)

    return jsonify({
        "success": True,
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "role": user["role"],
            "credits": user["credits"],
            "plan": user.get("plan", "Free"),
            "owner_id": user.get("owner_id", ""),
        }
    })


@auth_bp.route("/api/auth/register", methods=["POST"])
def register_api():
    return jsonify({
        "success": False,
        "message": "Public registration is disabled. This is a private authentication system."
    }), 403


@auth_bp.route("/api/auth/logout", methods=["POST", "GET"])
def logout_api():
    session.clear()
    if request.path.startswith("/api/"):
        resp = jsonify({"success": True, "message": "Logged out successfully"})
    else:
        resp = redirect(url_for("pages.login_page"))
    resp.delete_cookie("elite_session", path="/")
    resp.delete_cookie("elite_clearance", path="/")
    resp.delete_cookie("elite_nav_ok", path="/")
    return resp


@auth_bp.route("/api/auth/me", methods=["GET"])
def me_api():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"success": False, "message": "Not authenticated"}), 401

    user = db.get_platform_user_by_id(user_id)
    if not user:
        session.clear()
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({
        "success": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "email": user.get("email") or "",
            "role": user["role"],
            "credits": user["credits"],
            "plan": user.get("plan", "Free"),
            "owner_id": user.get("owner_id", ""),
            "created_at": user.get("created_at", ""),
            "is_impersonating": bool(session.get("is_impersonating")),
            "impersonator_username": session.get("impersonator_username", ""),
        }
    })


@auth_bp.route("/api/auth/impersonate/<int:uid>", methods=["POST"])
def impersonate_api(uid):
    current_role = session.get("role")
    if current_role != "superadmin" and not session.get("impersonator_id"):
        return jsonify({"success": False, "message": "Superadmin role required"}), 403

    target = db.get_platform_user_by_id(uid)
    if not target:
        return jsonify({"success": False, "message": "User not found"}), 404

    if "impersonator_id" not in session:
        session["impersonator_id"] = session.get("user_id")
        session["impersonator_username"] = session.get("username")

    session["user_id"] = target["id"]
    session["username"] = target["username"]
    session["role"] = target["role"]
    session["display_name"] = target.get("display_name") or target["username"]
    session["ap_user"] = target["username"]
    session["ap_role"] = target["role"]
    session["is_impersonating"] = True
    session["target_username"] = target["username"]

    return jsonify({
        "success": True,
        "message": f"Logged into account '{target['username']}'",
        "redirect": "/dashboard"
    })


@auth_bp.route("/api/auth/impersonate/revert", methods=["POST", "GET"])
def revert_impersonate_api():
    imp_id = session.get("impersonator_id")
    if not imp_id:
        if request.path.startswith("/api/"):
            return jsonify({"success": True, "redirect": "/dashboard"})
        return redirect(url_for("pages.dashboard_page"))

    admin_user = db.get_platform_user_by_id(imp_id)
    if not admin_user or admin_user["role"] != "superadmin":
        session.clear()
        if request.path.startswith("/api/"):
            return jsonify({"success": True, "redirect": "/login"})
        return redirect(url_for("pages.login_page"))

    session.pop("impersonator_id", None)
    session.pop("impersonator_username", None)
    session.pop("is_impersonating", None)
    session.pop("target_username", None)

    session["user_id"] = admin_user["id"]
    session["username"] = admin_user["username"]
    session["role"] = admin_user["role"]
    session["display_name"] = admin_user.get("display_name") or admin_user["username"]
    session["ap_user"] = admin_user["username"]
    session["ap_role"] = admin_user["role"]

    if request.is_json or request.headers.get("Accept") == "application/json":
        return jsonify({"success": True, "message": "Returned to superadmin", "redirect": "/dashboard"})
    return redirect(url_for("pages.dashboard_page"))


# ── OAuth Routes ──────────────────────────────────────────────────────────────

@auth_bp.route("/auth/oauth/google")
def oauth_google():
    if not GOOGLE_CLIENT_ID:
        return jsonify({"success": False, "message": "Google OAuth is not configured on this server"}), 400
    state = secrets.token_urlsafe(16)
    session["oauth_state"] = state
    redirect_uri = url_for("auth_api.oauth_google_callback", _external=True)
    google_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?client_id={GOOGLE_CLIENT_ID}"
        f"&response_type=code&scope=openid%20email%20profile&redirect_uri={redirect_uri}"
        f"&state={state}"
    )
    return redirect(google_url)


@auth_bp.route("/auth/oauth/google/callback")
def oauth_google_callback():
    code = request.args.get("code")
    if not code:
        return redirect(url_for("pages.login_page") + "?error=Google+auth+cancelled")

    redirect_uri = url_for("auth_api.oauth_google_callback", _external=True)
    token_url = "https://oauth2.googleapis.com/token"
    token_data = {
        "code": code,
        "client_id": GOOGLE_CLIENT_ID,
        "client_secret": GOOGLE_CLIENT_SECRET,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code"
    }
    try:
        r = requests.post(token_url, data=token_data, timeout=10)
        tokens = r.json()
        token = tokens.get("access_token")
        if not token:
            return redirect(url_for("pages.login_page") + "?error=Failed+to+obtain+Google+token")

        userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
        user_info = requests.get(userinfo_url, headers={"Authorization": f"Bearer {token}"}, timeout=10).json()
        email = user_info.get("email") or ""
        name = user_info.get("name") or (email.split("@")[0] if email else "User")

        # Find or create user
        username = "g_" + secrets.token_hex(4)
        user = db.get_platform_user_by_username(username)
        if not user:
            pw = secrets.token_hex(16)
            user = db.create_platform_user(
                username=username,
                email=email,
                password_hash=generate_password_hash(pw),
                plain_password=pw,
                role="free_user",
                credits=50,
                plan="Free",
                display_name=name
            )

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["display_name"] = user.get("display_name") or user["username"]
        session["ap_user"] = user["username"]
        session["ap_role"] = user["role"]

        return redirect(url_for("pages.dashboard_page"))
    except Exception as e:
        return redirect(url_for("pages.login_page") + "?error=" + str(e))


@auth_bp.route("/auth/oauth/discord")
def oauth_discord():
    if not DISCORD_CLIENT_ID:
        return jsonify({"success": False, "message": "Discord OAuth is not configured on this server"}), 400
    state = secrets.token_urlsafe(16)
    session["oauth_state"] = state
    redirect_uri = url_for("auth_api.oauth_discord_callback", _external=True)
    discord_url = (
        f"https://discord.com/api/oauth2/authorize?client_id={DISCORD_CLIENT_ID}"
        f"&response_type=code&scope=identify%20email&redirect_uri={redirect_uri}"
        f"&state={state}"
    )
    return redirect(discord_url)


@auth_bp.route("/auth/oauth/discord/callback")
def oauth_discord_callback():
    code = request.args.get("code")
    if not code:
        return redirect(url_for("pages.login_page") + "?error=Discord+auth+cancelled")

    redirect_uri = url_for("auth_api.oauth_discord_callback", _external=True)
    token_url = "https://discord.com/api/oauth2/token"
    token_data = {
        "client_id": DISCORD_CLIENT_ID,
        "client_secret": DISCORD_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    try:
        r = requests.post(token_url, data=token_data, headers=headers, timeout=10)
        tokens = r.json()
        token = tokens.get("access_token")
        if not token:
            return redirect(url_for("pages.login_page") + "?error=Failed+to+obtain+Discord+token")

        user_info = requests.get("https://discord.com/api/users/@me", headers={"Authorization": f"Bearer {token}"}, timeout=10).json()
        discord_username = user_info.get("username") or "User"
        email = user_info.get("email") or ""

        username = "d_" + secrets.token_hex(4)
        user = db.get_platform_user_by_username(username)
        if not user:
            pw = secrets.token_hex(16)
            user = db.create_platform_user(
                username=username,
                email=email,
                password_hash=generate_password_hash(pw),
                plain_password=pw,
                role="free_user",
                credits=50,
                plan="Free",
                display_name=user_info.get("global_name") or discord_username
            )

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["display_name"] = user.get("display_name") or user["username"]
        session["ap_user"] = user["username"]
        session["ap_role"] = user["role"]

        return redirect(url_for("pages.dashboard_page"))
    except Exception as e:
        return redirect(url_for("pages.login_page") + "?error=" + str(e))
