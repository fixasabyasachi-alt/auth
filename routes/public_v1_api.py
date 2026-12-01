"""
SynDex Auth Platform - Public REST API v1 for External Websites & Store Integrations
Allows any third-party website, WooCommerce, Shopify, Sellix, or custom server to integrate with SynDex Auth.
"""

from functools import wraps
from flask import Blueprint, jsonify, request
from database import db

v1_bp = Blueprint("public_v1_api", __name__, url_prefix="/api/v1")


def require_api_key(f):
    """Middleware to authenticate requests from third-party websites."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        api_key = (
            request.headers.get("x-api-key") or
            (auth_header.replace("Bearer ", "").strip() if auth_header.startswith("Bearer ") else None) or
            request.args.get("api_key") or
            (request.get_json(silent=True) or {}).get("api_key")
        )

        if not api_key:
            return jsonify({
                "success": False,
                "error": "Missing API Key",
                "message": "Provide your API key via 'x-api-key' header, 'Authorization: Bearer <key>', or '?api_key=<key>'"
            }), 401

        auth_context = db.authenticate_api_key(api_key)
        if not auth_context:
            return jsonify({
                "success": False,
                "error": "Invalid API Key",
                "message": "The provided API key is invalid or has been deactivated"
            }), 401

        sub = db.evaluate_user_subscription(int(auth_context["owner_user_id"]), auto_pause=True)
        if sub.get("is_expired"):
            return jsonify({
                "success": False,
                "error": "Subscription Expired",
                "message": "Owner subscription has expired. All applications, keys, and Seller API access are paused until renewal."
            }), 403
        if not sub.get("seller_api_active"):
            return jsonify({
                "success": False,
                "error": "Seller API Plan Required",
                "message": "Seller API access requires an active Premium or Seller subscription plan."
            }), 403

        # Attach auth context & subscription to request
        request.api_auth = auth_context
        request.api_sub = sub
        return f(*args, **kwargs)
    return decorated


# ── 1. Application Info ───────────────────────────────────────────────────────

@v1_bp.route("/app/info", methods=["GET"])
@require_api_key
def get_app_info():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    app_id = auth.get("application_id") or request.args.get("app_id")

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    app = db.get_application(int(app_id)) if app_id else None
    if not app:
        return jsonify({"success": False, "message": "Application not found"}), 404

    with db.get_conn() as conn:
        users_count = conn.execute("SELECT COUNT(*) AS c FROM auth_credentials WHERE application_id=?", (app["id"],)).fetchone()["c"]
        keys_count = conn.execute("SELECT COUNT(*) AS c FROM license_keys WHERE owner_user_id=?", (owner_id,)).fetchone()["c"]

    return jsonify({
        "success": True,
        "application": {
            "id": app["id"],
            "name": app["name"],
            "version": app.get("version", "1.0.0"),
            "description": app.get("description", ""),
            "app_id": app.get("app_id", ""),
            "total_users": users_count,
            "total_keys": keys_count,
            "created_at": app.get("created_at", ""),
        }
    })


# ── 2. License Keys Management ───────────────────────────────────────────────

@v1_bp.route("/keys/generate", methods=["POST"])
@require_api_key
def generate_keys():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form

    days = int(body.get("days") or 30)
    count = min(int(body.get("count") or 1), 50)
    key_type = (body.get("key_type") or "standard").strip()
    assigned_to = (body.get("assigned_to") or "").strip()
    notes = (body.get("notes") or "Generated via Website API").strip()
    mask = (body.get("mask") or "").strip()
    uppercase = bool(body.get("uppercase", True))
    lowercase = bool(body.get("lowercase", False))

    app_id = auth.get("application_id") or body.get("application_id") or 0
    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    pu = db.get_platform_user_by_id(owner_id)
    if pu and pu["role"] != "superadmin" and pu["credits"] < count:
        return jsonify({"success": False, "message": f"Insufficient credits. You need {count} credits to generate {count} key(s)."}), 402

    created_keys = []
    for _ in range(count):
        k = db.create_license_key(
            owner_user_id=owner_id,
            application_id=int(app_id),
            key_type=key_type,
            assigned_to=assigned_to,
            days=days,
            notes=notes,
            mask=mask,
            uppercase=uppercase,
            lowercase=lowercase,
        )
        created_keys.append({
            "id": k["id"],
            "key": k["key_value"],
            "days": k["days"],
            "expires_at": k["expires_at"],
            "assigned_to": k.get("assigned_to", ""),
            "used": k.get("used", 0)
        })

    if pu and pu["role"] != "superadmin":
        db.update_credits(owner_id, pu["credits"] - count)

    return jsonify({
        "success": True,
        "message": f"Successfully generated {len(created_keys)} license key(s)",
        "count": len(created_keys),
        "keys": created_keys,
        "key": created_keys[0]["key"] if len(created_keys) == 1 else None
    })


@v1_bp.route("/keys/verify", methods=["GET", "POST"])
@require_api_key
def verify_key():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    key_val = request.args.get("key") or (request.get_json(silent=True) or {}).get("key")

    if not key_val:
        return jsonify({"success": False, "message": "'key' parameter required"}), 400

    key = db.get_license_key_by_value(key_val.strip(), owner_id)
    if not key:
        return jsonify({"success": False, "valid": False, "message": "Key does not exist"}), 404

    is_exp = db.is_expired(key.get("expires_at"))
    is_used = bool(key.get("used"))

    import hashlib
    proof_str = f"{key['key_value']}:{key.get('assigned_to')}:{key.get('created_at')}:{key.get('expires_at')}"
    proof_hash = hashlib.sha256(proof_str.encode("utf-8")).hexdigest()

    return jsonify({
        "success": True,
        "valid": not is_exp and not is_used,
        "key": {
            "key_value": key["key_value"],
            "days": key["days"],
            "used": is_used,
            "used_by": key.get("assigned_to", ""),
            "is_expired": is_exp,
            "expires_at": key.get("expires_at", ""),
            "created_at": key.get("created_at", ""),
        },
        "anti_refund_proof": {
            "is_redeemed": is_used,
            "redeemed_by": key.get("assigned_to", ""),
            "non_repudiation_hash": proof_hash,
            "merchant_status": "DELIVERED_AND_ACTIVATED" if is_used else "DELIVERED_UNACTIVATED",
            "refund_eligible": False if is_used else True,
            "chargeback_defense": "Digital goods activated by end user with confirmed delivery hash." if is_used else "Digital license generated but unredeemed."
        }
    })


@v1_bp.route("/keys/delete", methods=["POST", "DELETE"])
@v1_bp.route("/keys/<key_ident>", methods=["DELETE", "POST"])
@require_api_key
def delete_key(key_ident=None):
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    body = request.get_json(silent=True) or request.form or {}
    
    key_val = key_ident or body.get("key") or body.get("key_value") or body.get("id") or request.args.get("key")
    if not key_val:
        return jsonify({"success": False, "message": "Key value or ID is required"}), 400

    key_record = None
    if str(key_val).isdigit():
        key_record = db.get_license_key_by_id(int(key_val))
    if not key_record:
        key_record = db.get_license_key_by_value(str(key_val).strip(), owner_id)

    if not key_record:
        return jsonify({"success": False, "message": "License key not found"}), 404

    if role != "superadmin" and int(key_record.get("owner_user_id", 0)) != owner_id:
        return jsonify({"success": False, "message": "Permission denied"}), 403

    db.delete_license_key(key_record["id"])
    return jsonify({
        "success": True,
        "message": f"License key '{key_record.get('key_value', key_val)}' deleted successfully"
    })


@v1_bp.route("/keys/extend", methods=["POST"])
@require_api_key
def extend_key():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    body = request.get_json(silent=True) or request.form or {}
    key_val = body.get("key") or body.get("key_value") or request.args.get("key")
    extra_days = int(body.get("days") or 0)

    if not key_val:
        return jsonify({"success": False, "message": "'key' parameter required"}), 400
    if extra_days < 1:
        return jsonify({"success": False, "message": "'days' must be ≥ 1"}), 400

    key_record = db.get_license_key_by_value(key_val.strip(), owner_id)
    if not key_record:
        # Check by id if numeric
        if str(key_val).isdigit():
            with db.get_conn() as conn:
                r = conn.execute("SELECT * FROM license_keys WHERE id=?", (int(key_val),)).fetchone()
                if r and (role == "superadmin" or int(r["owner_user_id"]) == owner_id):
                    key_record = dict(r)

    if not key_record:
        return jsonify({"success": False, "message": "License key not found"}), 404

    db.extend_license_key(key_record["id"], owner_id, role, extra_days)
    return jsonify({
        "success": True,
        "message": f"License key extended by {extra_days} day(s)"
    })

@v1_bp.route("/users/create", methods=["POST"])
@require_api_key
def create_user():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form

    app_id = body.get("application_id") or auth.get("application_id")
    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    days = int(body.get("days") or 30)
    hwid = (body.get("hwid") or "none").strip()
    notes = (body.get("notes") or "Created via Website API").strip()

    if not app_id or not username or not password:
        return jsonify({"success": False, "message": "application_id, username, and password required"}), 400

    if db.get_credential_by_username(int(app_id), username):
        return jsonify({"success": False, "message": "Username already exists in this application"}), 409

    pu = db.get_platform_user_by_id(owner_id)
    if pu and pu["role"] != "superadmin" and pu["credits"] < 1:
        return jsonify({"success": False, "message": "Insufficient credits to register new user."}), 402

    cred_id = db.create_auth_credential(
        owner_user_id=owner_id,
        application_id=int(app_id),
        username=username,
        password=password,
        days=days,
        hwid=hwid,
        notes=notes,
    )

    if pu and pu["role"] != "superadmin":
        db.update_credits(owner_id, pu["credits"] - 1)

    return jsonify({
        "success": True,
        "message": "User account created successfully",
        "user": {
            "id": cred_id,
            "username": username,
            "days": days,
            "hwid": hwid,
            "expires_at": db.add_days(days),
        }
    })


@v1_bp.route("/users/info", methods=["GET"])
@require_api_key
def get_user_info():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    username = request.args.get("username")
    app_id = request.args.get("application_id") or auth.get("application_id")

    if not username:
        return jsonify({"success": False, "message": "username parameter required"}), 400

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    cred = db.get_credential_by_username(int(app_id), username.strip()) if app_id else None
    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({
        "success": True,
        "user": {
            "id": cred["id"],
            "username": cred["username"],
            "hwid": cred.get("hwid", "none"),
            "active": bool(cred.get("active", 1)),
            "banned": bool(cred.get("banned")),
            "ban_reason": cred.get("banned"),
            "expires_at": cred.get("expires_at", ""),
            "is_expired": db.is_expired(cred.get("expires_at")),
            "created_at": cred.get("created_at", ""),
        }
    })


@v1_bp.route("/users/extend", methods=["POST"])
@require_api_key
def extend_user():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form

    username = (body.get("username") or "").strip()
    app_id = body.get("application_id") or auth.get("application_id")
    extra_days = int(body.get("days") or 30)

    if not username:
        return jsonify({"success": False, "message": "username required"}), 400

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    cred = db.get_credential_by_username(int(app_id), username) if app_id else None
    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    db.extend_auth_credential(cred["id"], owner_id, auth["role"], extra_days)
    return jsonify({
        "success": True,
        "message": f"Subscription extended by {extra_days} days for user '{username}'"
    })


@v1_bp.route("/users/reset-hwid", methods=["POST"])
@require_api_key
def reset_user_hwid():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    app_id = body.get("application_id") or auth.get("application_id")

    if not username:
        return jsonify({"success": False, "message": "username required"}), 400

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    cred = db.get_credential_by_username(int(app_id), username) if app_id else None
    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    db.update_credential_hwid(cred["id"], "none")
    return jsonify({
        "success": True,
        "message": f"HWID lock successfully reset for user '{username}'"
    })


@v1_bp.route("/users/ban", methods=["POST"])
@require_api_key
def ban_user():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    reason = (body.get("reason") or "Banned via API").strip()
    app_id = body.get("application_id") or auth.get("application_id")

    if not username:
        return jsonify({"success": False, "message": "username required"}), 400

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    cred = db.get_credential_by_username(int(app_id), username) if app_id else None
    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    db.ban_auth_credential(cred["id"], owner_id, auth["role"], reason)
    return jsonify({
        "success": True,
        "message": f"User '{username}' banned successfully"
    })


@v1_bp.route("/users/unban", methods=["POST"])
@require_api_key
def unban_user():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    app_id = body.get("application_id") or auth.get("application_id")

    if not username:
        return jsonify({"success": False, "message": "username required"}), 400

    if not app_id:
        apps = db.list_applications(owner_id, auth["role"])
        if apps:
            app_id = apps[0]["id"]

    cred = db.get_credential_by_username(int(app_id), username) if app_id else None
    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    with db.get_conn() as conn:
        conn.execute("UPDATE auth_credentials SET banned=NULL, active=1 WHERE id=?", (cred["id"],))

    return jsonify({
        "success": True,
        "message": f"User '{username}' unbanned successfully"
    })


@v1_bp.route("/users/delete", methods=["POST", "DELETE"])
@v1_bp.route("/users/<user_ident>", methods=["DELETE", "POST"])
@require_api_key
def delete_user(user_ident=None):
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    body = request.get_json(silent=True) or request.form or {}

    username = user_ident or body.get("username") or body.get("user") or request.args.get("username")
    app_id = body.get("application_id") or auth.get("application_id") or request.args.get("application_id")

    cred = None
    if username and str(username).isdigit():
        cred = db.get_auth_credential(int(username))

    if not cred and username:
        if not app_id:
            apps = db.list_applications(owner_id, role)
            if apps:
                app_id = apps[0]["id"]
        if app_id:
            cred = db.get_credential_by_username(int(app_id), str(username).strip())

    if not cred:
        return jsonify({"success": False, "message": "User not found"}), 404

    db.delete_auth_credential(cred["id"], owner_id, role)
    return jsonify({
        "success": True,
        "message": f"User '{cred.get('username', username)}' deleted successfully"
    })


# ── 4. Full Account Overview (All Apps, All Users, All Keys) ─────────────────

@v1_bp.route("/overview", methods=["GET"])
@v1_bp.route("/account", methods=["GET"])
@require_api_key
def get_full_account_overview():
    """Return complete account snapshot including all apps, users, license keys, and stats."""
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")

    pu = db.get_platform_user_by_id(owner_id)
    apps = db.list_applications(owner_id, role)
    users = db.list_auth_credentials(owner_id, role)
    keys = db.list_license_keys(owner_id, role)
    webhooks = db.list_webhooks(owner_id, role)

    # Calculate statistics
    active_users = sum(1 for u in users if u.get("active", 1) and not u.get("banned") and not db.is_expired(u.get("expires_at")))
    banned_users = sum(1 for u in users if u.get("banned"))
    expired_users = sum(1 for u in users if db.is_expired(u.get("expires_at")))
    used_keys = sum(1 for k in keys if k.get("used"))
    unused_keys = sum(1 for k in keys if not k.get("used"))

    return jsonify({
        "success": True,
        "account": {
            "id": pu["id"] if pu else owner_id,
            "username": pu["username"] if pu else auth.get("username", ""),
            "display_name": (pu.get("display_name") if pu else "") or (pu["username"] if pu else ""),
            "owner_id": pu.get("owner_id", "") if pu else auth.get("user_owner_id", ""),
            "role": pu.get("role", "user") if pu else role,
            "credits": pu.get("credits", 0) if pu else 0,
            "plan": pu.get("plan", "Free") if pu else "Free",
            "created_at": pu.get("created_at", "") if pu else "",
        },
        "stats": {
            "total_apps": len(apps),
            "total_users": len(users),
            "active_users": active_users,
            "banned_users": banned_users,
            "expired_users": expired_users,
            "total_keys": len(keys),
            "used_keys": used_keys,
            "unused_keys": unused_keys,
            "total_webhooks": len(webhooks),
        },
        "applications": apps,
        "users": users,
        "license_keys": keys,
        "webhooks": webhooks,
    })


# ── 5. List All Applications ──────────────────────────────────────────────────

@v1_bp.route("/apps", methods=["GET"])
@require_api_key
def list_all_apps():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    apps = db.list_applications(owner_id, role)
    return jsonify({
        "success": True,
        "count": len(apps),
        "applications": apps
    })


# ── 6. List All Users Across All Apps ─────────────────────────────────────────

@v1_bp.route("/users", methods=["GET"])
@require_api_key
def list_all_users():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    app_id = request.args.get("application_id") or request.args.get("app_id")

    if app_id:
        users = db.list_auth_credentials(owner_id, role, application_id=int(app_id))
    else:
        users = db.list_auth_credentials(owner_id, role)

    # Optional status filter
    status_filter = (request.args.get("status") or "").lower()
    if status_filter == "active":
        users = [u for u in users if u.get("active", 1) and not u.get("banned") and not db.is_expired(u.get("expires_at"))]
    elif status_filter == "banned":
        users = [u for u in users if u.get("banned")]
    elif status_filter == "expired":
        users = [u for u in users if db.is_expired(u.get("expires_at"))]

    return jsonify({
        "success": True,
        "count": len(users),
        "users": users
    })


# ── 7. List All License Keys ──────────────────────────────────────────────────

@v1_bp.route("/keys", methods=["GET"])
@require_api_key
def list_all_keys():
    auth = request.api_auth
    owner_id = auth["owner_user_id"]
    role = auth.get("role", "user")
    keys = db.list_license_keys(owner_id, role)

    # Optional filter: unused, used, expired
    filter_val = (request.args.get("filter") or request.args.get("status") or "").lower()
    if filter_val == "unused":
        keys = [k for k in keys if not k.get("used")]
    elif filter_val == "used":
        keys = [k for k in keys if k.get("used")]
    elif filter_val == "expired":
        keys = [k for k in keys if db.is_expired(k.get("expires_at"))]

    return jsonify({
        "success": True,
        "count": len(keys),
        "keys": keys
    })

