"""
ELITE Auth Platform - Modern JSON SDK REST API Endpoints
Compatible with the ELITE C#, C++, Python, Java, Lua, and PowerShell SDKs.
"""

import secrets
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from database import db
from services import webhook_service


def _hook(app, event, *, username="", hwid="", expiry="", extra=""):
    try:
        webhook_service.dispatch(
            int(app["id"]), event, app_name=app.get("name", ""),
            username=username, hwid=hwid, expiry=expiry, extra=extra,
        )
    except Exception:
        pass

sdk_bp = Blueprint("sdk_api", __name__, url_prefix="/api/sdk")

# Active in-memory session tokens: token -> { "application_id": int, "username": str, "hwid": str, "created_at": datetime }
_ACTIVE_SESSIONS = {}


def _get_app_from_req(data):
    app_id = data.get("applicationId") or data.get("app_id") or data.get("appId")
    name = data.get("name")
    owner_id = data.get("ownerId") or data.get("ownerid")
    secret = data.get("secret")

    app = None
    if app_id:
        if str(app_id).isdigit():
            app = db.get_application(int(app_id))
        if not app:
            app = db.get_application_by_app_id(str(app_id))
    if not app and owner_id and name:
        app = db.find_app_by_ownerid_and_name(owner_id, name)
    if not app and owner_id:
        pu = db.get_platform_user_by_owner_id(owner_id)
        if pu:
            apps = db.list_applications(pu["id"], pu["role"])
            if apps:
                app = apps[0]
    if not app:
        all_apps = db.list_all_applications() if hasattr(db, "list_all_applications") else []
        if all_apps:
            app = all_apps[0]

    return app


def _check_app_active(app):
    owner_sub = db.evaluate_user_subscription(int(app["owner_user_id"]), auto_pause=True)
    if owner_sub.get("is_expired"):
        return jsonify({"success": False, "authenticated": False, "message": "Application paused: owner subscription expired"}), 403
    if int(app.get("paused") or 0):
        return jsonify({"success": False, "authenticated": False, "message": "Application is currently paused"}), 403
    return None


@sdk_bp.route("/user-login", methods=["POST"])
def sdk_user_login():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    app = _get_app_from_req(data)
    if not app:
        return jsonify({"success": False, "authenticated": False, "message": "Application not found"}), 404
    blocked = _check_app_active(app)
    if blocked:
        return blocked

    secret = (data.get("secret") or "").strip()
    app_secret = (app.get("secret") or "").strip()
    if secret and app_secret and secret != app_secret:
        return jsonify({"success": False, "authenticated": False, "message": "Invalid application secret"}), 403

    username = (data.get("username") or "").strip()
    password = (data.get("password") or data.get("pass") or "").strip()
    hwid = (data.get("hwid") or "").strip()

    if not username or not password:
        return jsonify({"success": False, "authenticated": False, "message": "Username and password required"}), 400

    cred = db.get_credential_by_login(app["id"], username, password)
    if not cred:
        return jsonify({"success": False, "authenticated": False, "message": "Invalid username or password"}), 401

    if not int(cred.get("active") or 0):
        return jsonify({"success": False, "authenticated": False, "message": "Account is paused"}), 403
    if cred.get("banned"):
        return jsonify({"success": False, "authenticated": False, "message": "Account is banned"}), 403
    if db.is_expired(cred.get("expires_at")):
        return jsonify({"success": False, "authenticated": False, "message": "Account subscription has expired"}), 403

    stored_hwid = (cred.get("hwid") or "none").strip()
    if stored_hwid == "single" and hwid:
        db.update_credential_hwid(cred["id"], hwid)
        cred["hwid"] = hwid
    elif stored_hwid not in ("none", "multi", "single", "") and hwid and stored_hwid != hwid:
        return jsonify({"success": False, "authenticated": False, "message": "HWID mismatch. Hardware locked."}), 403

    exp_iso = None
    if cred.get("expires_at"):
        for fmt in ("%d/%m/%Y", "%d/%m/%Y, %H:%M"):
            try:
                dt = datetime.strptime(cred["expires_at"], fmt)
                exp_iso = dt.isoformat() + "Z"
                break
            except Exception:
                pass

    session_token = secrets.token_urlsafe(32)
    _ACTIVE_SESSIONS[session_token] = {
        "application_id": app["id"],
        "username": username,
        "hwid": hwid,
        "created_at": datetime.utcnow()
    }

    _hook(app, "login", username=cred["username"], hwid=hwid or cred.get("hwid", ""),
          expiry=cred.get("expires_at", ""))
    return jsonify({
        "success": True,
        "authenticated": True,
        "message": "Login successful. Welcome to ELITE.",
        "token": session_token,
        "sessionToken": session_token,
        "user": {
            "username": cred["username"],
            "expiresAt": exp_iso,
            "subscription": cred.get("notes") or "VIP",
            "hwid": hwid or cred.get("hwid") or ""
        },
        "heartbeat": {
            "token": session_token,
            "intervalSeconds": 15
        }
    })


