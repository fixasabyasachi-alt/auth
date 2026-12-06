"""
SynDex Auth Platform - Applications, Credentials, License Keys, Webhooks, Users, SDK
"""

import io
import secrets
import time
from datetime import datetime, timedelta
from functools import wraps
from flask import Blueprint, jsonify, request, send_file, session

from config import PUBLIC_BASE_URL
from database import db
from services.sdk_generator import generate_sdk, generate_all_sdks, get_sdk_file, list_languages
from services import webhook_service, security

platform_bp = Blueprint("platform_api", __name__, url_prefix="/api/auth-platform")


def _public_base_url() -> str:
    """Server URL baked into generated SDK files."""
    return (PUBLIC_BASE_URL or request.url_root.rstrip("/"))


# ── Auth & Role Decorators ───────────────────────────────────────────────────

def _platform_user():
    if session.get("is_team_member"):
        u = db.get_platform_user_by_id(session.get("user_id"))
        if u:
            u_copy = dict(u)
            u_copy["username"] = session.get("username")
            u_copy["display_name"] = session.get("display_name")
            u_copy["role"] = "team_member"
            u_copy["is_team_member"] = True
            u_copy["assigned_app_id"] = session.get("assigned_app_id")
            u_copy["permissions"] = session.get("permissions", "")
            return u_copy
    user_id = session.get("user_id")
    if user_id:
        u = db.get_platform_user_by_id(user_id)
        if u:
            return u
    username = session.get("username") or session.get("ap_user")
    if username:
        return db.get_platform_user_by_username(username)
    return None


def _platform_user_id():
    u = _platform_user()
    return u["id"] if u else None


def _platform_role():
    u = _platform_user()
    return u["role"] if u else "user"


