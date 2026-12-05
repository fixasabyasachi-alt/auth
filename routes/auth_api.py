"""
SynDex Auth Platform - Authentication & OAuth API routes
"""

import os
import re
import time
import hmac
import hashlib
import smtplib
import requests
import secrets
from email.message import EmailMessage
from functools import wraps
from urllib.parse import quote_plus
from flask import Blueprint, jsonify, redirect, request, session, url_for
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
import config as cfg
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
            return jsonify({"success": False, "message": "Owner access required"}), 403
        return f(*args, **kwargs)
    return decorated


def _oauth_redirect_uri(endpoint: str) -> str:
    scheme = "https" if (
        request.is_secure
        or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        or '"https"' in (request.headers.get("CF-Visitor") or "").lower()
    ) else request.scheme
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    if fwd_host:
        path = url_for(endpoint, _external=False)
        return f"{scheme}://{fwd_host}{path}"
    return url_for(endpoint, _external=True, _scheme=scheme)


def _get_runtime_val(env_key: str, setting_key: str, default: str = "") -> str:
    ev = str(os.environ.get(env_key) or "").strip()
    if ev:
        return ev
    try:
        from services import mongo_persistence
        rc = mongo_persistence.get_runtime_config()
        mv = str(rc.get(setting_key) or rc.get(env_key) or "").strip()
        if mv:
            return mv
    except Exception:
        pass
    try:
        sv = str(db.get_setting(setting_key, "") or "").strip()
        if sv:
            return sv
    except Exception:
        pass
    cv = str(getattr(cfg, env_key, "") or "").strip()
    if cv:
        return cv
    return default


def _get_google_oauth_creds() -> tuple[str, str]:
    cid = _get_runtime_val("GOOGLE_CLIENT_ID", "google_client_id", "")
    csec = _get_runtime_val("GOOGLE_CLIENT_SECRET", "google_client_secret", "")
    return cid, csec


def _stamp_fresh_login() -> None:
    session["login_nonce"] = secrets.token_hex(16)
    session["just_logged_in"] = True


def _sync_db_async() -> None:
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass


def _unique_username_from_email(email: str, fallback: str = "user") -> str:
    local = (email.split("@")[0] if "@" in (email or "") else fallback) or fallback
    base = re.sub(r"[^a-zA-Z0-9_]", "", local).lower()[:16] or "user"
    if len(base) < 3:
        base = base + "_auth"
    cand = base
    idx = 1
    while db.get_platform_user_by_username(cand) or db.get_team_member_by_username(cand):
        cand = f"{base[:12]}{idx}"
        idx += 1
        if idx > 999:
            cand = f"u_{secrets.token_hex(4)}"
            break
    return cand


_GMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@(gmail\.com|googlemail\.com)$", re.IGNORECASE)
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,24}$")


