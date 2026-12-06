"""
SynDex Auth Platform - Web Page Routes
"""

from flask import Blueprint, render_template, redirect, url_for, session, jsonify, request, make_response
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


def _is_prefetch_request() -> bool:
    sp = (request.headers.get("Sec-Purpose") or request.headers.get("Purpose") or request.headers.get("X-Moz") or "").lower()
    return "prefetch" in sp


def _clear_auth_response(html_body: str):
    """Clear any existing login session so opening homepage/login/register never auto-logs in (ignoring browser prefetches)."""
    if _is_prefetch_request():
        return make_response(html_body)
    if session.get("user_id") or session.get("login_nonce"):
        session.clear()
    resp = make_response(html_body)
    resp.delete_cookie("elite_session", path="/")
    return resp


@pages_bp.route("/")
def home_page():
    """Public landing page or KeyAuth query params handler."""
    if request.args.get("type") or (request.args.get("ownerid") and request.args.get("name")):
        from flask import current_app
        return current_app.view_functions["keyauth_compat"]()
    return _clear_auth_response(render_template("index.html", server_base_url=_server_base_url()))


@pages_bp.route("/login")
def login_page():
    """Login page — always clears old session and requires explicit login."""
    return _clear_auth_response(render_template("login.html", server_base_url=_server_base_url()))


@pages_bp.route("/register")
def register_page():
    """Public Free Tier registration page with real Gmail OTP verification & Google Sign-In."""
    return _clear_auth_response(render_template("register.html", server_base_url=_server_base_url()))


