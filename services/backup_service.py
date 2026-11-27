"""Service to create zip backups of the data directory and send to Discord Webhook."""

import os
import zipfile
import io
import requests
from datetime import datetime

# Discord Webhook URL provided by user
WEBHOOK_URL = "https://discordapp.com/api/webhooks/1523353398878142678/XAzN7O4yT4woUSabejeK1wFvucOtnXOpRyyix7b2iD4swSBDDsjlZGgOAOMWFH_zpLMy"


def create_data_zip() -> io.BytesIO:
    """Zip all files inside the data/ directory and return as an in-memory BytesIO buffer."""
    zip_buffer = io.BytesIO()
    # Absolute path to the data directory (adjacent to services)
    data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for root, _, files in os.walk(data_dir):
            for file in files:
                # Do not zip temporary files or lock files
                if file.endswith((".tmp", ".lock")):
                    continue
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, data_dir)
                try:
                    with open(file_path, "rb") as f:
                        zip_file.writestr(arcname, f.read())
                except Exception as e:
                    print(f"[Backup] Error reading file {file_path}: {e}")

    zip_buffer.seek(0)
    return zip_buffer


def send_backup_to_discord():
    """Compress system data and post it to the Discord Webhook URL."""
    try:
        zip_buffer = create_data_zip()
        timestamp = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"syndex_backup_{timestamp}.zip"

        files = {
            "file": (filename, zip_buffer, "application/zip")
        }

        payload = {
            "content": (
                f"📅 **SynDex System Backup**\n"
                f"Time: `{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}`\n"
                f"Includes SQLite databases, client records, products, and visitor logs. **No data was deleted.**"
            )
        }

        response = requests.post(WEBHOOK_URL, data=payload, files=files, timeout=30)
        if response.status_code in (200, 204):
            return True, "Backup sent to Discord successfully."
        else:
            return False, f"Webhook responded with code {response.status_code}: {response.text}"
    except Exception as e:
        return False, str(e)