def api_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not _platform_user():
            return jsonify({"success": False, "message": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated


def super_admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not _platform_user():
            return jsonify({"success": False, "message": "Authentication required"}), 401
        if _platform_role() != "superadmin":
            return jsonify({"success": False, "message": "Owner access required"}), 403
        return f(*args, **kwargs)
    return decorated


# ── Me endpoint ──────────────────────────────────────────────────────────────

@platform_bp.route("/me")
def auth_platform_me():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Not logged in"}), 401
    sub_info = db.evaluate_user_subscription(user["id"], auto_pause=True)
    return jsonify({
        "success": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "role": user["role"],
            "credits": user.get("credits", 0),
            "plan": sub_info["plan"],
            "owner_id": user.get("owner_id", ""),
            "is_team_member": bool(user.get("is_team_member")),
            "assigned_app_id": user.get("assigned_app_id"),
            "permissions": user.get("permissions", ""),
            "subscription": sub_info,
        }
    })


# ── Platform Users (Super Admin) ─────────────────────────────────────────────

@platform_bp.route("/platform-users", methods=["GET"])
@api_login_required
def list_platform_users():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Owner access required"}), 403
    users = db.list_platform_users(_platform_role())
    for u in users:
        u["subscription"] = db.evaluate_user_subscription(u, auto_pause=True)
    return jsonify({"success": True, "data": users, "platform_users": users})


@platform_bp.route("/platform-users", methods=["POST"])
@api_login_required
def create_platform_user():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Owner access required"}), 403

    body = request.json or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    if not username or not password:
        return jsonify({"success": False, "message": "username and password required"}), 400

    from werkzeug.security import generate_password_hash
    pw_hash = generate_password_hash(password)
    try:
        assigned_app_ids = (body.get("assigned_app_ids") or "all").strip()
        plan = (body.get("plan") or "Free").strip()
        plan_days = int(body.get("plan_days") or 0)
        plan_expires_at = db.add_days(plan_days) if plan_days > 0 else (body.get("plan_expires_at") or "").strip()

        raw_seller_enabled = body.get("seller_api_enabled")
        if raw_seller_enabled is None:
            seller_api_enabled = 1 if db._plan_key(plan) == "seller" else 0
        else:
            seller_api_enabled = 1 if str(raw_seller_enabled).lower() in ("1", "true", "yes", "on") else 0

        seller_api_days = int(body.get("seller_api_days") or 0)
        if seller_api_enabled:
            if seller_api_days > 0:
                seller_api_expires_at = db.add_days(seller_api_days)
            else:
                seller_api_expires_at = (body.get("seller_api_expires_at") or plan_expires_at).strip()
        else:
            seller_api_expires_at = ""

        role_val = (body.get("role") or ("free_user" if db._plan_key(plan) == "free" else "admin")).strip().lower()
        if role_val not in ("superadmin", "admin", "reseller", "free_user"):
            role_val = "free_user"
        if role_val == "superadmin":
            plan = "Enterprise Owner"
            plan_expires_at = ""
            seller_api_enabled = 1
            seller_api_expires_at = ""
            assigned_app_ids = "all"
        user = db.create_platform_user(
            username=username,
            email=(body.get("email") or None),
            password_hash=pw_hash,
            plain_password=password,
            role=role_val,
            credits=int(body.get("credits") if body.get("credits") is not None else 500),
            plan=plan,
            display_name=(body.get("display_name") or username),
            assigned_app_ids=assigned_app_ids,
            plan_expires_at=plan_expires_at,
            seller_api_enabled=seller_api_enabled,
            seller_api_expires_at=seller_api_expires_at,
        )
        user["subscription"] = db.evaluate_user_subscription(user, auto_pause=False)
        try:
            from services import mongo_persistence
            mongo_persistence.trigger_sync_async()
        except Exception:
            pass
        return jsonify({"success": True, "data": user, "message": "Account created successfully!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@platform_bp.route("/platform-users/<int:uid>", methods=["POST", "PUT"])
@api_login_required
def update_platform_user(uid):
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Owner access required"}), 403

    body = request.json or {}
    kwargs = {}
    if "username" in body:
        kwargs["username"] = (body["username"] or "").strip()
    if "email" in body:
        kwargs["email"] = (body["email"] or None)
    if "role" in body:
        r_req = (body["role"] or "").strip().lower()
        if r_req in ("superadmin", "admin", "reseller", "free_user"):
            kwargs["role"] = r_req
    if "plan" in body:
        kwargs["plan"] = body["plan"]
    if "credits" in body:
        kwargs["credits"] = int(body["credits"] or 0)
    if "display_name" in body:
        kwargs["display_name"] = body["display_name"]
    if "assigned_app_ids" in body:
        kwargs["assigned_app_ids"] = str(body["assigned_app_ids"] or "all").strip()
    if "plan_days" in body and body["plan_days"] not in (None, ""):
        pd = int(body["plan_days"])
        kwargs["plan_expires_at"] = db.add_days(pd) if pd > 0 else ""
    elif "plan_expires_at" in body:
        kwargs["plan_expires_at"] = (body["plan_expires_at"] or "").strip()
    if "seller_api_enabled" in body and body["seller_api_enabled"] is not None:
        kwargs["seller_api_enabled"] = 1 if str(body["seller_api_enabled"]).lower() in ("1", "true", "yes", "on") else 0
    if "seller_api_days" in body and body["seller_api_days"] not in (None, ""):
        sd = int(body["seller_api_days"])
        kwargs["seller_api_expires_at"] = db.add_days(sd) if sd > 0 else ""
    elif "seller_api_expires_at" in body:
        kwargs["seller_api_expires_at"] = (body["seller_api_expires_at"] or "").strip()
    if body.get("password"):
        from werkzeug.security import generate_password_hash
        kwargs["password_hash"] = generate_password_hash(body["password"])
        kwargs["plain_password"] = body["password"]

    target = db.get_platform_user_by_id(uid)
    if not target:
        return jsonify({"success": False, "message": "User not found"}), 404
    if target.get("username") == "Dhruv":
        kwargs["username"] = "Dhruv"
        kwargs["role"] = "superadmin"
        kwargs["plan"] = "Enterprise Owner"
    elif kwargs.get("role") == "superadmin":
        kwargs["plan"] = "Enterprise Owner"
        kwargs["plan_expires_at"] = ""
        kwargs["seller_api_enabled"] = 1
        kwargs["seller_api_expires_at"] = ""
        kwargs["assigned_app_ids"] = "all"
        kwargs["credits"] = 999999

    db.update_platform_user(uid, **kwargs)
    # If plan was renewed/extended to non-expired state, auto-unpause owned apps
    sub_after = db.evaluate_user_subscription(uid, auto_pause=False)
    if not sub_after.get("is_expired") and ("plan_days" in body or "plan_expires_at" in body or "plan" in body):
        with db.get_conn() as conn:
            conn.execute("UPDATE applications SET paused=0 WHERE owner_user_id=?", (uid,))
        db.notify_db_write()

    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    u = db.get_platform_user_by_id(uid)
    if not u:
        return jsonify({"success": False, "message": "User not found"}), 404
    u["subscription"] = db.evaluate_user_subscription(u, auto_pause=True)
    return jsonify({"success": True, "data": u})


@platform_bp.route("/platform-users/<int:uid>/impersonate", methods=["POST"])
@api_login_required
def impersonate_platform_user(uid):
    if _platform_role() != "superadmin" and not session.get("impersonator_id"):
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
    session["login_nonce"] = secrets.token_hex(16)
    session["just_logged_in"] = True

    return jsonify({
        "success": True,
        "message": f"Logged in as {target['username']}",
        "redirect": "/dashboard"
    })


@platform_bp.route("/impersonate/revert", methods=["POST", "GET"])
def revert_platform_impersonation():
    imp_id = session.get("impersonator_id")
    if not imp_id:
        return jsonify({"success": True, "redirect": "/dashboard"})

    admin_user = db.get_platform_user_by_id(imp_id)
    if not admin_user or admin_user["role"] != "superadmin":
        session.clear()
        return jsonify({"success": True, "redirect": "/login"})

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
    session["login_nonce"] = secrets.token_hex(16)
    session["just_logged_in"] = True

    return jsonify({"success": True, "redirect": "/dashboard"})


@platform_bp.route("/profile", methods=["POST", "PUT"])
@api_login_required
def update_profile_settings():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401

    body = request.json or {}
    display_name = (body.get("display_name") or "").strip()
    email = (body.get("email") or "").strip() or None
    password = body.get("password") or ""

    kwargs = {}
    if display_name:
        kwargs["display_name"] = display_name
        session["display_name"] = display_name
    if email is not None:
        kwargs["email"] = email
    if password:
        from werkzeug.security import generate_password_hash
        kwargs["password_hash"] = generate_password_hash(password)
        kwargs["plain_password"] = password

    if kwargs:
        db.update_platform_user(user["id"], **kwargs)

    return jsonify({"success": True, "message": "Profile updated successfully"})


@platform_bp.route("/platform-users/<int:uid>", methods=["DELETE"])
@api_login_required
def delete_platform_user(uid):
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Superadmin only"}), 403
    if uid == _platform_user_id():
        return jsonify({"success": False, "message": "You cannot delete your own active account."}), 400
    target = db.get_platform_user_by_id(uid)
    if not target:
        return jsonify({"success": False, "message": "User not found"}), 404
    if target.get("role") == "superadmin" or target.get("username") == "Dhruv":
        return jsonify({"success": False, "message": "Superadmin root account is protected and cannot be deleted."}), 400
    try:
        db.delete_platform_user(uid)
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400
    try:
        from services import mongo_persistence
        # Purge ALL historical GridFS backups + chunks across every MongoDB cluster so deleted user leaves zero backup trace
        mongo_persistence.purge_and_compact_all_clusters()
    except Exception:
        pass
    return jsonify({"success": True, "message": "User and all linked apps/keys/backups purged cleanly across DB & MongoDB."})


# ── Applications ─────────────────────────────────────────────────────────────

@platform_bp.route("/applications", methods=["GET"])
@api_login_required
def list_applications():
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        assigned_ids_str = str(session.get("assigned_app_ids") or session.get("assigned_app_id") or "all").strip()
        if assigned_ids_str == "all" or not assigned_ids_str:
            allowed_apps = db.list_applications(owner_id, "superadmin")
        else:
            ids = [int(x.strip()) for x in assigned_ids_str.split(",") if x.strip().isdigit()]
            allowed_apps = [db.get_application(aid) for aid in ids if db.get_application(aid)]

        res_apps = []
        with db.get_conn() as c:
            for app_obj in allowed_apps:
                app_dict = dict(app_obj)
                cnt = c.execute("SELECT COUNT(*) as n FROM auth_credentials WHERE application_id=?", (app_dict["id"],)).fetchone()
                app_dict["credential_count"] = cnt["n"] if cnt else 0
                kcnt = c.execute("SELECT COUNT(*) as n FROM license_keys WHERE application_id=?", (app_dict["id"],)).fetchone()
                app_dict["key_count"] = kcnt["n"] if kcnt else 0
                res_apps.append(app_dict)
        return jsonify({"success": True, "data": res_apps})

    apps = db.list_applications(owner_id, role)
    return jsonify({"success": True, "data": apps})


@platform_bp.route("/applications", methods=["POST"])
@api_login_required
def create_application():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    name = (body.get("name") or "").strip()
    if not name:
        return jsonify({"success": False, "message": "name required"}), 400

    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired"):
        return jsonify({"success": False, "message": "Your subscription has expired. All apps are paused — open a Buy Plan ticket to renew."}), 403
    if sub.get("max_apps", -1) != -1 and sub.get("apps_used", 0) >= sub["max_apps"]:
        return jsonify({
            "success": False,
            "message": f"Plan limit reached: {sub['plan']} supports up to {sub['max_apps']} application(s). Upgrade your plan to create more."
        }), 403
    if role != "superadmin" and int(sub.get("apps_used") or 0) >= 25:
        return jsonify({
            "success": False,
            "message": "Maximum limit of 25 applications reached for this account. Delete unused applications or contact Owner."
        }), 403

    # Strict anti-spam cooldown for non-superadmin: max 1 app per 1 minute AND max 5 apps per 5 minutes
    if role != "superadmin":
        ip_addr = security.client_ip()
        now_utc = datetime.utcnow()
        cur_min_lbl = now_utc.strftime("%d/%m/%Y, %H:%M")
        last_5m_lbls = tuple((now_utc - timedelta(minutes=m)).strftime("%d/%m/%Y, %H:%M") for m in range(5))
        with db.get_conn() as conn:
            dup_row = conn.execute(
                "SELECT id FROM applications WHERE owner_user_id=? AND lower(trim(name))=lower(?) LIMIT 1",
                (int(owner_id), name),
            ).fetchone()
            if dup_row:
                if security.record_spam_tap_and_should_kick(owner_id, ip_addr, "create_app", kick_after=6, window_sec=15):
                    session.clear()
                    return jsonify({
                        "success": False,
                        "force_logout": True,
                        "redirect": "/login?kicked=spam",
                        "message": "Spam tapping detected — signed out from ELITE AUTH.",
                    }), 429
                return jsonify({"success": False, "message": f"Application named '{name}' already exists in your account."}), 409
            cnt_1m = int(conn.execute(
                "SELECT COUNT(*) FROM applications WHERE owner_user_id=? AND created_at=?",
                (int(owner_id), cur_min_lbl),
            ).fetchone()[0])
            placeholders = ",".join("?" for _ in last_5m_lbls)
            cnt_5m = int(conn.execute(
                f"SELECT COUNT(*) FROM applications WHERE owner_user_id=? AND created_at IN ({placeholders})",
                (int(owner_id), *last_5m_lbls),
            ).fetchone()[0])

        ok_1m, wait_1m = security.check_user_rolling_limit(f"app_1m:{owner_id}", 1, 60)
        ok_5m, wait_5m = security.check_user_rolling_limit(f"app_5m:{owner_id}", 5, 300)
        if cnt_1m >= 1 or not ok_1m:
            wait_s = max(wait_1m, 45)
            if security.record_spam_tap_and_should_kick(owner_id, ip_addr, "create_app", kick_after=6, window_sec=15):
                session.clear()
                return jsonify({
                    "success": False,
                    "force_logout": True,
                    "redirect": "/login?kicked=spam",
                    "message": "Spam tapping detected — signed out from ELITE AUTH.",
                }), 429
            return jsonify({
                "success": False,
                "message": f"Wait {wait_s}s — you can create only 1 application per minute.",
                "retry_after": wait_s,
            }), 429
        if cnt_5m >= 5 or not ok_5m:
            wait_s = max(wait_5m, 120)
            if security.record_spam_tap_and_should_kick(owner_id, ip_addr, "create_app", kick_after=6, window_sec=15):
                session.clear()
                return jsonify({
                    "success": False,
                    "force_logout": True,
                    "redirect": "/login?kicked=spam",
                    "message": "Spam tapping detected — signed out from ELITE AUTH.",
                }), 429
            return jsonify({
                "success": False,
                "message": "Rate limit reached: maximum 5 applications allowed every 5 minutes.",
                "retry_after": wait_s,
            }), 429

    try:
        app_row = db.create_application(
            owner_user_id=owner_id,
            name=name,
            description=(body.get("description") or "").strip(),
            version=(body.get("version") or "1.0.0").strip(),
        )
    except ValueError as e:
        if role != "superadmin" and security.record_spam_tap_and_should_kick(owner_id, security.client_ip(), "create_app", kick_after=4, window_sec=20):
            session.clear()
            return jsonify({
                "success": False,
                "force_logout": True,
                "redirect": "/login?kicked=spam",
                "message": "Spam tapping detected — signed out from ELITE AUTH.",
            }), 429
        return jsonify({"success": False, "message": str(e)}), 409

    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass

    return jsonify({"success": True, "data": app_row})


@platform_bp.route("/applications/<int:app_id>", methods=["DELETE"])
@api_login_required
def delete_application(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if db.delete_application(app_id, owner_id, role):
        try:
            from services import mongo_persistence
            mongo_persistence.trigger_sync_async()
        except Exception:
            pass
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/applications/<int:app_id>/settings", methods=["PUT", "POST"])
@platform_bp.route("/applications/<int:app_id>", methods=["PUT", "POST", "PATCH"])
@api_login_required
def update_application_settings_endpoint(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    kwargs = {}
    if "name" in body:
        kwargs["name"] = (body["name"] or "").strip()
    if "description" in body:
        kwargs["description"] = (body["description"] or "").strip()
    if "version" in body:
        kwargs["version"] = (body["version"] or "1.0.0").strip()
    if "download_link" in body:
        kwargs["download_link"] = (body["download_link"] or "").strip()
    if "paused" in body:
        want_paused = 1 if body["paused"] in (1, True, "1", "true", "True") else 0
        if want_paused == 0 and role != "superadmin":
            sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
            if sub.get("is_expired"):
                return jsonify({"success": False, "message": "Subscription expired — cannot unpause application until you renew your plan."}), 403
        kwargs["paused"] = want_paused

    if not kwargs:
        return jsonify({"success": False, "message": "No fields to update"}), 400

    try:
        ok = db.update_application_settings(app_id, owner_id, role, **kwargs)
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 409
    if ok:
        try:
            from services import mongo_persistence
            mongo_persistence.trigger_sync_async()
        except Exception:
            pass
        updated_app = db.get_application(app_id)
        return jsonify({"success": True, "data": updated_app})
    return jsonify({"success": False, "message": "Application not found or unauthorized"}), 404


@platform_bp.route("/applications/<int:app_id>/reset-secret", methods=["POST"])
@api_login_required
def reset_app_secret(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    sec = db.reset_app_secret(app_id, owner_id, role)
    if sec:
        return jsonify({"success": True, "secret": sec})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/applications/<int:app_id>/apikey", methods=["GET"])
@api_login_required
def get_app_api_key(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    app = db.get_application(app_id)
    if not app:
        return jsonify({"success": False, "message": "Application not found"}), 404
    if not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Access denied"}), 403
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired") or not sub.get("seller_api_active"):
        return jsonify({
            "success": True,
            "seller_api_locked": True,
            "api_key": "",
            "data": None,
            "message": "Seller API is locked on your current plan. Purchase Seller Plan (₹399/30d or ₹1,500/1yr) to unlock Seller API."
        })
    key_info = db.get_or_create_app_api_key(owner_id, app_id)
    return jsonify({"success": True, "seller_api_locked": False, "api_key": key_info["key_value"], "data": key_info})


@platform_bp.route("/applications/<int:app_id>/apikey/regenerate", methods=["POST"])
@api_login_required
def regenerate_app_api_key_endpoint(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    app = db.get_application(app_id)
    if not app:
        return jsonify({"success": False, "message": "Application not found"}), 404
    if not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Access denied"}), 403
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired") or not sub.get("seller_api_active"):
        return jsonify({
            "success": False,
            "seller_api_locked": True,
            "message": "Seller API access requires an active Seller Plan (₹399/30d or ₹1,500/1yr)."
        }), 403
    key_info = db.regenerate_app_api_key(owner_id, app_id)
    return jsonify({"success": True, "api_key": key_info["key_value"], "data": key_info})


# ── Credentials (End Users) ──────────────────────────────────────────────────

@platform_bp.route("/credentials", methods=["GET"])
@api_login_required
def list_credentials():
    owner_id = _platform_user_id()
    role = _platform_role()
    app_id = request.args.get("application_id", type=int)
    creds = db.list_auth_credentials(owner_id, role, application_id=app_id)
    for c in creds:
        ban_txt = str(c.get("banned") or "")
        is_sec = "anti-crack" in ban_txt.lower()
        c["is_security_blacklisted"] = is_sec
        if is_sec and role != "superadmin":
            c["banned"] = "Security Blacklist (Owner Protected)"
    return jsonify({"success": True, "data": creds})


@platform_bp.route("/credentials", methods=["POST"])
@api_login_required
def create_credential():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    app_id = body.get("application_id")
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    days = int(body.get("days") or 30)
    hwid = (body.get("hwid") or "none").strip()
    notes = (body.get("notes") or "").strip()

    if not app_id or not username or not password:
        return jsonify({"success": False, "message": "application_id, username, password required"}), 400

    if not db.user_has_app_access(owner_id, role, int(app_id)):
        return jsonify({"success": False, "message": "Access denied to this application"}), 403

    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired"):
        return jsonify({"success": False, "message": "Subscription expired — renew your plan to create users."}), 403
    max_per_app = sub.get("max_users_per_app", sub.get("max_users", -1))
    if max_per_app != -1 and db.count_app_credentials(int(app_id)) >= max_per_app:
        return jsonify({
            "success": False,
            "message": f"Plan limit reached: {sub['plan']} supports up to {max_per_app:,} users per application. Upgrade your plan for higher limits."
        }), 403

    cred_id = db.create_auth_credential(
        owner_user_id=owner_id, application_id=int(app_id),
        username=username, password=password, days=days, hwid=hwid, notes=notes,
    )

    return jsonify({"success": True, "id": cred_id})


@platform_bp.route("/credentials/<int:cred_id>/toggle", methods=["POST"])
@api_login_required
def toggle_credential(cred_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    existing = db.get_auth_credential_by_id(cred_id)
    if existing and role != "superadmin" and "anti-crack" in str(existing.get("banned") or "").lower():
        return jsonify({"success": False, "message": "This account is permanently blacklisted by System Security. Only the Main Owner can unban it."}), 403
    if db.toggle_auth_credential(cred_id, owner_id, role):
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/credentials/<int:cred_id>/extend", methods=["POST"])
@api_login_required
def extend_credential(cred_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    extra_days = int(body.get("days") or 0)
    if extra_days < 1:
        return jsonify({"success": False, "message": "days must be ≥ 1"}), 400
    if db.extend_auth_credential(cred_id, owner_id, role, extra_days):
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/credentials/<int:cred_id>/ban", methods=["POST"])
@api_login_required
def ban_credential(cred_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    reason = (body.get("reason") or "").strip()
    existing = db.get_auth_credential_by_id(cred_id)
    if existing and role != "superadmin" and "anti-crack" in str(existing.get("banned") or "").lower():
        return jsonify({"success": False, "message": "This account is permanently blacklisted by System Security. Only the Main Owner can unban it."}), 403
    with db.get_conn() as conn:
        row = conn.execute(
            "SELECT application_id, username, hwid, expires_at FROM auth_credentials WHERE id=?",
            (cred_id,),
        ).fetchone()
    if db.ban_auth_credential(cred_id, owner_id, role, reason):
        if row and row["application_id"]:
            app = db.get_application(int(row["application_id"])) or {}
            webhook_service.dispatch(
                int(row["application_id"]), "ban",
                app_name=app.get("name", ""), username=row["username"],
                hwid=row["hwid"] or "", expiry=row["expires_at"] or "",
                extra=reason or "Banned from panel",
            )
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/credentials/<int:cred_id>/reset-hwid", methods=["POST"])
@api_login_required
def reset_credential_hwid(cred_id):
    role = _platform_role()
    existing = db.get_auth_credential_by_id(cred_id)
    if existing and role != "superadmin" and "anti-crack" in str(existing.get("banned") or "").lower():
        return jsonify({"success": False, "message": "Cannot reset HWID on a Security Blacklisted account. Only the Main Owner can unban it."}), 403
    db.update_credential_hwid(cred_id, "none")
    return jsonify({"success": True, "message": "HWID reset to none"})


@platform_bp.route("/credentials/<int:cred_id>", methods=["DELETE"])
@api_login_required
def delete_credential(cred_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if db.delete_auth_credential(cred_id, owner_id, role):
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


@platform_bp.route("/credentials/bulk-delete", methods=["POST"])
@api_login_required
def bulk_delete_credentials():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    ids = body.get("ids") or []
    count = 0
    for cid in ids:
        try:
            if db.delete_auth_credential(int(cid), owner_id, role):
                count += 1
        except Exception:
            pass
    return jsonify({"success": True, "count": count, "message": f"{count} accounts deleted successfully"})


@platform_bp.route("/credentials/bulk-reset-hwid", methods=["POST"])
@api_login_required
def bulk_reset_credentials_hwid():
    body = request.json or {}
    ids = body.get("ids") or []
    count = 0
    for cid in ids:
        try:
            db.update_credential_hwid(int(cid), "none")
            count += 1
        except Exception:
            pass
    return jsonify({"success": True, "count": count, "message": f"HWID reset for {count} accounts"})


@platform_bp.route("/credentials/bulk-extend", methods=["POST"])
@api_login_required
def bulk_extend_credentials():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    ids = body.get("ids") or []
    days = int(body.get("days") or 30)
    count = 0
    for cid in ids:
        try:
            if db.extend_auth_credential(int(cid), owner_id, role, days):
                count += 1
        except Exception:
            pass
    return jsonify({"success": True, "count": count, "message": f"Extended {count} accounts by {days} days"})


@platform_bp.route("/keys/bulk-delete", methods=["POST"])
@api_login_required
def bulk_delete_keys():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    ids = body.get("ids") or []
    count = 0
    for kid in ids:
        try:
            if db.delete_license_key(int(kid), owner_id, role):
                count += 1
        except Exception:
            pass
    return jsonify({"success": True, "count": count, "message": f"{count} licenses deleted successfully"})


# ── License Keys ─────────────────────────────────────────────────────────────

@platform_bp.route("/keys", methods=["GET"])
@api_login_required
def list_keys():
    owner_id = _platform_user_id()
    role = _platform_role()
    app_id = request.args.get("application_id", type=int)
    if session.get("is_team_member"):
        app_id = session.get("assigned_app_id")
    keys = db.list_license_keys(owner_user_id=owner_id, role=role, application_id=app_id)
    for k in keys:
        assigned = str(k.get("assigned_to") or "")
        notes = str(k.get("notes") or "")
        is_blk = assigned.startswith("BLACKLISTED:") or ("anti-crack" in notes.lower())
        k["is_blacklisted"] = is_blk
        if is_blk and role != "superadmin":
            orig = assigned[len("BLACKLISTED:"):].strip() if assigned.startswith("BLACKLISTED:") else assigned
            k["assigned_to"] = (f"{orig} (Blacklisted)" if orig and orig.upper() != "CRACKER" else "BLACKLISTED")
            if "anti-crack" in notes.lower():
                k["notes"] = "Security Blacklist (Owner Protected)"
    return jsonify({"success": True, "data": keys, "license_keys": keys})


@platform_bp.route("/keys", methods=["POST"])
@api_login_required
def create_key():
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    app_id = int(body.get("application_id") or 0)
    if session.get("is_team_member"):
        app_id = int(session.get("assigned_app_id") or 0)
    if not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Access denied to this application"}), 403
    days = int(body.get("days") or 30)
    count = min(int(body.get("count") or 1), 100)

    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired"):
        return jsonify({"success": False, "message": "Subscription expired — renew your plan to generate license keys."}), 403
    if sub.get("max_keys", -1) != -1 and (sub.get("keys_used", 0) + count) > sub["max_keys"]:
        rem = max(0, sub["max_keys"] - sub.get("keys_used", 0))
        return jsonify({
            "success": False,
            "message": f"Plan limit reached: {sub['plan']} allows {sub['max_keys']} license keys ({rem} remaining). Upgrade for unlimited keys."
        }), 403
    key_type = (body.get("key_type") or "standard").strip()
    assigned_to = (body.get("assigned_to") or "").strip()
    notes = (body.get("notes") or "").strip()
    mask = (body.get("mask") or "").strip()
    uppercase = bool(body.get("uppercase", True))
    lowercase = bool(body.get("lowercase", False))

    created = []
    for _ in range(count):
        k = db.create_license_key(
            owner_user_id=owner_id,
            application_id=app_id,
            key_type=key_type,
            assigned_to=assigned_to,
            days=days,
            notes=notes,
            mask=mask,
            uppercase=uppercase,
            lowercase=lowercase,
        )
        created.append(k)

    return jsonify({"success": True, "data": created[0] if len(created) == 1 else created, "keys": created})


@platform_bp.route("/keys/<int:key_id>", methods=["DELETE"])
@api_login_required
def delete_key(key_id):
    db.delete_license_key(key_id)
    return jsonify({"success": True})


@platform_bp.route("/keys/<int:key_id>/extend", methods=["POST"])
@api_login_required
def extend_key(key_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    body = request.json or {}
    extra_days = int(body.get("days") or 0)
    if extra_days < 1:
        return jsonify({"success": False, "message": "days must be ≥ 1"}), 400
    if db.extend_license_key(key_id, owner_id, role, extra_days):
        return jsonify({"success": True, "message": f"Extended key by {extra_days} day(s)"})
    return jsonify({"success": False, "message": "Key not found"}), 404


# ── Webhooks ─────────────────────────────────────────────────────────────────

@platform_bp.route("/webhooks", methods=["GET"])
@api_login_required
def list_webhooks():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("webhooks_active")):
        return jsonify({
            "success": True,
            "webhooks_locked": True,
            "data": [],
            "message": "Webhooks & Logs require an active Seller Plan (₹399/30d or ₹1,500/1yr).",
        })
    app_id = request.args.get("application_id")
    try:
        aid = int(app_id) if app_id and str(app_id).isdigit() else None
    except (TypeError, ValueError):
        aid = None
    wh = db.list_webhooks(owner_id, role, aid)
    return jsonify({"success": True, "webhooks_locked": False, "data": wh or []})


@platform_bp.route("/webhooks", methods=["POST"])
@api_login_required
def create_webhook():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("webhooks_active")):
        return jsonify({
            "success": False,
            "webhooks_locked": True,
            "message": "Webhooks & Logs are not included in Free or Developer Plan. Upgrade to Seller Plan to unlock Webhooks.",
        }), 403
    body = request.json or {}
    url = (body.get("url") or "").strip()
    if not url or not security.is_safe_webhook_url(url):
        return jsonify({"success": False, "message": "Valid public webhook URL required (private/local addresses blocked)"}), 400

    try:
        application_id = int(body.get("application_id") or 0)
    except (TypeError, ValueError):
        application_id = 0
    if application_id:
        app = db.get_application(application_id)
        if not app:
            return jsonify({"success": False, "message": "Application not found"}), 404
        if role != "superadmin" and int(app.get("owner_user_id") or 0) != int(owner_id):
            return jsonify({"success": False, "message": "Forbidden"}), 403

    wid = db.create_webhook(
        owner_user_id=owner_id,
        application_id=application_id,
        url=url,
        events=(body.get("events") or "login,register").strip(),
        secret=(body.get("secret") or "").strip(),
    )
    return jsonify({"success": True, "id": wid})


@platform_bp.route("/webhooks/<int:wid>/test", methods=["POST"])
@api_login_required
def test_webhook(wid):
    wh = db.get_webhook(wid)
    if not wh:
        return jsonify({"success": False, "message": "Not found"}), 404
    if _platform_role() != "superadmin" and int(wh.get("owner_user_id") or 0) != int(_platform_user_id()):
        return jsonify({"success": False, "message": "Forbidden"}), 403
    app = db.get_application(int(wh.get("application_id") or 0)) if wh.get("application_id") else None
    ok = webhook_service.send_test(wid, app_name=(app or {}).get("name") or "Test Application")
    return jsonify({"success": bool(ok), "message": "Test log sent" if ok else "Delivery failed"})


@platform_bp.route("/webhooks/<int:wid>", methods=["DELETE"])
@api_login_required
def delete_webhook(wid):
    owner_id = _platform_user_id()
    role = _platform_role()
    if db.delete_webhook(wid, owner_id, role):
        return jsonify({"success": True})
    return jsonify({"success": False, "message": "Not found"}), 404


# ── SDK Generator ────────────────────────────────────────────────────────────

@platform_bp.route("/sdk/languages", methods=["GET"])
def sdk_languages():
    return jsonify({"success": True, "data": list_languages()})


@platform_bp.route("/sdk/download", methods=["GET"])
def download_sdk():
    lang = request.args.get("lang", "cpp").lower()
    app_id = request.args.get("app_id", "1")
    app_name = request.args.get("app_name", "MyApp")
    owner_id = request.args.get("owner_id", "OWNER_ID")
    api_key = request.args.get("api_key", "API_KEY")
    app_secret = request.args.get("app_secret", "")

    if lang not in ("python", "csharp", "java", "cpp", "lua", "powershell"):
        lang = "cpp"

    zip_bytes = generate_sdk(lang, api_key, str(app_id), app_name, str(owner_id), base_url=_public_base_url(), app_secret=app_secret)
    buf = io.BytesIO(zip_bytes)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"syndex-auth-{lang}.zip",
        mimetype="application/zip",
    )


@platform_bp.route("/sdk/all", methods=["GET"])
@platform_bp.route("/sdk/all/<app_ident>", methods=["GET"])
@platform_bp.route("/sdk/<app_ident>/all", methods=["GET"])
def download_all_sdks_bundle(app_ident="default"):
    app = None
    if app_ident not in ("default", "undefined", "null", ""):
        if str(app_ident).isdigit():
            app = db.get_application(int(app_ident))
        if not app:
            app = db.get_application_by_app_id(str(app_ident))
    if not app:
        u = _platform_user()
        if u:
            apps = db.list_applications(u["id"], u["role"])
            if apps:
                app = apps[0]
        if not app:
            all_apps = db.list_all_applications() if hasattr(db, "list_all_applications") else []
            if all_apps:
                app = all_apps[0]

    app_id_str = str(app["app_id"] if app and "app_id" in app and app["app_id"] else (app["id"] if app else "1"))
    app_name = app["name"] if app else "EliteApp"
    owner_id_str = "OWNER_ID"
    api_key = "API_KEY"

    if app and "owner_user_id" in app:
        pu = db.get_platform_user_by_id(app["owner_user_id"])
        if pu:
            owner_id_str = pu.get("owner_id", "OWNER_ID")
            api_key = owner_id_str

    app_secret = (app.get("secret") or "") if app else ""
    zip_bytes = generate_all_sdks(api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url(), app_secret=app_secret)
    buf = io.BytesIO(zip_bytes)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"ELITE_All_SDKs_{app_id_str}.zip",
        mimetype="application/zip",
    )


@platform_bp.route("/sdk/<lang>", methods=["GET"])
@platform_bp.route("/sdk/<app_ident>/<lang>", methods=["GET"])
def download_app_sdk(lang, app_ident="default"):
    lang = lang.lower()
    app = None
    if app_ident not in ("default", "undefined", "null", ""):
        if str(app_ident).isdigit():
            app = db.get_application(int(app_ident))
        if not app:
            app = db.get_application_by_app_id(str(app_ident))
    if not app:
        u = _platform_user()
        if u:
            apps = db.list_applications(u["id"], u["role"])
            if apps:
                app = apps[0]
        if not app:
            all_apps = db.list_all_applications() if hasattr(db, "list_all_applications") else []
            if all_apps:
                app = all_apps[0]

    app_id_str = str(app["app_id"] if app and "app_id" in app and app["app_id"] else (app["id"] if app else "1"))
    app_name = app["name"] if app else "SynDexApp"
    owner_id_str = "OWNER_ID"
    api_key = "API_KEY"

    if app and "owner_user_id" in app:
        pu = db.get_platform_user_by_id(app["owner_user_id"])
        if pu:
            owner_id_str = pu.get("owner_id", "OWNER_ID")
            api_key = owner_id_str

    if lang not in ("all", "python", "csharp", "java", "cpp", "lua", "powershell"):
        lang = "all"

    app_secret = (app.get("secret") or "") if app else ""
    zip_bytes = generate_sdk(lang, api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url(), app_secret=app_secret)
    buf = io.BytesIO(zip_bytes)
    dl_filename = f"ELITE_All_SDKs_{app_id_str}.zip" if lang == "all" else f"ELITE_{lang}_{app_id_str}.zip"
    return send_file(
        buf,
        as_attachment=True,
        download_name=dl_filename,
        mimetype="application/zip",
    )


@platform_bp.route("/sdk/file/<app_ident>/<lang>/<path:filename>", methods=["GET"])
def download_single_sdk_file(app_ident, lang, filename):
    lang = lang.lower()
    app = None
    if str(app_ident).isdigit():
        app = db.get_application(int(app_ident))
    if not app:
        app = db.get_application_by_app_id(str(app_ident))
    if not app:
        u = _platform_user()
        if u:
            apps = db.list_applications(u["id"], u["role"])
            if apps:
                app = apps[0]

    app_id_str = str(app["id"]) if app else "1"
    app_name = app["name"] if app else "SynDexApp"
    owner_id_str = "OWNER_ID"
    api_key = "API_KEY"

    if app:
        pu = db.get_platform_user_by_id(app["owner_user_id"])
        if pu:
            owner_id_str = pu.get("owner_id", "OWNER_ID")
            api_key = owner_id_str

    app_secret = (app.get("secret") or "") if app else ""
    file_content = get_sdk_file(lang, filename, api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url(), app_secret=app_secret)
    buf = io.BytesIO(file_content.encode("utf-8"))

    mime = "text/plain"
    if filename.endswith(".cs"):
        mime = "text/x-csharp"
    elif filename.endswith(".py"):
        mime = "text/x-python"
    elif filename.endswith(".java"):
        mime = "text/x-java-source"
    elif filename.endswith((".cpp", ".h")):
        mime = "text/x-c"
    elif filename.endswith(".lua"):
        mime = "text/x-lua"

    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype=mime,
    )


# ── Developer API Keys (Website Integration) ─────────────────────────────────

@platform_bp.route("/apikeys", methods=["GET"])
@api_login_required
def list_api_keys():
    owner_id = _platform_user_id()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired") or not sub.get("seller_api_active"):
        return jsonify({
            "success": True,
            "seller_api_locked": True,
            "data": [],
            "api_keys": [],
            "subscription": sub,
            "message": "Seller API requires an active Premium or Seller plan."
        })
    keys = db.list_developer_api_keys(owner_id)
    return jsonify({"success": True, "seller_api_locked": False, "data": keys, "api_keys": keys, "subscription": sub})


@platform_bp.route("/apikeys", methods=["POST"])
@api_login_required
def create_api_key():
    owner_id = _platform_user_id()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if sub.get("is_expired") or not sub.get("seller_api_active"):
        return jsonify({
            "success": False,
            "seller_api_locked": True,
            "message": "Seller API access requires an active Premium or Seller plan. Open a Buy Plan ticket to unlock."
        }), 403
    body = request.json or {}
    app_id = body.get("application_id")
    name = (body.get("name") or "Website Integration").strip()

    if not app_id:
        apps = db.list_applications(owner_id, _platform_role())
        if apps:
            app_id = apps[0]["id"]
        else:
            return jsonify({"success": False, "message": "Create an application first before generating API key"}), 400

    key_record = db.create_developer_api_key(owner_id, int(app_id), name)
    return jsonify({"success": True, "data": key_record, "key": key_record["key_value"], "message": "API key generated"})


@platform_bp.route("/apikeys/<int:key_id>", methods=["DELETE"])
@api_login_required
def delete_api_key(key_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    db.delete_developer_api_key(key_id, owner_id, role)
    return jsonify({"success": True, "message": "API key deleted"})



# ── Application Team Members ─────────────────────────────────────────────────

@platform_bp.route("/applications/<int:app_id>/team", methods=["GET"])
@api_login_required
def list_app_team(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member") and session.get("assigned_app_id") != app_id:
        return jsonify({"success": False, "message": "Access denied"}), 403
    app_obj = db.get_application(app_id)
    if not app_obj:
        return jsonify({"success": False, "message": "Application not found"}), 404
    if role != "superadmin" and not session.get("is_team_member") and app_obj["owner_user_id"] != owner_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    members = db.list_app_team_members(app_id)
    return jsonify({"success": True, "data": members})


@platform_bp.route("/applications/<int:app_id>/team", methods=["POST"])
@api_login_required
def add_app_team(app_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Only app owners can manage team access"}), 403
    app_obj = db.get_application(app_id)
    if not app_obj:
        return jsonify({"success": False, "message": "Application not found"}), 404
    if role != "superadmin" and app_obj["owner_user_id"] != owner_id:
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    body = request.json or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    role_title = (body.get("role_title") or "Developer").strip()
    permissions = (body.get("permissions") or "users,keys,docs").strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required"}), 400

    if db.get_platform_user_by_username(username):
        return jsonify({"success": False, "message": f"Username '{username}' is already taken by a platform account"}), 409

    if db.get_team_member_by_username(username):
        return jsonify({"success": False, "message": f"Username '{username}' is already used by another team member"}), 409

    try:
        from werkzeug.security import generate_password_hash
        member = db.create_app_team_member(
            application_id=app_id,
            owner_user_id=app_obj["owner_user_id"],
            username=username,
            password_hash=generate_password_hash(password),
            role_title=role_title,
            permissions=permissions
        )
        return jsonify({"success": True, "data": member, "message": "Team member added successfully"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@platform_bp.route("/applications/<int:app_id>/team/<int:member_id>", methods=["PUT"])
@api_login_required
def update_app_team(app_id, member_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Only app owners can update team members"}), 403
    app_obj = db.get_application(app_id)
    if not app_obj or (role != "superadmin" and app_obj["owner_user_id"] != owner_id):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    body = request.json or {}
    password = body.get("password")
    role_title = body.get("role_title")
    permissions = body.get("permissions")

    from werkzeug.security import generate_password_hash
    password_hash = generate_password_hash(password) if password else None
    ok = db.update_app_team_member(
        member_id,
        password_hash=password_hash,
        role_title=role_title,
        permissions=permissions
    )
    if ok:
        return jsonify({"success": True, "message": "Team member updated successfully"})
    return jsonify({"success": False, "message": "Member not found"}), 404


@platform_bp.route("/applications/<int:app_id>/team/<int:member_id>", methods=["DELETE"])
@api_login_required
def delete_app_team(app_id, member_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Only app owners can delete team members"}), 403
    app_obj = db.get_application(app_id)
    if not app_obj or (role != "superadmin" and app_obj["owner_user_id"] != owner_id):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    db.delete_app_team_member(member_id)
    return jsonify({"success": True, "message": "Team member deleted"})


# ── Global Platform Team Access Routes ────────────────────────────────────────

@platform_bp.route("/team", methods=["GET"])
@api_login_required
def list_global_team():
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("team_management_active")):
        return jsonify({
            "success": True,
            "team_locked": True,
            "data": [],
            "message": "Team Management is not included in Free Trial. Upgrade to Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
        })

    members = db.list_owner_team_members(owner_id, role)
    # Enrich with application info
    all_apps = {a["id"]: a for a in db.list_applications(owner_id, "superadmin")}
    for m in members:
        app_ids_str = (m.get("assigned_app_ids") or str(m.get("application_id") or "")).strip()
        if app_ids_str == "all" or not app_ids_str:
            m["assigned_apps"] = [{"id": 0, "name": "All Applications"}]
            m["assigned_app_ids"] = "all"
        else:
            resolved = []
            for part in app_ids_str.split(","):
                if part.strip().isdigit() and int(part.strip()) in all_apps:
                    resolved.append({"id": int(part.strip()), "name": all_apps[int(part.strip())]["name"]})
            m["assigned_apps"] = resolved
            m["assigned_app_ids"] = app_ids_str

    return jsonify({"success": True, "team_locked": False, "data": members})


@platform_bp.route("/team", methods=["POST"])
@api_login_required
def create_global_team_member():
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Only platform owners can manage team access"}), 403
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("team_management_active")):
        return jsonify({
            "success": False,
            "team_locked": True,
            "message": "Team Management requires Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
        }), 403

    body = request.json or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    role_title = (body.get("role_title") or "Developer").strip()
    permissions = (body.get("permissions") or "users,keys,docs").strip()
    assigned_app_ids = (body.get("assigned_app_ids") or "all").strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required"}), 400

    if db.get_platform_user_by_username(username):
        return jsonify({"success": False, "message": f"Username '{username}' is already taken by a platform account"}), 409

    if db.get_team_member_by_username(username):
        return jsonify({"success": False, "message": f"Username '{username}' is already used by another team member"}), 409

    from werkzeug.security import generate_password_hash
    # Pick a default application_id if specific ID exists, else 0
    first_app_id = 0
    if assigned_app_ids != "all":
        parts = [int(x.strip()) for x in assigned_app_ids.split(",") if x.strip().isdigit()]
        if parts:
            first_app_id = parts[0]

    member = db.create_team_member(
        owner_user_id=owner_id,
        username=username,
        password_hash=generate_password_hash(password),
        role_title=role_title,
        permissions=permissions,
        assigned_app_ids=assigned_app_ids,
        application_id=first_app_id
    )
    return jsonify({"success": True, "data": member, "message": "Team member created successfully"})


@platform_bp.route("/team/<int:member_id>", methods=["PUT"])
@api_login_required
def update_global_team_member(member_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    target = db.get_team_member_by_id(member_id)
    if not target or (role != "superadmin" and target["owner_user_id"] != owner_id):
        return jsonify({"success": False, "message": "Team member not found"}), 404

    body = request.json or {}
    role_title = body.get("role_title")
    permissions = body.get("permissions")
    assigned_app_ids = body.get("assigned_app_ids")
    password = body.get("password")

    from werkzeug.security import generate_password_hash
    password_hash = generate_password_hash(password) if password else None

    ok = db.update_team_member(
        member_id,
        password_hash=password_hash,
        role_title=role_title,
        permissions=permissions,
        assigned_app_ids=assigned_app_ids
    )
    if ok:
        return jsonify({"success": True, "message": "Team member updated successfully"})
    return jsonify({"success": False, "message": "Update failed"}), 400


@platform_bp.route("/team/<int:member_id>", methods=["DELETE"])
@api_login_required
def delete_global_team_member(member_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Unauthorized"}), 403

    target = db.get_team_member_by_id(member_id)
    if not target or (role != "superadmin" and target["owner_user_id"] != owner_id):
        return jsonify({"success": False, "message": "Team member not found"}), 404

    db.delete_team_member(member_id)
    return jsonify({"success": True, "message": "Team member deleted"})


# ── Subscription Plans & Billing / Ticket Chat System ────────────────────────

@platform_bp.route("/plans", methods=["GET"])
@api_login_required
def get_plans_and_subscription():
    owner_id = _platform_user_id()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    return jsonify({
        "success": True,
        "plans": list(db.PLAN_CATALOG.values()),
        "subscription": sub,
    })


@platform_bp.route("/tickets", methods=["GET"])
@api_login_required
def list_support_tickets():
    owner_id = _platform_user_id()
    role = _platform_role()
    tickets = db.list_tickets(owner_id, role)
    open_count = sum(1 for t in tickets if t.get("status") == "open")
    return jsonify({"success": True, "data": tickets, "open_count": open_count})


_MAX_TICKET_ATTACHMENT_CHARS = 3_800_000  # ~2.7 MB binary base64 data URI cap for Render Free Tier stability


def _validate_ticket_attachment(body: dict) -> tuple[str, str, str, str | None]:
    att_data = (body.get("attachment_data") or "").strip()
    if not att_data:
        return "", "", "", None
    if len(att_data) > _MAX_TICKET_ATTACHMENT_CHARS:
        return "", "", "", "Attachment too large (max 2.5 MB). Compress image or shorten voice note."
    if not att_data.startswith("data:") or ";base64," not in att_data[:80]:
        return "", "", "", "Invalid attachment encoding."
    mime = att_data[5:att_data.index(";")].lower()
    att_type = (body.get("attachment_type") or "").strip().lower()
    if mime.startswith("image/"):
        att_type = "image"
    elif mime.startswith("audio/"):
        att_type = "audio"
    else:
        att_type = "file"
    att_name = (body.get("attachment_name") or "").strip()[:120]
    if not att_name:
        att_name = "voice-note.webm" if att_type == "audio" else ("attachment.png" if att_type == "image" else "attachment.bin")
    return att_type, att_name, att_data, None


@platform_bp.route("/tickets", methods=["POST"])
@api_login_required
def create_support_ticket():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401

    is_owner = (user.get("role") or "").strip().lower() == "superadmin"
    if not is_owner:
        existing = db.get_active_ticket_for_user(user["id"])
        if existing:
            if security.record_spam_tap_and_should_kick(user["id"], security.client_ip(), "create_ticket", kick_after=6, window_sec=15):
                session.clear()
                return jsonify({
                    "success": False,
                    "force_logout": True,
                    "redirect": "/login?kicked=spam",
                    "message": "Too many rapid ticket attempts! Signed out for security.",
                }), 429
            return jsonify({
                "success": False,
                "ticket_limit_reached": True,
                "existing_ticket_id": existing["id"],
                "message": f"You already have an active ticket ({existing['ticket_number']}). Only 1 active ticket per user is allowed.",
            }), 409

    body = request.json or {}
    ticket_type = "support" if (body.get("ticket_type") or "purchase").strip().lower() == "support" else "purchase"
    requested_plan = (body.get("requested_plan") or "").strip()
    requested_days = int(body.get("requested_days") or 30)
    payment_method = (body.get("payment_method") or "").strip()
    payment_reference = (body.get("payment_reference") or "").strip()
    subject = (body.get("subject") or "").strip()
    message = (body.get("message") or "").strip()

    att_type, att_name, att_data, att_err = _validate_ticket_attachment(body)
    if att_err:
        return jsonify({"success": False, "message": att_err}), 400

    if not subject:
        if ticket_type == "support":
            subject = "Free Tier Support Request"
        elif requested_plan:
            dur_lbl = "Lifetime" if requested_days <= 0 else f"{requested_days} Days"
            subject = f"Buy Plan: {requested_plan} ({dur_lbl})"
        else:
            subject = "Plan Purchase Request"

    if not message and not att_data:
        if ticket_type == "support":
            message = "Need assistance with my ELITE AUTH account."
        else:
            parts = [f"Plan: {requested_plan or 'Premium'}"]
            parts.append(f"Duration: {'Lifetime' if requested_days <= 0 else str(requested_days) + ' Days'}")
            if payment_method:
                parts.append(f"Payment Method: {payment_method}")
            if payment_reference:
                parts.append(f"Payment Ref / Txn ID: {payment_reference}")
            message = " | ".join(parts)

    try:
        t = db.create_ticket(
            user_id=user["id"],
            username=user["username"],
            subject=subject,
            message=message,
            ticket_type=ticket_type,
            requested_plan="" if ticket_type == "support" else requested_plan,
            requested_days=0 if ticket_type == "support" else requested_days,
            payment_method="" if ticket_type == "support" else payment_method,
            payment_reference="" if ticket_type == "support" else payment_reference,
            attachment_type=att_type,
            attachment_name=att_name,
            attachment_data=att_data,
            enforce_single=not is_owner,
        )
    except ValueError as ve:
        s_ve = str(ve)
        if s_ve.startswith("ACTIVE_TICKET_EXISTS:"):
            parts = s_ve.split(":", 2)
            ex_id = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
            ex_num = parts[2] if len(parts) > 2 else "your ticket"
            return jsonify({
                "success": False,
                "ticket_limit_reached": True,
                "existing_ticket_id": ex_id,
                "message": f"You already have an active ticket ({ex_num}). Only 1 active ticket per user is allowed.",
            }), 409
        raise
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "data": t, "message": f"{t['ticket_number']} created!"}), 201


@platform_bp.route("/tickets/<int:ticket_id>", methods=["GET"])
@api_login_required
def get_support_ticket_detail(ticket_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    t = db.get_ticket(ticket_id)
    if not t:
        return jsonify({"success": False, "message": "Ticket not found"}), 404
    if role != "superadmin":
        if int(t["user_id"]) != int(owner_id):
            return jsonify({"success": False, "message": "Access denied"}), 403
        if (t.get("status") or "").lower() == "closed":
            return jsonify({"success": False, "message": "Ticket closed by Owner"}), 404
    return jsonify({"success": True, "data": t})


@platform_bp.route("/tickets/<int:ticket_id>/messages", methods=["POST"])
@api_login_required
def post_ticket_message(ticket_id):
    user = _platform_user()
    role = _platform_role()
    t = db.get_ticket(ticket_id)
    if not t:
        return jsonify({"success": False, "message": "Ticket not found"}), 404
    if role != "superadmin" and int(t["user_id"]) != int(user["id"]):
        return jsonify({"success": False, "message": "Access denied"}), 403
    if t.get("status") == "closed" and role != "superadmin":
        return jsonify({"success": False, "message": "This ticket is closed and archived in Ticket History."}), 400

    body = request.json or {}
    text = (body.get("message") or "").strip()
    att_type, att_name, att_data, att_err = _validate_ticket_attachment(body)
    if att_err:
        return jsonify({"success": False, "message": att_err}), 400
    if not text and not att_data:
        return jsonify({"success": False, "message": "Enter a message, attach a file/image, or send a voice note"}), 400

    msg = db.add_ticket_message(
        ticket_id,
        sender_user_id=user["id"],
        sender_username=user.get("display_name") or user["username"],
        sender_role="owner" if role == "superadmin" else "user",
        message=text,
        attachment_type=att_type,
        attachment_name=att_name,
        attachment_data=att_data,
    )
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "data": msg})


@platform_bp.route("/tickets/<int:ticket_id>/approve", methods=["POST"])
@api_login_required
def approve_ticket_plan(ticket_id):
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Owner access required"}), 403
    admin = _platform_user()
    t = db.get_ticket(ticket_id)
    if not t:
        return jsonify({"success": False, "message": "Ticket not found"}), 404

    body = request.json or {}
    plan = (body.get("plan") or t.get("requested_plan") or "Developer").strip()
    plan_days = int(body.get("plan_days") if body.get("plan_days") is not None else (t.get("requested_days") or 30))
    seller_api_enabled = body.get("seller_api_enabled")
    if seller_api_enabled is None:
        seller_api_enabled = db._plan_key(plan) == "seller"
    else:
        seller_api_enabled = str(seller_api_enabled).lower() in ("1", "true", "yes", "on")
    seller_api_days = int(body.get("seller_api_days") if body.get("seller_api_days") not in (None, "") else plan_days)

    sub = db.activate_user_plan(
        int(t["user_id"]),
        plan=plan,
        plan_days=plan_days,
        seller_api_enabled=seller_api_enabled,
        seller_api_days=seller_api_days,
    )
    db.update_ticket_status(ticket_id, "approved")
    dur_lbl = "Lifetime" if plan_days <= 0 else f"{plan_days} Days"
    s_lbl = "Enabled" if seller_api_enabled else "Disabled"
    db.add_ticket_message(
        ticket_id,
        sender_user_id=admin["id"],
        sender_username="ELITE SYSTEM",
        sender_role="system",
        message=f"Plan Approved & Activated: {sub['plan']} ({dur_lbl}) | Seller API: {s_lbl}. All apps have been unpaused.",
    )
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "subscription": sub, "ticket": db.get_ticket(ticket_id), "message": "Plan activated and ticket approved!"})


@platform_bp.route("/tickets/<int:ticket_id>/status", methods=["POST", "PUT"])
@api_login_required
def set_ticket_status(ticket_id):
    user = _platform_user()
    role = _platform_role()
    if role != "superadmin":
        return jsonify({"success": False, "message": "Only the Owner can close or update ticket status."}), 403
    t = db.get_ticket(ticket_id)
    if not t:
        return jsonify({"success": False, "message": "Ticket not found"}), 404
    body = request.json or {}
    status = (body.get("status") or "").strip().lower()
    if not db.update_ticket_status(ticket_id, status):
        return jsonify({"success": False, "message": "Invalid status"}), 400
    if status == "closed":
        db.add_ticket_message(
            ticket_id,
            sender_user_id=user["id"],
            sender_username="ELITE SYSTEM",
            sender_role="system",
            message="Ticket closed by Owner — transcript archived in Ticket History.",
        )
    elif status == "open":
        db.add_ticket_message(
            ticket_id,
            sender_user_id=user["id"],
            sender_username="ELITE SYSTEM",
            sender_role="system",
            message="Ticket reopened by Owner.",
        )
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "ticket": db.get_ticket(ticket_id)})


@platform_bp.route("/tickets/<int:ticket_id>", methods=["DELETE"])
@api_login_required
def delete_support_ticket(ticket_id):
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Only the Owner can delete tickets."}), 403
    if not db.delete_ticket(ticket_id):
        return jsonify({"success": False, "message": "Ticket not found"}), 404
    db.vacuum_database()
    try:
        import threading
        from services import mongo_persistence
        threading.Thread(target=mongo_persistence.purge_and_compact_all_clusters, daemon=True, name="mongo-ticket-purge").start()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Ticket permanently deleted & MongoDB storage cleanup started!"})


@platform_bp.route("/tickets/clear-history", methods=["POST"])
@api_login_required
def clear_ticket_history():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Only the Owner can view or clear ticket history."}), 403
    body = request.get_json(silent=True) or {}
    ticket_ids = body.get("ticket_ids")
    include_open = bool(body.get("include_open"))
    if ticket_ids is not None and not isinstance(ticket_ids, list):
        return jsonify({"success": False, "message": "ticket_ids must be a list"}), 400
    removed = db.clear_all_tickets() if include_open else db.clear_closed_tickets(ticket_ids=ticket_ids)
    size_bytes = db.vacuum_database()
    mongo_res = {}
    try:
        import threading
        from services import mongo_persistence
        holder = {}
        def _run_purge():
            holder["res"] = mongo_persistence.purge_and_compact_all_clusters()
        t = threading.Thread(target=_run_purge, daemon=True, name="mongo-history-purge")
        t.start()
        t.join(timeout=2.8)
        mongo_res = holder.get("res") or {}
    except Exception:
        pass
    kb = round(size_bytes / 1024.0, 1) if size_bytes else 0
    if mongo_res.get("ok"):
        msg = f"Cleared {removed} ticket(s) & purged old snapshots across {mongo_res.get('clusters_synced', 0)}/{mongo_res.get('uri_count', 0)} MongoDB clusters (DB: {kb} KB)!"
    else:
        msg = f"Cleared {removed} ticket(s) & compacted DB to {kb} KB (MongoDB cleanup running across all clusters)!"
    return jsonify({"success": True, "removed": removed, "db_kb": kb, "mongo": mongo_res, "message": msg})


# ── App Variables Management (Developer Plan & Seller Plan) ──────────────────

@platform_bp.route("/variables", methods=["GET"])
@api_login_required
def list_variables_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("variables_active")):
        return jsonify({
            "success": True,
            "variables_locked": True,
            "data": [],
            "message": "Variables Management requires Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
        })
    app_id = request.args.get("application_id", type=int)
    return jsonify({"success": True, "variables_locked": False, "data": db.list_app_variables(owner_id, role, app_id)})


@platform_bp.route("/variables", methods=["POST"])
@api_login_required
def create_variable_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("variables_active")):
        return jsonify({"success": False, "variables_locked": True, "message": "Variables Management requires Developer or Seller Plan."}), 403
    body = request.json or {}
    var_name = (body.get("var_name") or body.get("name") or "").strip()
    var_value = str(body.get("var_value") if body.get("var_value") is not None else (body.get("value") or ""))
    app_id = int(body.get("application_id") or 0)
    authed_only = 1 if str(body.get("authed_only", "1")).lower() in ("1", "true", "yes", "on") else 0
    if not var_name:
        return jsonify({"success": False, "message": "Variable name is required"}), 400
    if app_id and not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Access denied to application"}), 403
    row = db.create_app_variable(owner_user_id=owner_id, application_id=app_id, var_name=var_name, var_value=var_value, authed_only=authed_only)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "data": row, "message": f"Variable '{var_name}' saved!"})


@platform_bp.route("/variables/<int:var_id>", methods=["DELETE"])
@api_login_required
def delete_variable_api(var_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    if db.delete_app_variable(var_id, owner_id, role):
        return jsonify({"success": True, "message": "Variable deleted"})
    return jsonify({"success": False, "message": "Variable not found"}), 404


# ── Blacklists & Whitelists (Developer Plan & Seller Plan) ───────────────────

@platform_bp.route("/security-rules", methods=["GET"])
@api_login_required
def list_security_rules_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("blacklists_active")):
        return jsonify({
            "success": True,
            "rules_locked": True,
            "data": [],
            "message": "Blacklists & Whitelists require Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
        })
    app_id = request.args.get("application_id", type=int)
    rules = db.list_access_rules(owner_id, role, app_id)
    for r in rules:
        rsn = str(r.get("reason") or "")
        is_sys = "anti-crack" in rsn.lower()
        r["is_system_protected"] = is_sys
        if is_sys and role != "superadmin":
            r["reason"] = "Security Blacklist (Owner Protected)"
    return jsonify({"success": True, "rules_locked": False, "data": rules})


@platform_bp.route("/security-rules", methods=["POST"])
@api_login_required
def create_security_rule_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("blacklists_active")):
        return jsonify({"success": False, "rules_locked": True, "message": "Blacklists & Whitelists require Developer or Seller Plan."}), 403
    body = request.json or {}
    rule_mode = (body.get("rule_mode") or "blacklist").strip().lower()
    target_type = (body.get("target_type") or "hwid").strip().lower()
    target_value = (body.get("target_value") or "").strip()
    reason = (body.get("reason") or "").strip()
    app_id = int(body.get("application_id") or 0)
    if not target_value:
        return jsonify({"success": False, "message": "Target IP, HWID, or Username is required"}), 400
    if app_id and not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Access denied to application"}), 403
    row = db.create_access_rule(
        owner_user_id=owner_id, application_id=app_id,
        rule_mode=rule_mode, target_type=target_type, target_value=target_value, reason=reason,
    )
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "data": row, "message": f"{rule_mode.title()} rule added!"})


@platform_bp.route("/security-rules/<int:rule_id>", methods=["DELETE"])
@api_login_required
def delete_security_rule_api(rule_id):
    owner_id = _platform_user_id()
    role = _platform_role()
    existing = db.get_access_rule_by_id(rule_id)
    if existing and role != "superadmin" and "anti-crack" in str(existing.get("reason") or "").lower():
        return jsonify({"success": False, "message": "System Security blacklist rules can only be removed by the Main Owner."}), 403
    if db.delete_access_rule(rule_id, owner_id, role):
        return jsonify({"success": True, "message": "Rule removed"})
    return jsonify({"success": False, "message": "Rule not found"}), 404


# ── Telegram Bot Integration (Seller Plan & Owner Only) ──────────────────────

@platform_bp.route("/telegram-bot", methods=["GET"])
@api_login_required
def get_telegram_bot_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("telegram_bot_active")):
        return jsonify({
            "success": True,
            "telegram_locked": True,
            "config": None,
            "message": "Telegram Bot access is exclusively included in the Seller Plan (₹399/30d or ₹1,500/1yr).",
        })
    conf = db.get_telegram_bot_config(owner_id)
    has_token = bool(conf.get("bot_token"))
    return jsonify({
        "success": True,
        "telegram_locked": False,
        "config": {
            "has_token": has_token,
            "bot_token": "••••••••••••••••••••••••" if has_token else "",
            "chat_id": conf.get("chat_id") or "",
            "is_enabled": int(conf.get("is_enabled") or 0),
            "notify_login": int(conf.get("notify_login", 1)),
            "notify_register": int(conf.get("notify_register", 1)),
            "notify_ban": int(conf.get("notify_ban", 1)),
        },
    })


