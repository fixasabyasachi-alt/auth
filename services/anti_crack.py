"""
ELITE AUTH — Anti-Crack, Anti-Debug & Automatic Key/HWID Blacklist Engine.

Provides curated cracker/debugger/sniffer/dumper signatures, server-side
auto-banning (HWID + IP + Username + License Key revocation), incident logging,
and instant Discord Webhook + Telegram Bot alerting.
"""

from __future__ import annotations

from database import db
from services import webhook_service

DEFAULT_SIGNATURE_CATEGORIES: dict[str, list[str]] = {
    "Debuggers & Disassemblers": [
        "ida", "ida64", "idaq", "idaq64", "idaw", "idaw64", "idag", "idag64",
        "x64dbg", "x32dbg", "x96dbg", "ollydbg", "windbg", "dbgview", "dbgview64",
        "ghidra", "ghidrarun", "binaryninja", "radare2", "r2", "cutter", "edb",
        "immunitydebugger", "dnspy", "dnspy-x86", "dnspyex", "ilspy", "dotpeek",
        "justdecompile", "de4dot", "netreactor", "confuserex", "megadumper",
        "extremedumper", "extreme_dumper", "scylla", "scylla_x64", "scylla_x86",
        "lordpe", "pe-bear", "detectiteasy", "die", "pestudio", "cff explorer",
        "cffexplorer", "hiew", "peid", "exeinfope", "resourcehacker", "apimonitor",
        "apimonitor-x64", "apimonitor-x86", "vehdebug",
    ],
    "Memory Editors & Process Dumpers": [
        "cheatengine", "cheatengine-x86_64", "cheatengine-i386",
        "cheatengine-x86_64-sse4-avx2", "ceserver", "processhacker",
        "processhacker2", "systeminformer", "procexp", "procexp64", "procmon",
        "procmon64", "artmoney", "reclass", "reclass.net", "ksdumper", "hxd",
        "010editor", "memoryview", "crysearch", "scanmem", "extremeinjector",
        "xenos", "xenos64", "kdmapper", "drvmap",
    ],
    "HTTP / SSL Sniffers & KeyAuth Emulators": [
        "httpdebugger", "httpdebuggerui", "httpdebuggerpro", "httpdebuggersvc",
        "fiddler", "fiddlerclassic", "fiddlereverywhere", "charles", "wireshark",
        "tshark", "dumpcap", "mitmproxy", "mitmdump", "mitmweb", "burpsuite",
        "proxifier", "proxyman", "httpcanary", "httpanalyzer", "smartsniff",
        "reqable", "httptoolkit", "networkminer", "tcpview", "tcpview64",
        "smsniff", "rawcap", "keyauthemu", "keyauth-emu", "keyauthpatcher",
    ],
    "Anti-Anti-Debug Drivers & Sandboxes": [
        "titanhide", "scyllahide", "hyperhide", "sharpod", "airhv",
        "dbk64", "dbk32", "cedriver", "kprocesshacker", "sandboxie",
        "sbiectrl", "sandboxierpcss",
    ],
}

DEFAULT_CRACKER_SIGNATURES: list[str] = sorted(
    {s.lower().strip() for items in DEFAULT_SIGNATURE_CATEGORIES.values() for s in items if s.strip()}
)

DEFAULT_KERNEL_DRIVERS: list[str] = [
    r"\\.\TitanHide",
    r"\\.\ScyllaHide",
    r"\\.\HyperHide",
    r"\\.\SharpOD",
    r"\\.\KProcessHacker2",
    r"\\.\KProcessHacker3",
    r"\\.\DBKProcList64",
    r"\\.\CEDRIVER73",
    r"\\.\HttpDebuggerDrv",
    r"\\.\PROCMON24",
]