def _send_email_message(to_email: str, subject: str, body_text: str) -> tuple[bool, str]:
    """Send email via free Resend HTTP API (if RESEND_API_KEY set) or SMTP (Gmail App Password / Brevo)."""
    if not to_email:
        return False, "no_email"

    resend_key = _get_runtime_val("RESEND_API_KEY", "resend_api_key", "")
    if resend_key:
        try:
            resend_from = _get_runtime_val("RESEND_FROM", "resend_from", "") or _get_runtime_val("SMTP_FROM", "smtp_from", "") or "ELITE AUTH <onboarding@resend.dev>"
            r = requests.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {resend_key}", "Content-Type": "application/json"},
                json={"from": resend_from, "to": [to_email], "subject": subject, "text": body_text},
                timeout=12,
            )
            if 200 <= r.status_code < 300:
                return True, "sent_resend"
            return False, f"resend_{r.status_code}"
        except Exception as e:
            return False, str(e)

    user = _get_runtime_val("SMTP_USER", "smtp_user", "").strip().strip('"').strip("'")
    pwd = _get_runtime_val("SMTP_PASS", "smtp_pass", "").strip().strip('"').strip("'").replace(" ", "")
    host = (_get_runtime_val("SMTP_HOST", "smtp_host", "") or ("smtp.gmail.com" if user else "")).strip().strip('"').strip("'")
    port_raw = _get_runtime_val("SMTP_PORT", "smtp_port", "465" if host == "smtp.gmail.com" else "587").strip().strip('"').strip("'")
    try:
        port = int(port_raw or "465")
    except ValueError:
        port = 465
    sender = (_get_runtime_val("SMTP_FROM", "smtp_from", "") or user).strip().strip('"').strip("'")
    if not (host and user and pwd):
        return False, "smtp_not_configured"
    try:
        import socket
        import ssl

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = to_email
        msg.set_content(body_text)

        # Force IPv4 target on serverless/Linux (Vercel Lambda lacks outbound IPv6) while preserving TLS SNI
        ipv4_host = host
        try:
            infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
            if infos:
                ipv4_host = infos[0][4][0]
        except Exception:
            ipv4_host = host

        ssl_ctx = ssl.create_default_context()
        ports_to_try = [port, 587 if port == 465 else 465]
        last_err = ""
        for p in ports_to_try:
            try:
                if p == 465:
                    s = smtplib.SMTP_SSL(timeout=5.5, context=ssl_ctx)
                    s._host = host
                    s.sock = ssl_ctx.wrap_socket(
                        socket.create_connection((ipv4_host, p), timeout=5.5),
                        server_hostname=host,
                    )
                    s.file = None
                    code_r, resp_r = s.getreply()
                    if code_r != 220:
                        raise smtplib.SMTPConnectError(code_r, resp_r)
                    s.ehlo()
                    s.login(user, pwd)
                    s.send_message(msg)
                    try:
                        s.quit()
                    except Exception:
                        pass
                else:
                    s = smtplib.SMTP(timeout=5.5)
                    s.connect(ipv4_host, p)
                    s._host = host
                    s.ehlo()
                    s.starttls(context=ssl_ctx)
                    s.ehlo()
                    s.login(user, pwd)
                    s.send_message(msg)
                    try:
                        s.quit()
                    except Exception:
                        pass
                return True, f"sent_smtp_{p}"
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {str(exc)[:180]}"
                continue
        return False, last_err or "smtp_failed"
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:180]}"


def _send_reset_email(to_email: str, username: str, code: str) -> tuple[bool, str]:
    return _send_email_message(
        to_email,
        "ELITE AUTH — Password Reset Verification Code",
        f"Hello {username},\n\n"
        f"Your ELITE AUTH password reset code is: {code}\n"
        f"This code expires in 15 minutes.\n\n"
        f"If you did not request this reset, you can safely ignore this email.\n",
    )


def _send_register_otp_email(to_email: str, full_name: str, username: str, code: str) -> tuple[bool, str]:
    return _send_email_message(
        to_email,
        "ELITE AUTH — Gmail Verification Code",
        f"Hello {full_name or username},\n\n"
        f"Your ELITE AUTH registration verification code is: {code}\n"
        f"Account Username: {username}\n"
        f"This code expires in 10 minutes.\n\n"
        f"Enter this 6-digit code on the Register page to verify your Gmail and activate your Free Tier account.\n",
    )


# ── Session API ───────────────────────────────────────────────────────────────

@auth_bp.route("/api/auth/login", methods=["POST"])
def login_api():
    body = request.get_json(silent=True) or request.form
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required"}), 400

    user = db.get_platform_user_by_username(username)
    if not user and "@" in username:
        user = db.get_platform_user_by_email(username)
    if not user:
        # Check if it's an application team member
        member = db.get_team_member_by_username(username)
        if member and check_password_hash(member["password_hash"], password):
            owner_pol = db.get_owner_control_state()
            if owner_pol.get("maintenance_mode") != "off":
                return jsonify({
                    "success": False,
                    "maintenance": True,
                    "message": f"Platform is currently under maintenance ({owner_pol.get('maintenance_reason')}). Only Main Owner login is allowed.",
                }), 403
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
            _stamp_fresh_login()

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

    owner_pol = db.get_owner_control_state()
    if owner_pol.get("maintenance_mode") != "off" and user.get("role") != "superadmin":
        return jsonify({
            "success": False,
            "maintenance": True,
            "message": f"Platform is currently under maintenance: {owner_pol.get('maintenance_reason')}. Only Main Owner access is permitted.",
        }), 403

    # Set session (clear first to prevent session fixation)
    if int(user.get("totp_enabled") or 0) == 1 and (user.get("totp_secret") or "").strip():
        mfa_tok = _make_mfa_token(int(user["id"]))
        return jsonify({
            "success": False,
            "requires_2fa": True,
            "mfa_token": mfa_tok,
            "message": "Two-Factor Authentication required. Enter your 6-digit Authenticator code.",
        }), 200

    _establish_platform_session(user)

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


