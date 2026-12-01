"""
SynDex Auth Platform - Web Page Routes
"""

from flask import Blueprint, render_template, redirect, url_for, session, jsonify, request
from .auth_api import login_required
from config import PUBLIC_BASE_URL

pages_bp = Blueprint("pages", __name__)


def _server_base_url() -> str:
    """Public base URL of this server (proxy forwarded host, else env override, else current request)."""
    fwd_host = request.headers.get("X-Forwarded-Host", "").strip()
    fwd_proto = request.headers.get("X-Forwarded-Proto", "https").strip()
    if fwd_host:
        return f"{fwd_proto}://{fwd_host}".rstrip("/")
    if PUBLIC_BASE_URL:
        return PUBLIC_BASE_URL
    return request.url_root.rstrip("/")


@pages_bp.route("/")
def home_page():
    """Public landing page or KeyAuth query params handler."""
    if request.args.get("type") or (request.args.get("ownerid") and request.args.get("name")):
        from flask import current_app
        return current_app.view_functions["keyauth_compat"]()
    return render_template("index.html", server_base_url=_server_base_url())


@pages_bp.route("/login")
def login_page():
    """Login page — always requires explicit username & password entry."""
    return render_template("login.html", server_base_url=_server_base_url())


@pages_bp.route("/register")
def register_page():
    """Public Free Tier registration page with real Gmail OTP verification & Google Sign-In."""
    return render_template("register.html", server_base_url=_server_base_url())


@pages_bp.route("/dashboard")
@pages_bp.route("/dashboard/<path:subpath>")
@login_required
def dashboard_page(subpath=""):
    """Developer Control Panel."""
    user_id = session.get("user_id")
    from database import db
    user = db.get_platform_user_by_id(user_id) if user_id else None
    if not user:
        session.clear()
        return redirect(url_for("pages.login_page"))

    sub_info = db.evaluate_user_subscription(user["id"], auto_pause=True)
    is_team = bool(session.get("is_team_member"))
    user_dict = {
        "id": user["id"],
        "username": session.get("username") if is_team else user["username"],
        "display_name": session.get("display_name") if is_team else (user.get("display_name") or user["username"]),
        "email": user.get("email") or "",
        "role": "team_member" if is_team else user["role"],
        "credits": user["credits"],
        "plan": "Team Access" if is_team else sub_info["plan"],
        "owner_id": user.get("owner_id", ""),
        "is_team_member": is_team,
        "is_impersonating": bool(session.get("is_impersonating")),
        "assigned_app_id": session.get("assigned_app_id") if is_team else None,
        "permissions": session.get("permissions", "") if is_team else "all",
        "subscription": sub_info,
    }
    if is_team:
        assigned_app = db.get_application(session.get("assigned_app_id"))
        apps = [assigned_app] if assigned_app else []
    else:
        apps = db.list_applications(user["id"], user["role"])
    return render_template("dashboard.html", user=user_dict, apps=apps, server_base_url=_server_base_url())


@pages_bp.route("/docs")
def docs_page():
    """Integration & SDK documentation."""
    return render_template("docs.html", server_base_url=_server_base_url())


@pages_bp.route("/integrate")
def integrate_page():
    """Website integration guide (live server URL + endpoints + code)."""
    return render_template("integrate.html", server_base_url=_server_base_url())


@pages_bp.route("/health")
def health_check():
    """Service health indicator."""
    mongo = {}
    try:
        from services import mongo_persistence
        mongo = mongo_persistence.status()
    except Exception:
        pass
    return jsonify({
        "status": "healthy",
        "service": "ELITE Auth Platform",
        "version": "2.0.0",
        "mongo": {
            "configured": bool(mongo.get("uri_count")),
            "uri_count": mongo.get("uri_count") or 0,
            "ok": bool(mongo.get("ok")),
            "last_sync": mongo.get("last_sync"),
            "restored": bool(mongo.get("restored")),
            "error": mongo.get("last_error") or None,
        },
    })