DEFAULT_WINDOW_KEYWORDS: list[str] = [
    "ida pro", "ida -", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
    "http debugger", "fiddler", "wireshark", "charles proxy",
    "process hacker", "system informer", "dnspy", "ilspy", "dotpeek",
    "burp suite", "scylla", "ghidra", "binary ninja", "reclass",
    "http toolkit", "detect it easy", "pe-bear", "hxd", "reqable",
    "proxyman", "mitmproxy", "keyauth emu", "api monitor",
]

DEFAULT_INJECTED_MODULES: list[str] = [
    "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
    "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
    "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
    "api_log", "dir_watch", "snxhk", "vmcheck", "cmdvrt32", "cmdvrt64",
]


def parse_custom_signatures(raw: str) -> list[str]:
    if not raw:
        return []
    out = []
    for part in raw.replace("\r", "\n").replace(";", ",").replace("\n", ",").split(","):
        tok = part.strip().lower()
        if tok.endswith(".exe"):
            tok = tok[:-4].strip()
        if tok and tok not in out:
            out.append(tok)
    return out


def get_app_anti_crack_config(app_row: dict) -> dict:
    enabled = bool(int(app_row.get("anti_crack_enabled") if app_row.get("anti_crack_enabled") is not None else 1))
    auto_ban = bool(int(app_row.get("anti_crack_auto_ban") if app_row.get("anti_crack_auto_ban") is not None else 1))
    custom_raw = (app_row.get("anti_crack_custom_tools") or "").strip()
    global_raw = (db.get_setting("global_anti_crack_custom_tools", "") or "").strip()
    custom_list = parse_custom_signatures(custom_raw)
    global_list = parse_custom_signatures(global_raw)
    merged = sorted(set(DEFAULT_CRACKER_SIGNATURES) | set(global_list) | set(custom_list))
    return {
        "enabled": enabled,
        "auto_ban": auto_ban,
        "custom_tools": custom_raw,
        "global_custom_tools": global_raw,
        "custom_list": custom_list,
        "signatures": merged,
        "window_keywords": DEFAULT_WINDOW_KEYWORDS,
        "kernel_drivers": DEFAULT_KERNEL_DRIVERS,
        "injected_modules": DEFAULT_INJECTED_MODULES,
    }