@platform_bp.route("/telegram-bot", methods=["POST"])
@api_login_required
def save_telegram_bot_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("telegram_bot_active")):
        return jsonify({"success": False, "telegram_locked": True, "message": "Telegram Bot requires an active Seller Plan."}), 403
    body = request.json or {}
    raw_tok = (body.get("bot_token") or "").strip()
    tok = "" if "•••" in raw_tok else raw_tok
    chat_id = (body.get("chat_id") or "").strip()
    conf = db.save_telegram_bot_config(
        owner_id,
        bot_token=tok,
        chat_id=chat_id,
        is_enabled=1 if body.get("is_enabled") else 0,
        notify_login=1 if body.get("notify_login", True) else 0,
        notify_register=1 if body.get("notify_register", True) else 0,
        notify_ban=1 if body.get("notify_ban", True) else 0,
    )
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Telegram Bot configuration saved!", "has_token": bool(conf.get("bot_token"))})


@platform_bp.route("/telegram-bot/test", methods=["POST"])
@api_login_required
def test_telegram_bot_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    sub = db.evaluate_user_subscription(owner_id, auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("telegram_bot_active")):
        return jsonify({"success": False, "message": "Telegram Bot requires an active Seller Plan."}), 403
    conf = db.get_telegram_bot_config(owner_id)
    tok = (conf.get("bot_token") or "").strip()
    chat_id = (conf.get("chat_id") or "").strip()
    if not tok or not chat_id:
        return jsonify({"success": False, "message": "Save both Bot Token and Chat ID first."}), 400
    try:
        import requests as _req
        r = _req.post(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            json={"chat_id": chat_id, "text": "✅ ELITE AUTH Telegram Bot connected successfully!"},
            timeout=10,
        )
        j = r.json()
        if r.status_code == 200 and j.get("ok"):
            return jsonify({"success": True, "message": "Test message sent to Telegram!"})
        return jsonify({"success": False, "message": j.get("description") or f"Telegram API error ({r.status_code})"}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 502


# ── Anti-Crack Shield Config, Unban & Threat Logs (OWNER ONLY) ──────────────

@platform_bp.route("/anti-crack", methods=["GET"])
@api_login_required
def get_anti_crack_overview():
    from services import anti_crack
    owner_id = _platform_user_id()
    role = _platform_role()
    if role != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    apps = db.list_applications(owner_id, role)
    app_configs = []
    for a in apps:
        cfg = anti_crack.get_app_anti_crack_config(a)
        app_configs.append({
            "id": a["id"],
            "name": a["name"],
            "app_id": a.get("app_id", ""),
            "owner_username": a.get("owner_username") or "Owner",
            "anti_crack_enabled": cfg["enabled"],
            "anti_crack_auto_ban": cfg["auto_ban"],
            "anti_crack_custom_tools": cfg["custom_tools"],
            "total_signatures": len(cfg["signatures"]),
        })
    logs = db.list_anti_crack_logs(owner_id, role, limit=200)
    return jsonify({
        "success": True,
        "apps": app_configs,
        "global_custom_tools": db.get_setting("global_anti_crack_custom_tools", ""),
        "categories": anti_crack.DEFAULT_SIGNATURE_CATEGORIES,
        "total_default_signatures": len(anti_crack.DEFAULT_CRACKER_SIGNATURES),
        "logs": logs,
    })


@platform_bp.route("/anti-crack/global-tools", methods=["POST"])
@api_login_required
def save_global_anti_crack_tools():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    body = request.json or {}
    custom_tools = (body.get("global_custom_tools") or "").strip()
    db.set_setting("global_anti_crack_custom_tools", custom_tools)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Global custom cracker signatures updated for ALL applications!"})


@platform_bp.route("/anti-crack/config", methods=["POST"])
@api_login_required
def save_anti_crack_config():
    owner_id = _platform_user_id()
    role = _platform_role()
    if role != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    body = request.json or {}
    app_id = int(body.get("application_id") or 0)
    if not app_id or not db.user_has_app_access(owner_id, role, app_id):
        return jsonify({"success": False, "message": "Invalid application or access denied"}), 403
    enabled = 1 if body.get("anti_crack_enabled", True) else 0
    auto_ban = 1 if body.get("anti_crack_auto_ban", True) else 0
    custom_tools = (body.get("anti_crack_custom_tools") or "").strip()
    db.update_app_anti_crack(app_id, enabled=enabled, auto_ban=auto_ban, custom_tools=custom_tools)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Anti-Crack Shield settings saved!"})


@platform_bp.route("/anti-crack/unban", methods=["POST"])
@api_login_required
def unban_anti_crack_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Only the Main Owner can unban Anti-Crack blacklisted PCs and keys."}), 403
    body = request.json or {}
    log_id = int(body.get("log_id") or 0)
    if not log_id:
        return jsonify({"success": False, "message": "log_id is required"}), 400
    res = db.unban_anti_crack_entry(log_id)
    if not res.get("ok"):
        return jsonify({"success": False, "message": res.get("message") or "Record not found"}), 404
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, **res})