_CONSUMED_MFA_JTIS: set[str] = set()


def _mfa_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(cfg.SECRET_KEY, salt="elite-2fa-mfa-v1")


def _make_mfa_token(uid: int) -> str:
    return _mfa_serializer().dumps({"uid": int(uid), "typ": "2fa", "jti": secrets.token_hex(12)})


def _establish_platform_session(user: dict) -> None:
    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["display_name"] = user.get("display_name") or user["username"]
    session["ap_user"] = user["username"]
    session["ap_role"] = user["role"]
    _stamp_fresh_login()


@auth_bp.route("/api/auth/login/verify-2fa", methods=["POST"])
def login_verify_2fa_api():
    from services import totp as totp_svc
    body = request.get_json(silent=True) or request.form
    mfa_token = (body.get("mfa_token") or "").strip()
    code = (body.get("code") or "").strip()

    if not mfa_token or not code:
        return jsonify({"success": False, "message": "2FA token and verification code are required."}), 400

    try:
        data = _mfa_serializer().loads(mfa_token, max_age=300)
    except (BadSignature, SignatureExpired):
        return jsonify({"success": False, "message": "2FA verification expired. Please sign in again."}), 401

    if data.get("typ") != "2fa" or not data.get("uid") or not data.get("jti"):
        return jsonify({"success": False, "message": "Invalid 2FA token."}), 401

    jti = str(data["jti"])
    if jti in _CONSUMED_MFA_JTIS:
        return jsonify({"success": False, "message": "2FA session already used. Please sign in again."}), 401

    user = db.get_platform_user_by_id(int(data["uid"]))
    if not user or user.get("banned"):
        return jsonify({"success": False, "message": "Account unavailable."}), 403

    owner_pol = db.get_owner_control_state()
    if owner_pol.get("maintenance_mode") != "off" and user.get("role") != "superadmin":
        return jsonify({
            "success": False,
            "maintenance": True,
            "message": f"Platform is under maintenance: {owner_pol.get('maintenance_reason')}.",
        }), 403

    secret_b32 = (user.get("totp_secret") or "").strip()
    if not int(user.get("totp_enabled") or 0) or not secret_b32:
        return jsonify({"success": False, "message": "2FA is not enabled on this account."}), 400

    verified = totp_svc.verify_totp_code(secret_b32, code, window=1)
    used_backup = False
    if not verified:
        ok_bk, new_hashes = totp_svc.consume_backup_code(
            user.get("totp_backup_codes") or "[]", code, cfg.SECRET_KEY
        )
        if ok_bk:
            verified = True
            used_backup = True
            db.update_user_totp_backup_codes(int(user["id"]), new_hashes)

    if not verified:
        return jsonify({"success": False, "message": "Invalid 6-digit Authenticator or backup code."}), 401

    if len(_CONSUMED_MFA_JTIS) > 2000:
        _CONSUMED_MFA_JTIS.clear()
    _CONSUMED_MFA_JTIS.add(jti)

    _establish_platform_session(user)
    return jsonify({
        "success": True,
        "message": "Backup code verified" if used_backup else "2FA verified",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "role": user["role"],
            "credits": user["credits"],
            "plan": user.get("plan", "Free"),
            "owner_id": user.get("owner_id", ""),
        },
    })


def _validate_registration_fields(body: dict) -> tuple[dict | None, str | None]:
    full_name = (body.get("full_name") or body.get("name") or "").strip()
    username = (body.get("username") or "").strip()
    email = (body.get("email") or body.get("gmail") or "").strip().lower()
    password = body.get("password") or ""

    if len(full_name) < 2 or len(full_name) > 50:
        return None, "Please enter your full name (2–50 characters)."
    if not _USERNAME_RE.match(username):
        return None, "Username must be 3–24 characters using letters, numbers, or underscore (_)."
    if not _GMAIL_RE.match(email):
        return None, "Please enter a valid real Gmail address (@gmail.com)."
    if len(password) < 6:
        return None, "Password must be at least 6 characters."
    if db.get_platform_user_by_username(username) or db.get_team_member_by_username(username):
        return None, f"Username '{username}' is already taken."
    if db.get_platform_user_by_email(email):
        return None, "This Gmail is already registered. Please sign in or use Forgot Password."
    return {"full_name": full_name, "username": username, "email": email, "password": password}, None