@sdk_bp.route("/authenticate", methods=["POST"])
def sdk_authenticate():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    app = _get_app_from_req(data)
    if not app:
        return jsonify({"success": False, "authenticated": False, "message": "Application not found"}), 404
    blocked = _check_app_active(app)
    if blocked:
        return blocked

    license_key = (data.get("licenseKey") or data.get("key") or "").strip()
    hwid = (data.get("hwid") or "").strip()

    if not license_key:
        return jsonify({"success": False, "authenticated": False, "message": "License key required"}), 400

    key = db.get_license_key_by_value(license_key, app["owner_user_id"])
    if not key:
        return jsonify({"success": False, "authenticated": False, "message": "Invalid license key"}), 401
    if int(key.get("paused") or 0):
        return jsonify({"success": False, "authenticated": False, "message": "License key is paused"}), 403

    if db.is_expired(key.get("expires_at")):
        return jsonify({"success": False, "authenticated": False, "message": "License key has expired"}), 403

    session_token = secrets.token_urlsafe(32)
    _ACTIVE_SESSIONS[session_token] = {
        "application_id": app["id"],
        "license_key": license_key,
        "hwid": hwid,
        "created_at": datetime.utcnow()
    }

    _hook(app, "login", username=license_key, hwid=hwid,
          expiry=key.get("expires_at", ""), extra="License key login")
    return jsonify({
        "success": True,
        "authenticated": True,
        "message": "License verified. Welcome to ELITE.",
        "token": session_token,
        "sessionToken": session_token,
        "license": {
            "key": license_key,
            "expiresAt": key.get("expires_at"),
            "duration": f"{key.get('days', 30)} Days"
        },
        "heartbeat": {
            "token": session_token,
            "intervalSeconds": 15
        }
    })


@sdk_bp.route("/register", methods=["POST"])
def sdk_register():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    app = _get_app_from_req(data)
    if not app:
        return jsonify({"success": False, "authenticated": False, "message": "Application not found"}), 404
    blocked = _check_app_active(app)
    if blocked:
        return blocked

    username = (data.get("username") or "").strip()
    password = (data.get("password") or data.get("pass") or "").strip()
    license_key = (data.get("licenseKey") or data.get("key") or "").strip()
    hwid = (data.get("hwid") or "none").strip() or "none"
    email = (data.get("email") or "").strip()

    if not username or not password or not license_key:
        return jsonify({"success": False, "authenticated": False, "message": "Username, password and license key required"}), 400

    if db.get_credential_by_username(app["id"], username):
        return jsonify({"success": False, "authenticated": False, "message": "Username already exists"}), 409

    key = db.get_license_key_by_value(license_key, app["owner_user_id"])
    if not key:
        return jsonify({"success": False, "authenticated": False, "message": "Invalid license key"}), 401
    if int(key.get("paused") or 0):
        return jsonify({"success": False, "authenticated": False, "message": "License key is paused"}), 403
    if int(key.get("used") or 0):
        return jsonify({"success": False, "authenticated": False, "message": "License key already used"}), 403
    if db.is_expired(key.get("expires_at")):
        return jsonify({"success": False, "authenticated": False, "message": "License key expired"}), 403

    owner = db.get_platform_user_by_id(app["owner_user_id"])
    if owner and owner["role"] != "superadmin" and owner["credits"] < 1:
        return jsonify({"success": False, "authenticated": False, "message": "Developer credit pool depleted"}), 402

    days = int(key.get("days") or 30)
    eff_hw = "unlocked" if int(key.get("hwid_lock", 1) or 0) == 0 else hwid
    db.create_auth_credential(
        owner_user_id=app["owner_user_id"],
        application_id=app["id"],
        username=username,
        password=password,
        days=days,
        hwid=eff_hw,
        notes=f"SDK Registered ({email})" if email else "SDK Registered"
    )
    db.mark_key_used(key["id"], username)

    if owner and owner["role"] != "superadmin":
        db.update_credits(owner["id"], owner["credits"] - 1)

    session_token = secrets.token_urlsafe(32)
    _ACTIVE_SESSIONS[session_token] = {
        "application_id": app["id"],
        "username": username,
        "hwid": hwid,
        "created_at": datetime.utcnow()
    }

    _hook(app, "register", username=username, hwid=hwid,
          expiry=db.add_days(days), extra="Registered with license key")
    return jsonify({
        "success": True,
        "authenticated": True,
        "message": "Registration successful. Welcome to ELITE.",
        "token": session_token,
        "sessionToken": session_token,
        "user": {
            "username": username,
            "duration": f"{days} Days",
            "subscription": "VIP"
        },
        "heartbeat": {
            "token": session_token,
            "intervalSeconds": 15
        }
    })


@sdk_bp.route("/heartbeat", methods=["POST"])
def sdk_heartbeat():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    token = data.get("sessionToken") or data.get("token") or request.headers.get("x-session-token")

    if not token or token not in _ACTIVE_SESSIONS:
        return jsonify({"success": False, "active": False, "message": "Session expired or invalid"}), 401

    session = _ACTIVE_SESSIONS[token]
    return jsonify({
        "success": True,
        "active": True,
        "message": "Session alive",
        "username": session.get("username", "")
    })