@platform_bp.route("/anti-crack/logs/clear", methods=["POST"])
@api_login_required
def clear_anti_crack_logs_api():
    owner_id = _platform_user_id()
    role = _platform_role()
    if role != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    removed = db.clear_anti_crack_logs(owner_id, role)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "removed": removed, "message": f"Cleared {removed} anti-crack log(s)."})


# ── Owner-Only Platform Controls: Dual Maintenance, SDK Version Policy, & Global Crack Notice ──

@platform_bp.route("/maintenance-status", methods=["GET"])
@api_login_required
def get_maintenance_status_api():
    pol = db.get_owner_control_state()
    return jsonify({
        "success": True,
        "maintenance_mode": pol["maintenance_mode"],
        "maintenance_reason": pol["maintenance_reason"],
        "maintenance_eta": pol["maintenance_eta"],
        "min_sdk_version": pol["min_sdk_version"],
        "latest_sdk_version": pol["latest_sdk_version"],
    })


@platform_bp.route("/owner-controls", methods=["GET"])
@api_login_required
def get_owner_controls_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    pol = db.get_owner_control_state()
    raw_wh = pol.get("global_crack_webhook_url") or ""
    masked_wh = (raw_wh[:34] + "••••••") if len(raw_wh) > 36 else ("••••••" if raw_wh else "")
    return jsonify({
        "success": True,
        "policy": {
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
        },
    })