@pages_bp.route("/dashboard")
@pages_bp.route("/dashboard/<path:subpath>")
@login_required
def dashboard_page(subpath=""):
    """Developer Control Panel — requires an active tab-bound login nonce."""
    user_id = session.get("user_id")
    tab_nonce = session.get("login_nonce") or ""
    if not user_id or not tab_nonce:
        session.clear()
        resp = redirect(url_for("pages.login_page"))
        resp.delete_cookie("elite_session", path="/")
        return resp
    is_fresh_login = bool(session.pop("just_logged_in", False))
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
        initial_tickets = []
    else:
        apps = db.list_applications(user["id"], user["role"])
        initial_tickets = db.list_tickets(user["id"], user["role"])
    initial_owner_policy = None
    initial_dash = {}
    if not is_team:
        role_l = (user.get("role") or "free_user").lower()
        try:
            from services.sdk_generator import list_languages
            initial_dash["sdk_languages"] = {"success": True, "data": list_languages()}
        except Exception:
            pass
        try:
            if role_l != "superadmin" and (sub_info.get("is_expired") or not sub_info.get("variables_active")):
                initial_dash["variables"] = {
                    "success": True,
                    "variables_locked": True,
                    "data": [],
                    "message": "Variables Management requires Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
                }
            else:
                initial_dash["variables"] = {
                    "success": True,
                    "variables_locked": False,
                    "data": db.list_app_variables(user["id"], user["role"]),
                }
        except Exception:
            pass
        try:
            if role_l != "superadmin" and (sub_info.get("is_expired") or not sub_info.get("blacklists_active")):
                initial_dash["security_rules"] = {
                    "success": True,
                    "rules_locked": True,
                    "data": [],
                    "message": "Blacklists & Whitelists require Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
                }
            else:
                rules = db.list_access_rules(user["id"], user["role"])
                for r in rules:
                    rsn = str(r.get("reason") or "")
                    is_sys = "anti-crack" in rsn.lower()
                    r["is_system_protected"] = is_sys
                    if is_sys and role_l != "superadmin":
                        r["reason"] = "Security Blacklist (Owner Protected)"
                initial_dash["security_rules"] = {"success": True, "rules_locked": False, "data": rules}
        except Exception:
            pass
        try:
            if role_l != "superadmin" and (sub_info.get("is_expired") or not sub_info.get("file_management_active")):
                initial_dash["files"] = {
                    "success": True,
                    "files_locked": True,
                    "files": [],
                    "message": "File Management is not included in Free Trial. Upgrade to Developer Plan (₹150/30d) or Seller Plan (₹399/30d) to unlock Files.",
                }
            else:
                from routes.files_api import _enrich_file
                raw_files = db.list_user_files(user["id"], user["role"])
                initial_dash["files"] = {
                    "success": True,
                    "files_locked": False,
                    "files": [_enrich_file(dict(f)) for f in raw_files],
                }
        except Exception:
            pass
    if not is_team and (user.get("role") or "").lower() == "superadmin":
        try:
            pol = db.get_owner_control_state()
            raw_wh = pol.get("global_crack_webhook_url") or ""
            masked_wh = (raw_wh[:34] + "••••••") if len(raw_wh) > 36 else ("••••••" if raw_wh else "")
            initial_owner_policy = {
                "maintenance_mode": pol["maintenance_mode"],
                "maintenance_reason": pol["maintenance_reason"],
                "maintenance_eta": pol["maintenance_eta"],
                "min_sdk_version": pol["min_sdk_version"],
                "latest_sdk_version": pol["latest_sdk_version"],
                "sdk_update_notice": pol["sdk_update_notice"],
                "sdk_strict_integrity": pol["sdk_strict_integrity"],
                "sdk_github_url": pol["sdk_github_url"],
                "global_crack_alert_title": pol["global_crack_alert_title"],
                "global_crack_client_notice": pol["global_crack_client_notice"],
                "has_global_webhook": bool(raw_wh),
                "global_crack_webhook_masked": masked_wh,
                "google_redirect_uri": pol.get("google_redirect_uri") or "",
            }
        except Exception:
            initial_owner_policy = None
        try:
            from services import anti_crack
            ac_apps = []
            for a in apps:
                cfg = anti_crack.get_app_anti_crack_config(a)
                ac_apps.append({
                    "id": a["id"],
                    "name": a["name"],
                    "app_id": a.get("app_id", ""),
                    "owner_username": a.get("owner_username") or "Owner",
                    "anti_crack_enabled": cfg["enabled"],
                    "anti_crack_auto_ban": cfg["auto_ban"],
                    "anti_crack_custom_tools": cfg["custom_tools"],
                    "total_signatures": len(cfg["signatures"]),
                })
            initial_dash["anti_crack"] = {
                "success": True,
                "apps": ac_apps,
                "global_custom_tools": db.get_setting("global_anti_crack_custom_tools", ""),
                "categories": anti_crack.DEFAULT_SIGNATURE_CATEGORIES,
                "total_default_signatures": len(anti_crack.DEFAULT_CRACKER_SIGNATURES),
                "logs": db.list_anti_crack_logs(user["id"], user["role"], limit=200),
            }
        except Exception:
            pass
    return render_template(
        "dashboard.html",
        user=user_dict,
        apps=apps,
        initial_plans=list(db.PLAN_CATALOG.values()),
        initial_tickets=initial_tickets,
        initial_owner_policy=initial_owner_policy,
        initial_dash=initial_dash,
        server_base_url=_server_base_url(),
        tab_nonce=tab_nonce,
        is_fresh_login=is_fresh_login,
    )


@pages_bp.route("/docs")
def docs_page():
    """Integration & SDK documentation."""
    return render_template("docs.html", server_base_url=_server_base_url())


@pages_bp.route("/integrate")
def integrate_page():
    """Website integration guide (live server URL + endpoints + code)."""
    return render_template("integrate.html", server_base_url=_server_base_url())