def handle_crack_detection(
    *,
    app_row: dict,
    detected_tool: str,
    detection_type: str = "process",
    username: str = "",
    license_key: str = "",
    hwid: str = "",
    ip: str = "",
) -> dict:
    """Auto-blacklist HWID, IP, Username, revoke License Key, log incident & fire alerts."""
    owner_uid = int(app_row["owner_user_id"])
    app_id = int(app_row["id"])
    app_name = app_row.get("name") or f"App #{app_id}"
    tool = (detected_tool or "Unknown Cracker Tool").strip()[:120]
    dtype = (detection_type or "process").strip().lower()[:40]
    uname = (username or "").strip()
    lkey = (license_key or "").strip()
    hw = (hwid or "").strip()
    cip = (ip or "").strip()

    cfg = get_app_anti_crack_config(app_row)
    reason = f"Anti-Crack Auto-Ban: Detected '{tool}' ({dtype})"
    actions: list[str] = []

    if cfg["auto_ban"]:
        # 1. Auto-blacklist HWID, IP, and Username in app_access_rules (avoid duplicate spam)
        existing_rules = db.list_access_rules(owner_uid, "superadmin", app_id)
        existing_set = {
            (r["rule_mode"], r["target_type"], (r["target_value"] or "").strip().lower())
            for r in existing_rules
        }
        for ttype, tval in (("hwid", hw), ("ip", cip), ("username", uname)):
            if not tval or tval.lower() in ("none", "unknown", "default_hwid", "127.0.0.1"):
                continue
            key_tup = ("blacklist", ttype, tval.lower())
            if key_tup not in existing_set:
                db.create_access_rule(
                    owner_user_id=owner_uid,
                    application_id=app_id,
                    rule_mode="blacklist",
                    target_type=ttype,
                    target_value=tval,
                    reason=reason,
                )
                existing_set.add(key_tup)
            actions.append(f"BLACKLIST_{ttype.upper()}")

        # 2. Ban matching user credentials (by username or HWID)
        banned_users = db.ban_credentials_by_target(app_id, username=uname, hwid=hw, reason=reason)
        if banned_users:
            actions.append(f"BANNED_USER({banned_users})")

        # 3. Revoke / blacklist matching license key (by explicit key or used_by username)
        revoked_keys = db.revoke_license_keys_by_target(owner_uid, app_id, key_value=lkey, username=uname, reason=reason)
        if revoked_keys:
            actions.append(f"REVOKED_KEY({revoked_keys})")

    action_str = ", ".join(actions) if actions else "LOGGED_ONLY"

    log_row = db.log_anti_crack_event(
        owner_user_id=owner_uid,
        application_id=app_id,
        username=uname,
        license_key=lkey,
        hwid=hw,
        ip=cip,
        detected_tool=tool,
        detection_type=dtype,
        action_taken=action_str,
    )

    # Fire live Discord Webhook + Telegram Bot Ban alert + Owner-Only Global Crack Alert
    try:
        webhook_service.dispatch(
            app_id,
            "ban",
            app_name=app_name,
            username=uname or lkey or "Unknown",
            hwid=hw,
            ip=cip,
            extra=f"🛡️ ANTI-CRACK ALERT: Detected '{tool}' ({dtype}) | Action: {action_str}",
        )
    except Exception:
        pass

    owner_policy = {}
    try:
        owner_policy = db.get_owner_control_state()
    except Exception:
        owner_policy = {}

    alert_title = (owner_policy.get("global_crack_alert_title") or "ELITE SHIELD INTRUSION DETECTED").strip()
    notice_tpl = (owner_policy.get("global_crack_client_notice") or "").strip()
    if notice_tpl:
        try:
            custom_notice = (
                notice_tpl
                .replace("{app}", str(app_name))
                .replace("{tool}", str(tool))
                .replace("{type}", str(dtype))
                .replace("{user}", str(uname or "Guest"))
                .replace("{key}", str(lkey or "N/A"))
                .replace("{hwid}", str(hw or "N/A"))
                .replace("{ip}", str(cip or "N/A"))
            )
        except Exception:
            custom_notice = f"{alert_title}: {reason}"
    else:
        custom_notice = f"{alert_title}: Detected '{tool}' ({dtype}). HWID, IP, and License Key permanently blacklisted."

    global_wh = (owner_policy.get("global_crack_webhook_url") or "").strip()
    if global_wh:
        try:
            import requests as _req, threading as _th
            from services import security as _sec
            if _sec.is_safe_webhook_url(global_wh):
                payload = {
                    "username": "ELITE SHIELD Owner Monitor",
                    "content": f"**{alert_title}** — `{app_name}` (`{tool}` / `{dtype}`)",
                    "embeds": [{
                        "title": alert_title,
                        "description": custom_notice,
                        "color": 15672124,
                        "fields": [
                            {"name": "Application", "value": str(app_name), "inline": True},
                            {"name": "Detected Tool", "value": f"`{tool}` ({dtype})", "inline": True},
                            {"name": "Action Taken", "value": str(action_str), "inline": True},
                            {"name": "User / Key", "value": f"{uname or '—'} / `{lkey or '—'}`", "inline": False},
                            {"name": "HWID / IP", "value": f"`{hw or '—'}` · `{cip or '—'}`", "inline": False},
                        ],
                    }],
                }
                def _send_owner_wh():
                    try:
                        _req.post(global_wh, json=payload, timeout=5)
                    except Exception:
                        pass
                _th.Thread(target=_send_owner_wh, daemon=True).start()
        except Exception:
            pass

    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass

    return {
        "banned": cfg["auto_ban"],
        "action_taken": action_str,
        "reason": reason,
        "alert_title": alert_title,
        "custom_notice": custom_notice,
        "log": log_row,
    }