@platform_bp.route("/owner-controls/maintenance", methods=["POST"])
@api_login_required
def save_owner_maintenance_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Only Main Owner can control maintenance mode."}), 403
    body = request.json or {}
    mode = (body.get("maintenance_mode") or "off").strip().lower()
    if mode not in ("off", "website_only", "full_shutdown"):
        return jsonify({"success": False, "message": "Invalid maintenance mode"}), 400
    reason = (body.get("maintenance_reason") or "Platform upgrade & security maintenance in progress.").strip()[:500]
    eta = (body.get("maintenance_eta") or "").strip()[:100]
    db.set_setting("maintenance_mode", mode)
    db.set_setting("maintenance_reason", reason)
    db.set_setting("maintenance_eta", eta)
    try:
        from services import mongo_persistence
        mongo_persistence.set_runtime_config({
            "maintenance_mode": mode,
            "maintenance_reason": reason,
            "maintenance_eta": eta,
        })
        mongo_persistence.sync_now()
    except Exception:
        pass
    label = {
        "off": "Maintenance Mode disabled — Website & APIs LIVE.",
        "website_only": "Website Maintenance ON (Customer Apps & Backend APIs keep running!).",
        "full_shutdown": "FULL System Maintenance ON (Website + Backend APIs STOPPED).",
    }[mode]
    return jsonify({"success": True, "message": label, "maintenance_mode": mode})


