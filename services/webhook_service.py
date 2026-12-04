"""
Per-application Discord webhook logging.

Each application owns its own webhook list. When a user of that application
logs in / registers / uses a key, the event is posted to every active webhook
that subscribed to that event. Webhooks persist until the user deletes them.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Optional

import requests

from database import db

log = logging.getLogger("elite.webhooks")

EVENT_TITLES = {
    "login": "A User Login",
    "register": "A User Register",
    "keyuse": "A License Key Used",
    "ban": "A User Banned",
    "unban": "A User Unbanned",
    "expire": "A License Expired",
    "logout": "A User Logout",
    "test": "Webhook Test",
}
EVENT_COLORS = {
    "login": 0x22C55E,
    "register": 0x8B5CF6,
    "keyuse": 0xF59E0B,
    "ban": 0xEF4444,
    "unban": 0x22C55E,
    "expire": 0xF97316,
    "logout": 0x64748B,
    "test": 0x8B5CF6,
}

_DATE_FORMATS = ("%d/%m/%Y", "%d/%m/%Y, %H:%M", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S")


def _parse_expiry(value: str | None):
    if not value:
        return None
    raw = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def expiry_text(value: str | None) -> str:
    dt = _parse_expiry(value)
    if not dt:
        return "Lifetime / No expiry"
    days = (dt.date() - datetime.now(timezone.utc).date()).days
    if days < 0:
        return f"{dt.strftime('%Y-%m-%d')} (expired {abs(days)} days ago)"
    return f"{dt.strftime('%Y-%m-%d')} ({days} days remaining)"


def build_payload(event: str, *, app_name: str, username: str, hwid: str,
                  expiry: str = "", ip: str = "", user_agent: str = "",
                  extra: Optional[str] = None, app_counts: Optional[dict] = None) -> dict:
    title = EVENT_TITLES.get(event, f"A User {event.title()}")
    fields = [
        {"name": "🌿 APP NAME", "value": f"**{app_name or 'Unknown App'}**", "inline": False},
        {"name": "👤 username", "value": f"`{username or 'unknown'}`", "inline": True},
        {"name": "🛠 HWID", "value": f"`{hwid or 'none'}`", "inline": False},
        {"name": "💫 Expiry date", "value": expiry_text(expiry), "inline": False},
    ]
    if extra and event == "test":
        fields.append({"name": "📄 Details", "value": str(extra)[:1000], "inline": False})

    return {
        "username": "ELITE AUTH",
        "embeds": [{
            "title": title,
            "color": EVENT_COLORS.get(event, 0x22C55E),
            "fields": fields,
            "footer": {"text": "ELITE AUTH • Login Log"},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    }


def _post_webhook(url: str, payload: dict) -> bool:
    try:
        resp = requests.post(url, json=payload, timeout=8)
        if resp.status_code >= 400:
            log.warning("webhook %s returned %s: %s", url, resp.status_code, resp.text[:200])
            return False
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("webhook delivery failed: %s", exc)
        return False


def _deliver(webhooks: list[dict], payload: dict) -> None:
    for wh in webhooks:
        ok = _post_webhook(wh["url"], payload)
        if ok:
            try:
                db.touch_webhook(int(wh["id"]))
            except Exception:  # noqa: BLE001
                pass


def _deliver_telegram(application_id: int, event: str, app_name: str, username: str, hwid: str, ip: str, extra: str, app_counts: Optional[dict] = None) -> None:
    try:
        app_row = db.get_application(int(application_id))
        if not app_row:
            return
        owner_uid = int(app_row["owner_user_id"])
        sub = db.evaluate_user_subscription(owner_uid, auto_pause=False)
        if sub.get("is_expired") or not sub.get("telegram_bot_active"):
            return
        conf = db.get_telegram_bot_config(owner_uid)
        if not int(conf.get("is_enabled") or 0):
            return
        tok = (conf.get("bot_token") or "").strip()
        chat_id = (conf.get("chat_id") or "").strip()
        if not tok or not chat_id:
            return
        if event == "login" and not int(conf.get("notify_login", 1)):
            return
        if event in ("register", "keyuse") and not int(conf.get("notify_register", 1)):
            return
        if event in ("ban", "unban") and not int(conf.get("notify_ban", 1)):
            return
        title = EVENT_TITLES.get(event, event.title())
        lines = [
            f"🔔 ELITE AUTH — {title}",
            f"App: {app_name or app_row.get('name', 'App')}",
            f"User: {username or 'Unknown'}",
        ]
        if hwid:
            lines.append(f"HWID: {hwid[:36]}")
        if extra:
            lines.append(f"Note: {extra}")
        requests.post(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            json={"chat_id": chat_id, "text": "\n".join(lines)},
            timeout=6,
        )
    except Exception:
        pass


def dispatch(application_id: int, event: str, *, app_name: str = "", username: str = "",
             hwid: str = "", expiry: str = "", ip: str = "", user_agent: str = "",
             extra: str = "") -> None:
    """Queue a webhook (Login-only) & Telegram alert event."""
    from config import IS_VERCEL
    threads = []
    # Telegram Bot alert if Seller/Owner has it enabled
    t_tg = threading.Thread(
        target=_deliver_telegram,
        args=(application_id, event, app_name, username, hwid, "", extra, None),
        daemon=True,
    )
    t_tg.start()
    threads.append(t_tg)
    # Discord Webhooks: strictly ONLY Login logs (ignore register, keyuse, ban, logout, etc.)
    if (event or "").strip().lower() == "login":
        try:
            hooks = list(db.list_active_webhooks_for_app(int(application_id)))
        except Exception as exc:  # noqa: BLE001
            log.warning("webhook lookup failed: %s", exc)
            hooks = []
        if hooks:
            payload = build_payload("login", app_name=app_name, username=username, hwid=hwid, expiry=expiry)
            t_wh = threading.Thread(target=_deliver, args=(hooks, payload), daemon=True)
            t_wh.start()
            threads.append(t_wh)
    if IS_VERCEL:
        # On Vercel serverless, wait briefly so outgoing webhook/Telegram requests complete before freeze
        for t in threads:
            t.join(timeout=2.5)


def send_test(webhook_id: int, app_name: str = "Test Application") -> bool:
    wh = db.get_webhook(webhook_id)
    if not wh:
        return False
    payload = build_payload(
        "test", app_name=app_name, username="test_user",
        hwid="TEST-HWID-0000", expiry="2099-12-31",
        extra="Ye ek test log hai. Webhook sahi kaam kar raha hai.",
    )
    try:
        ok = _post_webhook(wh["url"], payload)
        if ok:
            db.touch_webhook(webhook_id)
        return ok
    except Exception:  # noqa: BLE001
        return False