@auth_bp.route("/api/auth/register/send-code", methods=["POST"])
def register_send_code_api():
    body = request.get_json(silent=True) or {}
    parsed, err = _validate_registration_fields(body)
    if err or not parsed:
        return jsonify({"success": False, "message": err or "Invalid registration details"}), 400

    code = db.create_email_verification_code(parsed["email"], ttl_minutes=10)
    sent, reason = _send_register_otp_email(parsed["email"], parsed["full_name"], parsed["username"], code)
    if not sent:
        if reason == "smtp_not_configured":
            return jsonify({
                "success": False,
                "smtp_missing": True,
                "message": "Gmail OTP email sender is not configured yet on the server (set SMTP_USER & SMTP_PASS or RESEND_API_KEY), or use 'Continue with Google' below.",
            }), 503
        return jsonify({
            "success": False,
            "smtp_error": str(reason or "smtp_failed")[:200],
            "message": f"Failed to deliver verification code to {parsed['email']}. Please verify the Gmail address and try again, or use 'Continue with Google' below.",
        }), 502

    # Stateless signed session fallback so OTP verification never fails across warm Vercel serverless nodes
    import hashlib
    session["pending_reg_otp"] = {
        "email": parsed["email"],
        "code_hash": hashlib.sha256(f"{parsed['email']}:{code}".encode("utf-8")).hexdigest(),
        "exp": int(time.time()) + 600,
    }

    return jsonify({
        "success": True,
        "message": f"6-digit verification code sent to {parsed['email']}. Check your Gmail Inbox or Spam folder.",
    })


@auth_bp.route("/api/auth/register", methods=["POST"])
def register_api():
    body = request.get_json(silent=True) or {}
    parsed, err = _validate_registration_fields(body)
    if err or not parsed:
        return jsonify({"success": False, "message": err or "Invalid registration details"}), 400

    code = (body.get("code") or body.get("otp") or "").strip()
    if not code:
        return jsonify({"success": False, "message": "Enter the 6-digit verification code sent to your Gmail."}), 400

    otp_ok = db.verify_and_consume_email_code(parsed["email"], code)
    if not otp_ok:
        # Check signed stateless session fallback (cross-lambda serverless safety)
        import hashlib
        pend = session.get("pending_reg_otp")
        if isinstance(pend, dict):
            expected_hash = hashlib.sha256(f"{parsed['email']}:{code}".encode("utf-8")).hexdigest()
            if (
                str(pend.get("email") or "").lower() == parsed["email"]
                and int(pend.get("exp") or 0) >= int(time.time())
                and hmac.compare_digest(str(pend.get("code_hash") or ""), expected_hash)
            ):
                otp_ok = True
    if not otp_ok:
        return jsonify({"success": False, "message": "Invalid or expired verification code. Request a new code."}), 400
    session.pop("pending_reg_otp", None)

    user = db.create_platform_user(
        username=parsed["username"],
        email=parsed["email"],
        password_hash=generate_password_hash(parsed["password"]),
        plain_password=parsed["password"],
        role="free_user",
        credits=50,
        plan="Free",
        display_name=parsed["full_name"],
        seller_api_enabled=0,
    )
    _sync_db_async()

    session.clear()
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["display_name"] = user.get("display_name") or user["username"]
    session["ap_user"] = user["username"]
    session["ap_role"] = user["role"]
    _stamp_fresh_login()

    return jsonify({
        "success": True,
        "message": "Gmail verified! Free Tier account created.",
        "redirect": "/dashboard",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "email": user.get("email") or "",
            "role": user["role"],
            "plan": user.get("plan", "Free"),
            "owner_id": user.get("owner_id", ""),
        },
    }), 201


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
    _stamp_fresh_login()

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
    _stamp_fresh_login()

    if request.is_json or request.headers.get("Accept") == "application/json":
        return jsonify({"success": True, "message": "Returned to superadmin", "redirect": "/dashboard"})
    return redirect(url_for("pages.dashboard_page"))