@platform_bp.route("/owner-controls/sdk-policy", methods=["POST"])
@api_login_required
def save_owner_sdk_policy_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    body = request.json or {}
    min_ver = (body.get("min_sdk_version") or "6.0.0").strip().lstrip("vV")[:20]
    latest_ver = (body.get("latest_sdk_version") or "6.0.0").strip().lstrip("vV")[:20]
    notice = (body.get("sdk_update_notice") or "").strip()[:500]
    github_url = (body.get("sdk_github_url") or "https://github.com/EliteAuth").strip()[:300]
    strict_int = "1" if body.get("sdk_strict_integrity", True) else "0"
    db.set_setting("min_sdk_version", min_ver)
    db.set_setting("latest_sdk_version", latest_ver)
    db.set_setting("sdk_update_notice", notice)
    db.set_setting("sdk_github_url", github_url)
    db.set_setting("sdk_strict_integrity", strict_int)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": f"SDK Policy updated (Min Required: v{min_ver}, Latest: v{latest_ver})."})


@platform_bp.route("/owner-controls/crack-notice", methods=["POST"])
@api_login_required
def save_owner_crack_notice_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Only Main Owner can configure global crack notices."}), 403
    body = request.json or {}
    title = (body.get("global_crack_alert_title") or "ELITE SHIELD INTRUSION DETECTED").strip()[:120]
    notice = (body.get("global_crack_client_notice") or "").strip()[:600]
    wh_url = (body.get("global_crack_webhook_url") or "").strip()
    db.set_setting("global_crack_alert_title", title)
    db.set_setting("global_crack_client_notice", notice)
    if wh_url and "•••" not in wh_url:
        if not security.is_safe_webhook_url(wh_url):
            return jsonify({"success": False, "message": "Invalid or unsafe webhook URL."}), 400
        db.set_setting("global_crack_webhook_url", wh_url)
    elif body.get("clear_global_webhook"):
        db.set_setting("global_crack_webhook_url", "")
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Global Owner Crack Notice & Alert Settings saved for ALL applications!"})


