"""
SynDex Auth Platform - Files Hosting & Direct Raw Loader Downloads
Upload DLLs, EXEs, configs, or loaders and get direct raw download links
compatible with C++, C#, Python, curl, and loaders just like GitHub.
"""

import os
import secrets
from werkzeug.utils import secure_filename
from flask import Blueprint, jsonify, request, send_file

from config import UPLOAD_FOLDER
from database import db
from routes.platform_api import _platform_user

files_bp = Blueprint("files_bp", __name__)


def _format_size(size_bytes: int) -> str:
    """Format file size into human readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def _enrich_file(file_dict: dict) -> dict:
    """Enrich file dictionary with complete URLs and formatted metadata."""
    base_url = request.host_url.rstrip("/")
    file_id = file_dict["file_id"]
    filename = file_dict["filename"]
    
    file_dict["formatted_size"] = _format_size(int(file_dict.get("file_size") or 0))
    file_dict["download_url"] = f"{base_url}/files/download/{file_id}/{filename}"
    file_dict["short_url"] = f"{base_url}/files/download/{file_id}"
    file_dict["raw_url"] = f"{base_url}/raw/{file_id}/{filename}"
    
    # Extension info
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    file_dict["extension"] = ext.upper() if ext else "FILE"
    
    return file_dict


# ── Management APIs ──────────────────────────────────────────────────────────

@files_bp.route("/api/auth-platform/files", methods=["GET"])
@files_bp.route("/files", methods=["GET"])
def list_all_files():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    role = user.get("role", "free_user")
    sub = db.evaluate_user_subscription(user["id"], auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("file_management_active")):
        return jsonify({
            "success": True,
            "files_locked": True,
            "files": [],
            "message": "File Management is not included in Free Trial. Upgrade to Developer Plan (₹150/30d) or Seller Plan (₹399/30d) to unlock Files.",
        })
    
    app_id = request.args.get("application_id")
    if app_id:
        try:
            app_id_int = int(app_id)
            raw_files = db.list_app_files(app_id_int)
        except Exception:
            raw_files = []
    else:
        raw_files = db.list_user_files(user["id"], role)
    
    files = [_enrich_file(f) for f in raw_files]
    return jsonify({"success": True, "files_locked": False, "files": files})


@files_bp.route("/api/auth-platform/files/upload", methods=["POST"])
@files_bp.route("/files/upload", methods=["POST"])
def upload_file_direct():
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    role = user.get("role", "free_user")
    sub = db.evaluate_user_subscription(user["id"], auto_pause=True)
    if role != "superadmin" and (sub.get("is_expired") or not sub.get("file_management_active")):
        return jsonify({
            "success": False,
            "files_locked": True,
            "message": "File Management requires Developer Plan (₹150/30d) or Seller Plan (₹399/30d).",
        }), 403
    
    app_id_str = request.form.get("application_id") or request.form.get("app_id")
    if not app_id_str:
        user_apps = db.list_applications(user["id"], user.get("role", "free_user"))
        if not user_apps:
            return jsonify({"success": False, "message": "Please create an application first"}), 400
        app_id = user_apps[0]["id"]
    else:
        try:
            app_id = int(app_id_str)
        except Exception:
            return jsonify({"success": False, "message": "Invalid application ID"}), 400
    
    return upload_file(app_id)


@files_bp.route("/api/auth-platform/applications/<int:app_id>/files", methods=["GET"])
@files_bp.route("/applications/<int:app_id>/files", methods=["GET"])
def list_files(app_id: int):
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    
    app_row = db.get_application(app_id)
    if not app_row:
        return jsonify({"success": False, "message": "Application not found"}), 404
    
    if user["role"] != "superadmin" and app_row["owner_user_id"] != user["id"]:
        return jsonify({"success": False, "message": "Access denied"}), 403
    
    raw_files = db.list_app_files(app_id)
    files = [_enrich_file(f) for f in raw_files]
    return jsonify({"success": True, "files": files})


@files_bp.route("/api/auth-platform/applications/<int:app_id>/files", methods=["POST"])
@files_bp.route("/applications/<int:app_id>/files", methods=["POST"])
def upload_file(app_id: int):
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    
    app_row = db.get_application(app_id)
    if not app_row:
        return jsonify({"success": False, "message": "Application not found"}), 404
    
    if user["role"] != "superadmin" and app_row["owner_user_id"] != user["id"]:
        return jsonify({"success": False, "message": "Access denied"}), 403
    
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file uploaded"}), 400
    
    uploaded_file = request.files["file"]
    if not uploaded_file or not uploaded_file.filename:
        return jsonify({"success": False, "message": "No selected file"}), 400
    
    original_filename = (request.form.get("custom_name") or uploaded_file.filename).strip()
    safe_name = secure_filename(original_filename) or "payload.bin"
    
    # Generate unique file identifier
    custom_file_id = (request.form.get("file_id") or "").strip()
    if custom_file_id:
        # validate alphanumeric and underscore/dash
        import re
        custom_file_id = re.sub(r"[^a-zA-Z0-9_-]", "", custom_file_id)
    
    if not custom_file_id:
        custom_file_id = f"f_{secrets.token_hex(6)}"
    
    # Check if file_id exists
    existing = db.get_app_file_by_file_id(custom_file_id)
    if existing:
        custom_file_id = f"{custom_file_id}_{secrets.token_hex(3)}"
    
    # Save file to storage
    stored_filename = f"{app_id}_{secrets.token_hex(8)}_{safe_name}"
    save_path = os.path.join(UPLOAD_FOLDER, stored_filename)
    uploaded_file.save(save_path)
    
    file_size = os.path.getsize(save_path)
    file_type = uploaded_file.content_type or ""
    
    file_record = db.create_app_file(
        owner_user_id=app_row["owner_user_id"],
        application_id=app_id,
        filename=original_filename,
        stored_filename=stored_filename,
        file_size=file_size,
        file_type=file_type,
        file_id=custom_file_id,
        is_public=1,
    )
    
    enriched = _enrich_file(file_record)
    return jsonify({
        "success": True,
        "message": f"'{original_filename}' uploaded successfully!",
        "file": enriched,
    })


@files_bp.route("/api/auth-platform/files/<int:file_id_num>", methods=["DELETE"])
@files_bp.route("/files/<int:file_id_num>", methods=["DELETE"])
def delete_file(file_id_num: int):
    user = _platform_user()
    if not user:
        return jsonify({"success": False, "message": "Authentication required"}), 401
    
    file_row = db.get_app_file_by_id(file_id_num)
    if not file_row:
        return jsonify({"success": False, "message": "File not found"}), 404
    
    app_row = db.get_application(file_row["application_id"])
    if not app_row:
        return jsonify({"success": False, "message": "Application not found"}), 404
    
    if user["role"] != "superadmin" and app_row["owner_user_id"] != user["id"]:
        return jsonify({"success": False, "message": "Access denied"}), 403
    
    # Remove physical file
    stored_name = file_row.get("stored_filename")
    if stored_name:
        disk_path = os.path.join(UPLOAD_FOLDER, stored_name)
        if os.path.isfile(disk_path):
            try:
                os.remove(disk_path)
            except Exception:
                pass
    
    db.delete_app_file(file_id_num)
    return jsonify({"success": True, "message": "File deleted successfully"})


# ── Direct Raw Download Endpoints (High Speed, Loader & GitHub style) ────────

@files_bp.route("/files/download/<file_id>", methods=["GET"])
@files_bp.route("/files/download/<file_id>/<path:filename>", methods=["GET"])
@files_bp.route("/files/raw/<file_id>", methods=["GET"])
@files_bp.route("/files/raw/<file_id>/<path:filename>", methods=["GET"])
@files_bp.route("/raw/<file_id>/<path:filename>", methods=["GET"])
@files_bp.route("/api/v1/files/<file_id>/download", methods=["GET"])
def direct_download(file_id: str, filename=None):
    """
    Direct raw download endpoint.
    Serves the exact binary file (DLL, EXE, ZIP, etc.) directly with no HTML,
    making it 100% compatible with C++ (URLDownloadToFileA), C# (WebClient),
    Python (requests), curl, PowerShell, and custom loaders.
    """
    file_row = db.get_app_file_by_file_id(file_id)
    if not file_row:
        return jsonify({"success": False, "message": "File not found"}), 404
    
    stored_name = file_row.get("stored_filename")
    if not stored_name:
        return jsonify({"success": False, "message": "File metadata invalid"}), 404
    
    disk_path = os.path.join(UPLOAD_FOLDER, stored_name)
    if not os.path.isfile(disk_path):
        return jsonify({"success": False, "message": "File not found on storage"}), 404
    
    try:
        db.increment_file_downloads(file_id)
    except Exception:
        pass
    
    download_filename = file_row.get("filename") or "download.bin"
    mime = file_row.get("file_type") or "application/octet-stream"
    
    return send_file(
        disk_path,
        as_attachment=True,
        download_name=download_filename,
        mimetype=mime,
        max_age=0,
    )