# ── Password Reset API ────────────────────────────────────────────────────────

@auth_bp.route("/api/auth/forgot-password", methods=["POST"])
def forgot_password_api():
    body = request.get_json(silent=True) or {}
    identifier = (body.get("identifier") or body.get("username") or body.get("email") or "").strip()
    if not identifier:
        return jsonify({"success": False, "message": "Enter your username or registered Gmail address"}), 400

    user = db.get_platform_user_by_username(identifier) or db.get_platform_user_by_email(identifier)
    if not user:
        return jsonify({"success": False, "message": "No account found with that username or Gmail"}), 404

    if user.get("role") == "superadmin":
        return jsonify({"success": False, "message": "Owner root account password cannot be reset publicly"}), 403

    code = db.create_password_reset_code(int(user["id"]), ttl_minutes=15)
    email = (user.get("email") or "").strip()
    sent, _reason = _send_reset_email(email, user["username"], code) if email else (False, "no_email")
    if sent:
        parts = email.split("@")
        masked = (parts[0][:2] + "***@" + parts[1]) if len(parts) == 2 else email
        return jsonify({
            "success": True,
            "mode": "email_otp",
            "username": user["username"],
            "has_email": True,
            "message": f"6-digit reset code sent to {masked}. Check your inbox and enter the code below.",
        })

    return jsonify({
        "success": True,
        "mode": "owner_id",
        "username": user["username"],
        "has_email": bool(email),
        "message": "Enter your Owner ID" + (" and registered Gmail" if email else "") + " to verify ownership and set a new password.",
    })


@auth_bp.route("/api/auth/reset-password", methods=["POST"])
def reset_password_api():
    body = request.get_json(silent=True) or {}
    identifier = (body.get("identifier") or body.get("username") or body.get("email") or "").strip()
    new_password = body.get("new_password") or ""
    otp_code = (body.get("otp_code") or "").strip()
    owner_id = (body.get("owner_id") or "").strip()
    verify_email = (body.get("verify_email") or body.get("email") or "").strip().lower()

    if not identifier or not new_password:
        return jsonify({"success": False, "message": "Account identifier and new password are required"}), 400
    if len(new_password) < 6:
        return jsonify({"success": False, "message": "New password must be at least 6 characters"}), 400

    user = db.get_platform_user_by_username(identifier) or db.get_platform_user_by_email(identifier)
    if not user:
        return jsonify({"success": False, "message": "Account not found"}), 404
    if user.get("role") == "superadmin":
        return jsonify({"success": False, "message": "Owner root account password cannot be reset publicly"}), 403

    verified = False
    if otp_code and db.verify_and_consume_password_reset_code(int(user["id"]), otp_code):
        verified = True
    elif owner_id:
        expected_oid = (user.get("owner_id") or "").strip().lower()
        user_email = (user.get("email") or "").strip().lower()
        oid_ok = bool(expected_oid) and owner_id.lower() == expected_oid
        email_ok = (not user_email) or (verify_email == user_email) or (identifier.lower() == user_email)
        if oid_ok and email_ok:
            verified = True

    if not verified:
        return jsonify({
            "success": False,
            "message": "Verification failed. Provide a valid 6-digit email OTP code or matching Owner ID + registered Gmail.",
        }), 400

    db.update_platform_user(
        int(user["id"]),
        password_hash=generate_password_hash(new_password),
        plain_password=new_password,
    )
    _sync_db_async()
    return jsonify({
        "success": True,
        "message": f"Password updated for '{user['username']}'. You can now sign in with your new password.",
    })


# ── OAuth Routes ──────────────────────────────────────────────────────────────

_CANONICAL_GOOGLE_CALLBACK = "https://www.eliteauth.online/auth/oauth/google/callback"
_CONSUMED_OAUTH_JTIS: set[str] = set()


def _oauth_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(cfg.SECRET_KEY, salt="elite-oauth-handoff-v1")


def _request_origin() -> str:
    scheme = "https" if (
        request.is_secure
        or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        or '"https"' in (request.headers.get("CF-Visitor") or "").lower()
    ) else request.scheme
    fwd_host = (request.headers.get("X-Forwarded-Host") or "").split(",")[0].strip()
    host = fwd_host or request.host
    return f"{scheme}://{host}".rstrip("/")