@platform_bp.route("/owner-controls/oauth", methods=["POST"])
@api_login_required
def save_owner_oauth_api():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Access denied: Owner privileges required."}), 403
    body = request.json or {}
    g_uri = (body.get("google_redirect_uri") or "").strip()[:300]
    if g_uri and not (g_uri.startswith("https://") or g_uri.startswith("http://localhost") or g_uri.startswith("http://127.0.0.1")):
        return jsonify({"success": False, "message": "Redirect URI must start with https:// (or http://localhost)."}), 400
    db.set_setting("google_redirect_uri", g_uri)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Google OAuth Redirect URI saved."})


# ── Optional Two-Factor Authentication (TOTP 2FA for Web & PC Authenticators) ──

def _totp_setup_serializer():
    import config as cfg
    from itsdangerous import URLSafeTimedSerializer
    return URLSafeTimedSerializer(cfg.SECRET_KEY, salt="elite-totp-setup-v1")


@platform_bp.route("/2fa/status", methods=["GET"])
@api_login_required
def get_2fa_status_api():
    if session.get("is_team_member"):
        return jsonify({"success": True, "supported": False, "totp_enabled": False, "backup_remaining": 0})
    u = db.get_platform_user_by_id(_platform_user_id())
    if not u:
        return jsonify({"success": False, "message": "User not found"}), 404
    import json as _js
    try:
        rem = len(_js.loads(u.get("totp_backup_codes") or "[]"))
    except Exception:
        rem = 0
    return jsonify({
        "success": True,
        "supported": True,
        "totp_enabled": bool(int(u.get("totp_enabled") or 0)),
        "backup_remaining": rem,
    })


