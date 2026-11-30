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
            return jsonify({"success": False, "message": "Superadmin role required"}), 403
        return f(*args, **kwargs)
    return decorated


# ── Me endpoint ──────────────────────────────────────────────────────────────

@platform_bp.route("/me")
def auth_platform_me():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Not logged in"}), 401
    return jsonify({
        "success": True,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "role": user["role"],
            "credits": user.get("credits", 0),
            "plan": user.get("plan", "Free"),
            "owner_id": user.get("owner_id", ""),
            "is_team_member": bool(user.get("is_team_member")),
            "assigned_app_id": user.get("assigned_app_id"),
            "permissions": user.get("permissions", ""),
        }
    })


# ── Platform Users (Super Admin) ─────────────────────────────────────────────

@platform_bp.route("/platform-users", methods=["GET"])
@api_login_required
def list_platform_users():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Superadmin only"}), 403
    users = db.list_platform_users(_platform_role())
    return jsonify({"success": True, "data": users, "platform_users": users})


@platform_bp.route("/platform-users", methods=["POST"])
@api_login_required
def create_platform_user():
    if _platform_role() != "superadmin":
        return jsonify({"success": False, "message": "Superadmin only"}), 403

    body = request.json or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    if not username or not password:
        return jsonify({"success": False, "message": "username and password required"}), 400

    from werkzeug.security import generate_password_hash
    pw_hash = generate_password_hash(password)
    try:
        assigned_app_ids = (body.get("assigned_app_ids") or "all").strip()
        user = db.create_platform_user(
            username=username,
            email=(body.get("email") or None),
            password_hash=pw_hash,
            plain_password=password,
            role=(body.get("role") or "free_user"),
            credits=int(body.get("credits") if body.get("credits") is not None else 500),
            plan=(body.get("plan") or "Enterprise"),
            display_name=(body.get("display_name") or username),
            assigned_app_ids=assigned_app_ids,
        )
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
        return jsonify({"success": False, "message": "Superadmin only"}), 403

    body = request.json or {}
    kwargs = {}
    if "username" in body:
        kwargs["username"] = (body["username"] or "").strip()
    if "email" in body:
        kwargs["email"] = (body["email"] or None)
    if "role" in body:
        kwargs["role"] = body["role"]
    if "plan" in body:
        kwargs["plan"] = body["plan"]
    if "credits" in body:
        kwargs["credits"] = int(body["credits"] or 0)
    if "display_name" in body:
        kwargs["display_name"] = body["display_name"]
    if "assigned_app_ids" in body:
        kwargs["assigned_app_ids"] = str(body["assigned_app_ids"] or "all").strip()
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
        kwargs["plan"] = "Enterprise Superadmin"

    db.update_platform_user(uid, **kwargs)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass
    u = db.get_platform_user_by_id(uid)
    if not u:
        return jsonify({"success": False, "message": "User not found"}), 404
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
    return jsonify({"success": True})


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

    pu = db.get_platform_user_by_id(owner_id)
    if pu and pu["credits"] < 10 and role != "superadmin":
        return jsonify({"success": False, "message": "Insufficient credits. Creating an app costs 10 credits."}), 402

    app_row = db.create_application(
        owner_user_id=owner_id,
        name=name,
        description=(body.get("description") or "").strip(),
        version=(body.get("version") or "1.0.0").strip(),
    )
    if pu and role != "superadmin":
        db.update_credits(owner_id, pu["credits"] - 10)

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

    if not kwargs:
        return jsonify({"success": False, "message": "No fields to update"}), 400

    ok = db.update_application_settings(app_id, owner_id, role, **kwargs)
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
    key_info = db.get_or_create_app_api_key(owner_id, app_id)
    return jsonify({"success": True, "api_key": key_info["key_value"], "data": key_info})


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

    pu = db.get_platform_user_by_id(owner_id)
    if pu and pu["credits"] < 1 and role != "superadmin":
        return jsonify({"success": False, "message": "Insufficient credits. Creating a user costs 1 credit."}), 402

    cred_id = db.create_auth_credential(
        owner_user_id=owner_id, application_id=int(app_id),
        username=username, password=password, days=days, hwid=hwid, notes=notes,
    )
    if pu and role != "superadmin":
        db.update_credits(owner_id, pu["credits"] - 1)

    return jsonify({"success": True, "id": cred_id})


@platform_bp.route("/credentials/<int:cred_id>/toggle", methods=["POST"])
@api_login_required
def toggle_credential(cred_id):
    owner_id = _platform_user_id()
    role = _platform_role()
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
    app_id = request.args.get("application_id")
    try:
        aid = int(app_id) if app_id and str(app_id).isdigit() else None
    except (TypeError, ValueError):
        aid = None
    wh = db.list_webhooks(owner_id, role, aid)
    return jsonify({"success": True, "data": wh or []})


@platform_bp.route("/webhooks", methods=["POST"])
@api_login_required
def create_webhook():
    owner_id = _platform_user_id()
    role = _platform_role()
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

    if lang not in ("python", "csharp", "java", "cpp", "lua", "powershell"):
        lang = "cpp"

    zip_bytes = generate_sdk(lang, api_key, str(app_id), app_name, str(owner_id), base_url=_public_base_url())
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

    zip_bytes = generate_all_sdks(api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url())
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

    zip_bytes = generate_sdk(lang, api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url())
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

    file_content = get_sdk_file(lang, filename, api_key, app_id_str, app_name, owner_id_str, base_url=_public_base_url())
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
    keys = db.list_developer_api_keys(owner_id)
    return jsonify({"success": True, "data": keys, "api_keys": keys})


@platform_bp.route("/apikeys", methods=["POST"])
@api_login_required
def create_api_key():
    owner_id = _platform_user_id()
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

    return jsonify({"success": True, "data": members})


@platform_bp.route("/team", methods=["POST"])
@api_login_required
def create_global_team_member():
    owner_id = _platform_user_id()
    role = _platform_role()
    if session.get("is_team_member"):
        return jsonify({"success": False, "message": "Only platform owners can manage team access"}), 403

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