def _is_allowed_return_origin(origin: str) -> bool:
    o = (origin or "").strip().rstrip("/").lower()
    if not o:
        return False
    if o.startswith("https://") and o.endswith(".hf.space"):
        return True
    allowed = {
        "https://www.eliteauth.online",
        "https://eliteauth.online",
        "http://localhost:2011",
        "http://127.0.0.1:2011",
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "http://localhost:7860",
        "http://127.0.0.1:7860",
    }
    for c in getattr(cfg, "CORS_ORIGINS", []) or []:
        allowed.add(c.strip().rstrip("/").lower())
    return o in allowed


def _google_redirect_uri() -> str:
    override = _get_runtime_val("GOOGLE_REDIRECT_URI", "google_redirect_uri", "")
    if override:
        return override
    try:
        ctrl_uri = (db.get_owner_control_state().get("google_redirect_uri") or "").strip()
        if ctrl_uri:
            return ctrl_uri
    except Exception:
        pass
    origin = _request_origin()
    if "localhost" in origin or "127.0.0.1" in origin:
        return origin + url_for("auth_api.oauth_google_callback", _external=False)
    return _CANONICAL_GOOGLE_CALLBACK


@auth_bp.route("/auth/oauth/google")
def oauth_google():
    client_id, client_secret = _get_google_oauth_creds()
    if not client_id or not client_secret:
        return redirect(
            url_for("pages.login_page")
            + "?error="
            + quote_plus("Google Sign-In is not linked yet. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in server environment.")
        )
    ret_origin = _request_origin()
    if not _is_allowed_return_origin(ret_origin):
        ret_origin = "https://www.eliteauth.online"
    state = _oauth_serializer().dumps({"ret": ret_origin, "n": secrets.token_hex(8)})
    redirect_uri = _google_redirect_uri()
    google_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?client_id={quote_plus(client_id)}"
        f"&response_type=code&scope=openid%20email%20profile&prompt=select_account"
        f"&redirect_uri={quote_plus(redirect_uri)}"
        f"&state={quote_plus(state)}"
    )
    return redirect(google_url)


def _find_or_create_google_user(user_info: dict) -> tuple[dict | None, str | None]:
    """Match existing verified Google/email account or provision a Free Tier account."""
    email = (user_info.get("email") or "").strip().lower()
    verified_email = user_info.get("verified_email", user_info.get("email_verified", True))
    google_sub = str(user_info.get("id") or user_info.get("sub") or "").strip()
    name = (user_info.get("name") or (email.split("@")[0] if email else "User")).strip()
    picture = (user_info.get("picture") or "").strip()

    if not email or not verified_email:
        return None, "A verified Google Gmail account is required to register."

    user = None
    if google_sub:
        user = db.get_platform_user_by_oauth("google", google_sub)
    if not user:
        user = db.get_platform_user_by_email(email)
        if user and google_sub:
            db.link_platform_user_oauth(int(user["id"]), "google", google_sub, picture)
            user = db.get_platform_user_by_id(int(user["id"]))

    if not user:
        username = _unique_username_from_email(email, fallback="googleuser")
        pw = secrets.token_urlsafe(12)
        user = db.create_platform_user_oauth(
            provider="google",
            oauth_id=google_sub or email,
            username=username,
            email=email,
            display_name=name,
            avatar_url=picture,
            password_hash=generate_password_hash(pw),
            plain_password=pw,
        )
        _sync_db_async()

    if user.get("banned"):
        return None, "Account suspended: " + str(user.get("banned"))
    return user, None