@platform_bp.route("/2fa/setup", methods=["POST"])
@api_login_required
def setup_2fa_api():
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "2FA is managed on main platform accounts."}), 400
    u = db.get_platform_user_by_id(_platform_user_id())
    if not u:
        return jsonify({"success": False, "message": "User not found"}), 404
    from services import totp as totp_svc
    secret_b32 = totp_svc.generate_secret()
    acct = u.get("email") or u["username"]
    uri = totp_svc.build_otpauth_uri(secret_b32, acct, issuer="ELITE AUTH")
    qr_uri = totp_svc.make_qr_data_uri(uri)
    setup_token = _totp_setup_serializer().dumps({"uid": int(u["id"]), "sec": secret_b32})
    return jsonify({
        "success": True,
        "secret": secret_b32,
        "otpauth_uri": uri,
        "qr_data_uri": qr_uri,
        "setup_token": setup_token,
    })


@platform_bp.route("/2fa/enable", methods=["POST"])
@api_login_required
def enable_2fa_api():
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Not supported for team sub-logins."}), 400
    uid = _platform_user_id()
    body = request.json or {}
    setup_token = (body.get("setup_token") or "").strip()
    code = (body.get("code") or "").strip()
    if not setup_token or not code:
        return jsonify({"success": False, "message": "Enter the 6-digit code from your Authenticator app."}), 400
    from itsdangerous import BadSignature, SignatureExpired
    try:
        data = _totp_setup_serializer().loads(setup_token, max_age=600)
    except (BadSignature, SignatureExpired):
        return jsonify({"success": False, "message": "Setup session expired. Click Enable 2FA again."}), 400
    if int(data.get("uid") or 0) != uid:
        return jsonify({"success": False, "message": "Setup session mismatch."}), 403
    secret_b32 = (data.get("sec") or "").strip()
    from services import totp as totp_svc
    import config as cfg
    if not totp_svc.verify_totp_code(secret_b32, code, window=1):
        return jsonify({"success": False, "message": "Invalid 6-digit code. Check device clock & try again."}), 400
    backup_codes = totp_svc.generate_backup_codes(8)
    backup_hashes = totp_svc.hash_backup_codes(backup_codes, cfg.SECRET_KEY)
    db.set_user_totp(uid, secret_b32, 1, backup_hashes)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({
        "success": True,
        "message": "Two-Factor Authentication (2FA) enabled!",
        "backup_codes": backup_codes,
    })


@platform_bp.route("/2fa/disable", methods=["POST"])
@api_login_required
def disable_2fa_api():
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Not supported for team sub-logins."}), 400
    uid = _platform_user_id()
    u = db.get_platform_user_by_id(uid)
    if not u:
        return jsonify({"success": False, "message": "User not found"}), 404
    body = request.json or {}
    credential = (body.get("code") or body.get("password") or "").strip()
    if not credential:
        return jsonify({"success": False, "message": "Enter your 6-digit 2FA code or account password to disable 2FA."}), 400
    from werkzeug.security import check_password_hash
    from services import totp as totp_svc
    secret_b32 = (u.get("totp_secret") or "").strip()
    ok = False
    if secret_b32 and totp_svc.verify_totp_code(secret_b32, credential, window=1):
        ok = True
    elif check_password_hash(u["password_hash"], credential):
        ok = True
    if not ok:
        return jsonify({"success": False, "message": "Verification failed. Enter valid 2FA code or password."}), 403
    db.set_user_totp(uid, "", 0, "")
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    return jsonify({"success": True, "message": "Two-Factor Authentication (2FA) disabled for your account."})