@pages_bp.route("/privacy")
def privacy_page():
    """Public Privacy Policy page for Google OAuth compliance."""
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'/>"
        "<meta name='viewport' content='width=device-width,initial-scale=1.0'/>"
        "<title>Privacy Policy — ELITE AUTH</title>"
        "<style>body{margin:0;background:#050408;color:#e2e8f0;font-family:Inter,system-ui,sans-serif;line-height:1.65;padding:40px 20px;}"
        ".wrap{max-width:760px;margin:0 auto;background:rgba(16,14,22,0.88);border:1px solid rgba(239,35,60,0.28);border-radius:16px;padding:34px;}"
        "h1{color:#fff;margin-top:0;}h2{color:#ff6b81;margin-top:26px;font-size:17px;}a{color:#ff6b81;}</style></head><body>"
        "<div class='wrap'><h1>ELITE AUTH — Privacy Policy</h1>"
        "<p>Last updated: 2026</p>"
        "<h2>1. Information We Collect</h2>"
        "<p>When you register or sign in with Google on ELITE AUTH, we collect only your basic profile information: display name, verified email address, and Google account identifier. We do not access your contacts, files, Drive, or Gmail messages.</p>"
        "<h2>2. How We Use Information</h2>"
        "<p>Your verified email and profile are used solely to authenticate your developer account, prevent abuse, deliver password reset or verification codes, and manage your license platform subscriptions.</p>"
        "<h2>3. Data Storage &amp; Deletion</h2>"
        "<p>Account records are stored securely and are never sold or shared with third-party advertisers. You may request account deletion at any time through the in-dashboard Support Ticket center.</p>"
        "<h2>4. Contact</h2>"
        "<p>For privacy inquiries, open a support ticket inside your <a href='/dashboard'>ELITE AUTH Dashboard</a> or return to <a href='/'>Home</a>.</p>"
        "</div></body></html>"
    ), 200, {"Content-Type": "text/html; charset=utf-8"}


@pages_bp.route("/terms")
def terms_page():
    """Public Terms of Service page for Google OAuth compliance."""
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'/>"
        "<meta name='viewport' content='width=device-width,initial-scale=1.0'/>"
        "<title>Terms of Service — ELITE AUTH</title>"
        "<style>body{margin:0;background:#050408;color:#e2e8f0;font-family:Inter,system-ui,sans-serif;line-height:1.65;padding:40px 20px;}"
        ".wrap{max-width:760px;margin:0 auto;background:rgba(16,14,22,0.88);border:1px solid rgba(239,35,60,0.28);border-radius:16px;padding:34px;}"
        "h1{color:#fff;margin-top:0;}h2{color:#ff6b81;margin-top:26px;font-size:17px;}a{color:#ff6b81;}</style></head><body>"
        "<div class='wrap'><h1>ELITE AUTH — Terms of Service</h1>"
        "<p>Last updated: 2026</p>"
        "<h2>1. Platform Usage</h2>"
        "<p>ELITE AUTH provides software licensing, HWID verification, and developer authentication APIs. Account owners are responsible for securing their credentials and applications.</p>"
        "<h2>2. Subscriptions &amp; Quotas</h2>"
        "<p>Free Tier and paid plans operate under their published application, user, license key, and Seller API limits. Expired paid plans automatically pause applications until renewed.</p>"
        "<h2>3. Support</h2>"
        "<p>All billing and technical requests are handled through the official in-panel Ticket System. <a href='/'>Return to Home</a></p>"
        "</div></body></html>"
    ), 200, {"Content-Type": "text/html; charset=utf-8"}


@pages_bp.route("/health")
def health_check():
    """Service health indicator."""
    mongo = {}
    audit = None
    try:
        from services import mongo_persistence
        mongo = mongo_persistence.status()
        if request.args.get("audit") == "1":
            audit = mongo_persistence.audit_clusters()
    except Exception:
        pass
    payload = {
        "status": "healthy",
        "service": "ELITE Auth Platform",
        "version": "2.0.0",
        "mongo": {
            "configured": bool(mongo.get("uri_count")),
            "uri_count": mongo.get("uri_count") or 0,
            "ok": bool(mongo.get("ok")),
            "last_sync": mongo.get("last_sync"),
            "restored": bool(mongo.get("restored")),
            "auto_recovered": bool(mongo.get("auto_recovered")),
            "restored_cluster": mongo.get("restored_cluster"),
            "stats": mongo.get("stats"),
            "error": mongo.get("last_error") or None,
        },
    }
    if audit is not None:
        payload["audit"] = audit
    return jsonify(payload)