@auth_bp.route("/auth/oauth/google/callback")
@auth_bp.route("/api/auth/oauth/google/callback")
def oauth_google_callback():
    client_id, client_secret = _get_google_oauth_creds()
    code = request.args.get("code")
    state = request.args.get("state") or ""

    ret_origin = ""
    if state:
        try:
            st_data = _oauth_serializer().loads(state, max_age=600)
            cand = (st_data.get("ret") or "").strip().rstrip("/")
            if _is_allowed_return_origin(cand):
                ret_origin = cand
        except (BadSignature, SignatureExpired):
            return redirect("https://www.eliteauth.online/login?error=" + quote_plus("Google Sign-In session expired. Please try again."))

    login_base = (ret_origin + "/login") if ret_origin else url_for("pages.login_page")
    if not code:
        return redirect(login_base + "?error=" + quote_plus("Google Sign-In was cancelled."))

    redirect_uri = _google_redirect_uri()
    token_url = "https://oauth2.googleapis.com/token"
    token_data = {
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code"
    }
    try:
        r = requests.post(token_url, data=token_data, timeout=12)
        tokens = r.json()
        token = tokens.get("access_token")
        if not token:
            err_desc = tokens.get("error_description") or tokens.get("error") or "Failed to obtain Google token"
            return redirect(login_base + "?error=" + quote_plus(str(err_desc)))

        userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
        user_info = requests.get(userinfo_url, headers={"Authorization": f"Bearer {token}"}, timeout=12).json()
        user, err = _find_or_create_google_user(user_info)
        if err or not user:
            return redirect(login_base + "?error=" + quote_plus(err or "Google login failed"))

        cur_origin = _request_origin()
        if ret_origin and ret_origin.lower() != cur_origin.lower():
            handoff = _oauth_serializer().dumps({"uid": int(user["id"]), "jti": secrets.token_hex(12)})
            return redirect(f"{ret_origin}/auth/oauth/complete?token={quote_plus(handoff)}")

        owner_pol = db.get_owner_control_state()
        if owner_pol.get("maintenance_mode") != "off" and user.get("role") != "superadmin":
            return redirect(login_base + "?error=" + quote_plus("Platform is currently under maintenance (Owner access only)."))

        if int(user.get("totp_enabled") or 0) == 1 and (user.get("totp_secret") or "").strip():
            mfa_tok = _make_mfa_token(int(user["id"]))
            return redirect(login_base + "?mfa_token=" + quote_plus(mfa_tok))

        _establish_platform_session(user)

        return redirect(url_for("pages.dashboard_page"))
    except Exception as e:
        return redirect(login_base + "?error=" + quote_plus(str(e)))


@auth_bp.route("/auth/oauth/complete")
def oauth_complete_handoff():
    """Establish session cookie on the originating domain (e.g. www.eliteauth.online) using single-use signed handoff."""
    token = (request.args.get("token") or "").strip()
    if not token:
        return redirect(url_for("pages.login_page") + "?error=" + quote_plus("Missing OAuth handoff token."))
    try:
        data = _oauth_serializer().loads(token, max_age=90)
    except (BadSignature, SignatureExpired):
        return redirect(url_for("pages.login_page") + "?error=" + quote_plus("Login handoff expired. Please try Google Sign-In again."))

    jti = str(data.get("jti") or "")
    uid = int(data.get("uid") or 0)
    if not jti or not uid or jti in _CONSUMED_OAUTH_JTIS:
        return redirect(url_for("pages.login_page") + "?error=" + quote_plus("Login token already used."))
    if len(_CONSUMED_OAUTH_JTIS) > 2000:
        _CONSUMED_OAUTH_JTIS.clear()
    _CONSUMED_OAUTH_JTIS.add(jti)

    user = db.get_platform_user_by_id(uid)
    if not user or user.get("banned"):
        return redirect(url_for("pages.login_page") + "?error=" + quote_plus("Account not available."))

    owner_pol = db.get_owner_control_state()
    if owner_pol.get("maintenance_mode") != "off" and user.get("role") != "superadmin":
        return redirect(url_for("pages.home_page"))

    if int(user.get("totp_enabled") or 0) == 1 and (user.get("totp_secret") or "").strip():
        mfa_tok = _make_mfa_token(int(user["id"]))
        return redirect(url_for("pages.login_page") + "?mfa_token=" + quote_plus(mfa_tok))

    _establish_platform_session(user)
    return redirect(url_for("pages.dashboard_page"))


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

        if int(user.get("totp_enabled") or 0) == 1 and (user.get("totp_secret") or "").strip():
            mfa_tok = _make_mfa_token(int(user["id"]))
            return redirect(url_for("pages.login_page") + "?mfa_token=" + quote_plus(mfa_tok))

        _establish_platform_session(user)

        return redirect(url_for("pages.dashboard_page"))
    except Exception as e:
        return redirect(url_for("pages.login_page") + "?error=" + str(e))
