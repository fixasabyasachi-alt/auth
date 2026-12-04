"""SDK generator for multiple programming languages — Pure Single File SDKs."""
from __future__ import annotations

import io
import zipfile

try:
    from config import PUBLIC_BASE_URL as _PUBLIC_BASE_URL
except Exception:
    _PUBLIC_BASE_URL = ""

LEGACY_BASE_URL = "https://auth.excheatsofficial.xyz"


def _apply_base_url(content: str, base_url: str | None) -> str:
    """Swap the legacy production domain with this deployment's public URL."""
    base = (base_url or _PUBLIC_BASE_URL or "").rstrip("/")
    if base:
        content = content.replace(LEGACY_BASE_URL, base)
    return content


SDK_TEMPLATES: dict[str, dict[str, str]] = {
    "python": {
        "elite.py": r'''"""ELITE Auth SDK for Python — ELITE SHIELD v2.5 (HMAC-SHA256 Zero-Secret Challenge-Response + Anti-Crack/Anti-Debug/Anti-MITM)."""
import requests
import hashlib
import hmac
import secrets
import platform
import subprocess
import sys
import os
import ctypes
import threading
import time
import urllib.parse

class api:
    _DEFAULT_CRACKER_PROCS = [
        "ida", "ida64", "idaq", "idaq64", "idaw", "idaw64", "idag", "idag64",
        "x64dbg", "x32dbg", "x96dbg", "ollydbg", "windbg", "immunitydebugger",
        "ghidra", "radare2", "r2", "cutter", "binaryninja", "edb",
        "cheatengine", "cheatengine-x86_64", "cheatengine-i386", "ceserver",
        "processhacker", "systeminformer", "procmon", "procmon64", "procexp",
        "procexp64", "apimonitor", "dnspy", "ilspy", "dotpeek", "justdecompile",
        "scylla", "scylla_x64", "scylla_x86", "lordpe", "pe-bear", "pestudio",
        "die", "detectiteasy", "hxd", "reclass", "extremeinjector", "xenos",
        "httpdebugger", "httpdebuggerui", "httpdebuggerpro", "httpdebuggersvc",
        "fiddler", "fiddlereverywhere", "charles", "wireshark", "tshark", "burpsuite",
        "mitmproxy", "mitmdump", "proxifier", "proxyman", "reqable", "rawcap",
        "networkminer", "keyauthemu", "keyauthcrack", "authbypass",
        "titanhide", "hyperhide", "scyllahide", "sharpod", "sbiectrl", "sandboxierpcss",
        "frida", "frida-server", "ghinjector", "ksdumper", "megadumper",
    ]
    _DEFAULT_WINDOW_KEYWORDS = [
        "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
        "http debugger", "fiddler", "wireshark", "process hacker",
        "system informer", "dnspy", "ghidra", "burp suite", "scylla",
        "charles proxy", "mitmproxy", "reqable", "proxyman",
    ]
    _DEFAULT_KERNEL_DRIVERS = [
        r"\\.\TitanHide", r"\\.\ScyllaHide", r"\\.\HyperHide", r"\\.\SharpOD",
        r"\\.\KProcessHacker2", r"\\.\KProcessHacker3", r"\\.\DBKProcList64",
        r"\\.\CEDRIVER73", r"\\.\HttpDebuggerDrv", r"\\.\PROCMON24",
    ]

    def __init__(
        self,
        name: str,
        ownerid: str,
        version: str,
        base_url: str = "https://auth.excheatsofficial.xyz",
        secret: str = "YOUR_APP_SECRET_HERE",
    ):
        if len(ownerid) != 10:
            print("Invalid OwnerID — must be 10 chars")
            sys.exit(1)
        self.name = name
        self.ownerid = ownerid
        self.version = version
        self.base_url = base_url.rstrip("/")
        raw_secret = (secret or "").strip()
        self.secret = "" if raw_secret in ("", "YOUR_APP_" + "SECRET_HERE") else raw_secret
        self.sessionid = None
        self.initialized = False
        self._anti_crack_enabled = True
        self._anti_crack_auto_ban = True
        self._cracker_signatures = list(self._DEFAULT_CRACKER_PROCS)
        self._window_keywords = list(self._DEFAULT_WINDOW_KEYWORDS)
        self._kernel_drivers = list(self._DEFAULT_KERNEL_DRIVERS)
        self._last_username = ""
        self._last_key = ""
        self._watchdog_started = False

        # Dedicated TLS-enforced HTTP session immune to system/env MITM proxies
        self._http = requests.Session()
        self._http.trust_env = False
        self._http.verify = True

        self.user_data = self.UserDataClass()
        self.response = self.ResponseClass()
        self.app_data = self.AppDataClass()

    class UserDataClass:
        def __init__(self):
            self.username = ""
            self.ip = ""
            self.hwid = ""
            self.createdate = ""
            self.lastlogin = ""
            self.subscriptions = []

    class ResponseClass:
        def __init__(self):
            self.success = False
            self.message = ""

    class AppDataClass:
        def __init__(self):
            self.numUsers = ""
            self.numOnlineUsers = ""
            self.numKeys = ""
            self.version = ""

    def _get_hwid(self) -> str:
        parts = []
        try:
            if platform.system() == "Windows":
                try:
                    import winreg
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as k:
                        mg, _ = winreg.QueryValueEx(k, "MachineGuid")
                        if mg:
                            parts.append(str(mg).strip())
                except Exception:
                    pass
                try:
                    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    out = subprocess.check_output(
                        "wmic csproduct get uuid",
                        shell=True,
                        stderr=subprocess.DEVNULL,
                        creationflags=creationflags,
                        timeout=3,
                    ).decode(errors="ignore").splitlines()
                    for ln in out[1:]:
                        v = ln.strip()
                        if v:
                            parts.append(v)
                            break
                except Exception:
                    pass
            if not parts:
                parts.append(platform.node() + "|" + platform.machine())
        except Exception:
            parts.append("default_hwid")
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32].upper()

    @staticmethod
    def _hide_thread_from_debugger():
        if platform.system() != "Windows":
            return
        try:
            ntdll = ctypes.windll.ntdll
            kernel32 = ctypes.windll.kernel32
            kernel32.GetCurrentThread.restype = ctypes.c_void_p
            ntdll.NtSetInformationThread.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong]
            # ThreadHideFromDebugger = 0x11
            ntdll.NtSetInformationThread(kernel32.GetCurrentThread(), 0x11, None, 0)
        except Exception:
            pass

    def _trigger_anti_crack(self, detected_tool: str, detection_type: str = "process", username: str = "", key: str = ""):
        try:
            payload = {
                "type": "anticrack",
                "name": self.name,
                "ownerid": self.ownerid,
                "sessionid": self.sessionid or "",
                "hwid": self._get_hwid(),
                "username": username or self._last_username or self.user_data.username,
                "key": key or self._last_key,
                "detected_tool": detected_tool,
                "detection_type": detection_type,
            }
            self._http.post(f"{self.base_url}/", data=payload, timeout=5)
        except Exception:
            pass
        print(f"[ELITE SHIELD] Security violation: cracking/debugging/tampering detected ({detected_tool}). HWID and license key permanently blacklisted.")
        os._exit(1)

    def _scan_anti_crack(self, username: str = "", key: str = ""):
        if not self._anti_crack_enabled:
            return
        # 1. Python active debugger / tracer check (pdb, debugpy, pydevd)
        try:
            if sys.gettrace() is not None:
                self._trigger_anti_crack("PythonDebuggerTrace", "debugger", username, key)
        except Exception:
            pass

        # 2. MITM proxy / custom CA injection environment variables
        for env_k in ("HTTP_PROXY", "HTTPS_PROXY", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
            v = (os.environ.get(env_k) or os.environ.get(env_k.lower()) or "").strip()
            if v:
                low_v = v.lower()
                if any(tok in low_v for tok in ("127.0.0.1", "localhost", "fiddler", "charles", "burp", "mitm", "proxyman", "reqable", "8888", "8080")):
                    self._trigger_anti_crack(f"mitm_env:{env_k}", "mitm", username, key)

        # 3. Native Windows debugger, remote debugger, kernel driver devices, window titles & hosts tamper
        if platform.system() == "Windows":
            try:
                k32 = ctypes.windll.kernel32
                k32.GetCurrentProcess.restype = ctypes.c_void_p
                k32.CheckRemoteDebuggerPresent.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_bool)]
                if k32.IsDebuggerPresent():
                    self._trigger_anti_crack("IsDebuggerPresent", "debugger", username, key)
                remote_dbg = ctypes.c_bool(False)
                if k32.CheckRemoteDebuggerPresent(k32.GetCurrentProcess(), ctypes.byref(remote_dbg)) and remote_dbg.value:
                    self._trigger_anti_crack("CheckRemoteDebuggerPresent", "debugger", username, key)
            except Exception:
                pass

            # 3b. Anti-kernel anti-debug / memory / HTTP debugger drivers (CreateFileW)
            try:
                k32 = ctypes.windll.kernel32
                k32.CreateFileW.restype = ctypes.c_void_p
                k32.CreateFileW.argtypes = [
                    ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                    ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                ]
                k32.CloseHandle.argtypes = [ctypes.c_void_p]
                INVALID_HANDLE = ctypes.c_void_p(-1).value
                for drv in self._kernel_drivers:
                    h = k32.CreateFileW(drv, 0x80000000, 3, None, 3, 0, None)
                    if h and h != INVALID_HANDLE and h != -1:
                        k32.CloseHandle(h)
                        self._trigger_anti_crack("kernel_driver:" + drv, "driver", username, key)
            except Exception:
                pass

            # 3c. Visible debugger / cracker window titles via EnumWindows
            try:
                user32 = ctypes.windll.user32
                kws = [kw.strip().lower() for kw in self._window_keywords if kw and kw.strip()]
                found_win = []
                EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

                def _cb(hwnd, _lp):
                    if user32.IsWindowVisible(hwnd):
                        length = user32.GetWindowTextLengthW(hwnd)
                        if 0 < length < 260:
                            buf = ctypes.create_unicode_buffer(length + 1)
                            user32.GetWindowTextW(hwnd, buf, length + 1)
                            title = buf.value.strip()
                            tl = title.lower()
                            for kw in kws:
                                if kw in tl:
                                    found_win.append(title)
                                    return False
                    return True

                user32.EnumWindows(EnumProc(_cb), 0)
                if found_win:
                    self._trigger_anti_crack(found_win[0], "window", username, key)
            except Exception:
                pass

            # 3d. Hosts file tampering check
            try:
                auth_host = (urllib.parse.urlparse(self.base_url).hostname or "").lower()
                hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
                if auth_host and os.path.exists(hosts_path):
                    with open(hosts_path, "r", encoding="utf-8", errors="ignore") as hf:
                        for raw_line in hf:
                            line = raw_line.split("#", 1)[0].strip().lower()
                            if auth_host in line:
                                self._trigger_anti_crack("hosts_tamper:" + auth_host, "hosts", username, key)
            except Exception:
                pass

        # 4. Running process scan against built-in + server-synced signatures
        try:
            if platform.system() == "Windows":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                out = subprocess.check_output(
                    ["tasklist", "/FO", "CSV", "/NH"],
                    stderr=subprocess.DEVNULL,
                    creationflags=creationflags,
                    timeout=4,
                ).decode("utf-8", errors="ignore")
                procs = []
                for line in out.splitlines():
                    parts = line.split('","')
                    if parts:
                        pname = parts[0].strip('"').strip().lower()
                        if pname.endswith(".exe"):
                            pname = pname[:-4]
                        if pname:
                            procs.append(pname)
            else:
                out = subprocess.check_output(["ps", "-eo", "comm="], stderr=subprocess.DEVNULL, timeout=4).decode("utf-8", errors="ignore")
                procs = [line.strip().lower() for line in out.splitlines() if line.strip()]

            sigs = [s.strip().lower().replace(".exe", "") for s in self._cracker_signatures if s and s.strip()]
            for pname in procs:
                for sig in sigs:
                    if len(sig) < 3:
                        if pname == sig:
                            self._trigger_anti_crack(pname, "process", username, key)
                    elif pname == sig or sig in pname:
                        self._trigger_anti_crack(pname, "process", username, key)
        except Exception:
            pass

    def _start_anti_crack_watchdog(self):
        if self._watchdog_started or not self._anti_crack_enabled:
            return
        self._watchdog_started = True
        def _loop():
            self._hide_thread_from_debugger()
            while True:
                time.sleep(3)
                self._scan_anti_crack()
        threading.Thread(target=_loop, daemon=True).start()

    def _verify_response_sig(self, res: dict, sent_nonce: str, expected_mode: str):
        """Cryptographically verify server HMAC-SHA256 signature & anti-replay timestamp."""
        if not isinstance(res, dict):
            return
        resp_nonce = str(res.get("nonce") or "")
        server_ts = str(res.get("server_ts") or "")
        sig = str(res.get("sig") or "")
        sig_mode = str(res.get("sig_mode") or "")

        if not sig or not server_ts or resp_nonce != sent_nonce:
            self._trigger_anti_crack("response_tamper:missing_or_mismatched_sig", "mitm")
        try:
            if abs(time.time() - float(server_ts)) > 300:
                self._trigger_anti_crack("response_tamper:expired_server_ts", "mitm")
        except Exception:
            self._trigger_anti_crack("response_tamper:bad_server_ts", "mitm")

        if expected_mode == "v2":
            if sig_mode != "v2":
                self._trigger_anti_crack("response_tamper:sig_downgrade", "mitm")
            sig_key = f"{self.secret}:{sent_nonce}"
        else:
            sig_key = f"EA2:{self.ownerid}:{self.name}:{sent_nonce}"

        ok_bit = "1" if res.get("success") else "0"
        resp_sess = str(res.get("sessionid") or "")
        resp_oid = str(res.get("ownerid") or "")
        info = res.get("info")
        resp_user = str(info.get("username") or "") if isinstance(info, dict) else ""
        sig_msg = f"{ok_bit}|{resp_sess}|{resp_oid}|{sent_nonce}|{server_ts}|{resp_user}"
        expected_sig = hmac.new(sig_key.encode("utf-8"), sig_msg.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            self._trigger_anti_crack("response_tamper:invalid_hmac_sig", "mitm")

    def _req(self, data: dict, verify_sig: bool = True):
        payload = dict(data)
        sent_nonce = ""
        expected_mode = "v1"
        if verify_sig:
            sent_nonce = secrets.token_hex(16)
            ts_str = str(int(time.time()))
            payload["nonce"] = sent_nonce
            payload["ts"] = ts_str
            if self.secret:
                expected_mode = "v2"
                payload["sig_mode"] = "v2"
                # Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
                proof_msg = f"{sent_nonce}|{ts_str}|{self.ownerid}|{self.name}".encode("utf-8")
                payload["client_proof"] = hmac.new(self.secret.encode("utf-8"), proof_msg, hashlib.sha256).hexdigest()
            else:
                payload["sig_mode"] = "v1"

        try:
            r = self._http.post(f"{self.base_url}/", data=payload, timeout=10)
            if r.text in ("Syndex_Invalid", "KeyAuth_Invalid"):
                return "KeyAuth_Invalid"
            parsed = r.json()
        except SystemExit:
            raise
        except Exception as e:
            self.response.success = False
            self.response.message = f"Connection failed: {str(e)}"
            return {"success": False, "message": "Connection failed"}
        if verify_sig and isinstance(parsed, dict):
            self._verify_response_sig(parsed, sent_nonce, expected_mode)
        return parsed

    def _check_init(self):
        if not self.initialized:
            print("Call init() first")
            sys.exit(1)

    def init(self):
        self._hide_thread_from_debugger()
        self._scan_anti_crack()
        data = {
            "type": "init",
            "ver": self.version,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }
        res = self._req(data, verify_sig=True)
        if res in ("Syndex_Invalid", "KeyAuth_Invalid"):
            print("Application not found")
            sys.exit(1)
        if isinstance(res, dict):
            if res.get("ownerid") == self.ownerid or res.get("success") == False:
                self.response.success = res.get("success", False)
                self.response.message = res.get("message", "")
                if self.response.success:
                    self.sessionid = res.get("sessionid")
                    self.initialized = True
                    appinfo = res.get("appinfo", {})
                    self.app_data.numUsers = appinfo.get("numUsers", "")
                    self.app_data.numOnlineUsers = appinfo.get("numOnlineUsers", "")
                    self.app_data.numKeys = appinfo.get("numKeys", "")
                    self.app_data.version = appinfo.get("version", "")
                    ac = appinfo.get("antiCrack")
                    if isinstance(ac, dict):
                        self._anti_crack_enabled = bool(ac.get("enabled", True))
                        self._anti_crack_auto_ban = bool(ac.get("autoBan", True))
                        if isinstance(ac.get("signatures"), list) and ac["signatures"]:
                            self._cracker_signatures = list(dict.fromkeys(self._cracker_signatures + [str(s) for s in ac["signatures"]]))
                        if isinstance(ac.get("windowKeywords"), list) and ac["windowKeywords"]:
                            self._window_keywords = list(dict.fromkeys(self._window_keywords + [str(w) for w in ac["windowKeywords"]]))
                        if isinstance(ac.get("kernelDrivers"), list) and ac["kernelDrivers"]:
                            self._kernel_drivers = list(dict.fromkeys(self._kernel_drivers + [str(d) for d in ac["kernelDrivers"]]))
                    self._scan_anti_crack()
                    self._start_anti_crack_watchdog()
            else:
                print("Security error: OwnerID mismatch")
                sys.exit(1)

    def login(self, username: str, password: str):
        self._check_init()
        self._last_username = username
        self._scan_anti_crack(username=username)
        hwid = self._get_hwid()
        data = {
            "type": "login",
            "username": username,
            "pass": password,
            "hwid": hwid,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        res = self._req(data, verify_sig=True)
        if isinstance(res, dict):
            if res.get("ownerid") == self.ownerid or res.get("success") == False:
                self.response.success = res.get("success", False)
                self.response.message = res.get("message", "")
                if self.response.success:
                    info = res.get("info", {})
                    self.user_data.username = info.get("username", "")
                    self.user_data.ip = info.get("ip", "")
                    self.user_data.hwid = info.get("hwid", "")
                    self.user_data.createdate = info.get("createdate", "")
                    self.user_data.lastlogin = info.get("lastlogin", "")
                    self.user_data.subscriptions = info.get("subscriptions", [])
            else:
                print("Security error: OwnerID mismatch")
                sys.exit(1)

    def register(self, username: str, password: str, key: str, email: str = ""):
        self._check_init()
        self._last_username = username
        self._last_key = key
        self._scan_anti_crack(username=username, key=key)
        hwid = self._get_hwid()
        data = {
            "type": "register",
            "username": username,
            "pass": password,
            "key": key,
            "email": email,
            "hwid": hwid,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        res = self._req(data, verify_sig=True)
        if isinstance(res, dict):
            if res.get("ownerid") == self.ownerid or res.get("success") == False:
                self.response.success = res.get("success", False)
                self.response.message = res.get("message", "")
                if self.response.success:
                    info = res.get("info", {})
                    self.user_data.username = info.get("username", "")
                    self.user_data.ip = info.get("ip", "")
                    self.user_data.hwid = info.get("hwid", "")
                    self.user_data.createdate = info.get("createdate", "")
                    self.user_data.lastlogin = info.get("lastlogin", "")
                    self.user_data.subscriptions = info.get("subscriptions", [])
            else:
                print("Security error: OwnerID mismatch")
                sys.exit(1)

    def license(self, key: str):
        self._check_init()
        self._last_key = key
        self._scan_anti_crack(key=key)
        hwid = self._get_hwid()
        data = {
            "type": "license",
            "key": key,
            "hwid": hwid,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        res = self._req(data, verify_sig=True)
        if isinstance(res, dict):
            if res.get("ownerid") == self.ownerid or res.get("success") == False:
                self.response.success = res.get("success", False)
                self.response.message = res.get("message", "")
                if self.response.success:
                    info = res.get("info", {})
                    self.user_data.username = info.get("username", "")
                    self.user_data.ip = info.get("ip", "")
                    self.user_data.hwid = info.get("hwid", "")
                    self.user_data.createdate = info.get("createdate", "")
                    self.user_data.lastlogin = info.get("lastlogin", "")
                    self.user_data.subscriptions = info.get("subscriptions", [])
            else:
                print("Security error: OwnerID mismatch")
                sys.exit(1)

    def logout(self):
        self._check_init()
        data = {
            "type": "logout",
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        self._req(data, verify_sig=False)

    def web_login(self):
        self._check_init()
        hwid = self._get_hwid()
        import webbrowser
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import urllib.parse
        
        webbrowser.open(f"https://auth.excheatsofficial.xyz/weblogin?session={self.sessionid}")
        
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>")
                
                parsed = urllib.parse.urlparse(self.path)
                params = urllib.parse.parse_qs(parsed.query)
                self.server.callback_data = {
                    "user": params.get("user", [""])[0],
                    "token": params.get("token", [""])[0]
                }
        
        server = HTTPServer(("localhost", 1337), Handler)
        server.callback_data = None
        server.handle_request()
        
        if server.callback_data:
            user = server.callback_data["user"]
            token = server.callback_data["token"]
            data = {
                "type": "login",
                "username": user,
                "token": token,
                "hwid": hwid,
                "sessionid": self.sessionid,
                "name": self.name,
                "ownerid": self.ownerid
            }
            res = self._req(data)
            if isinstance(res, dict):
                if res.get("ownerid") == self.ownerid or res.get("success") == False:
                    self.response.success = res.get("success", False)
                    self.response.message = res.get("message", "")
                    if self.response.success:
                        info = res.get("info", {})
                        self.user_data.username = info.get("username", "")
                        self.user_data.ip = info.get("ip", "")
                        self.user_data.hwid = info.get("hwid", "")
                        self.user_data.createdate = info.get("createdate", "")
                        self.user_data.lastlogin = info.get("lastlogin", "")
                        self.user_data.subscriptions = info.get("subscriptions", [])
                else:
                    print("Security error: OwnerID mismatch")
                    sys.exit(1)

    def forgot(self, username: str, email: str):
        self._check_init()
        data = {
            "type": "forgot",
            "username": username,
            "email": email,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        res = self._req(data)
        if isinstance(res, dict):
            self.response.success = res.get("success", False)
            self.response.message = res.get("message", "")

    def expirydaysleft(self, type: str, sub: int) -> str:
        self._check_init()
        try:
            import datetime
            expiry_timestamp = int(self.user_data.subscriptions[sub]["expiry"])
            dt = datetime.datetime.fromtimestamp(expiry_timestamp)
            diff = dt - datetime.datetime.now()
            t = type.lower()
            if t == "months":
                return str(diff.days // 30)
            elif t == "days":
                return str(diff.days)
            elif t == "hours":
                return str(diff.days * 24 + diff.seconds // 3600)
            else:
                return "0"
        except Exception as e:
            return "0"
'''
    },
    "csharp": {
        "KeyAuth.cs": r"""// =====================================================
// KeyAuth.cs — ELITE Auth SDK (.NET) — ELITE SHIELD v2.5
// Zero-Plaintext-Secret HMAC-SHA256 Challenge-Response
// Strict Anti-MITM TLS + Kernel Driver / Anti-Debug Shield
// Usage: using Elite.Auth; (or using KeyAuth;)
// =====================================================

using System;
using System.Security.Cryptography;
using System.Collections.Specialized;
using System.Text;
using System.Net;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Diagnostics;
using System.Security.Principal;
using System.Collections.Generic;
using System.Security.Cryptography.X509Certificates;
using System.Net.Security;
using System.Threading;
using System.Runtime.InteropServices;
using Microsoft.Win32;

namespace Elite.Auth
{
    public class api
    {
        // ── Win32 & Native NT Imports ──────────────────────
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool TerminateProcess(IntPtr hProcess, uint uExitCode);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr GetCurrentThread();
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool IsDebuggerPresent();
        [DllImport("kernel32.dll", SetLastError = true, ExactSpelling = true)]
        private static extern bool CheckRemoteDebuggerPresent(IntPtr hProcess, ref bool isDebuggerPresent);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalAddAtom(string lpString);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalFindAtom(string lpString);
        [DllImport("ntdll.dll", SetLastError = true)]
        private static extern int NtSetInformationThread(IntPtr threadHandle, int threadInformationClass, IntPtr threadInformation, int threadInformationLength);
        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        private static extern IntPtr CreateFile(string lpFileName, uint dwDesiredAccess, uint dwShareMode, IntPtr lpSecurityAttributes, uint dwCreationDisposition, uint dwFlagsAndAttributes, IntPtr hTemplateFile);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool CloseHandle(IntPtr hObject);

        private static readonly IntPtr INVALID_HANDLE_VALUE = new IntPtr(-1);
        private static readonly string[] MITM_CERT_MARKERS = new[]
        {
            "fiddler", "charles", "burp", "portswigger", "http debugger",
            "mitmproxy", "proxyman", "reqable", "do_not_trust"
        };

        public string name, ownerid, version, secret, seed;
        private string endpointUrl = "https://auth.excheatsofficial.xyz/";
        private bool antiCrackEnabled = true;
        private bool watchdogStarted = false;
        private string lastUsername = "";
        private string lastKey = "";
        private readonly List<string> crackerSignatures = new List<string>
        {
            "ida", "ida64", "idaq", "idaq64", "idaw", "idaw64", "idag", "idag64",
            "x64dbg", "x32dbg", "x96dbg", "ollydbg", "windbg", "immunitydebugger",
            "ghidra", "radare2", "cutter", "binaryninja",
            "cheatengine", "cheatengine-x86_64", "cheatengine-i386", "ceserver",
            "processhacker", "systeminformer", "procmon", "procmon64", "procexp",
            "procexp64", "apimonitor", "dnspy", "ilspy", "dotpeek", "justdecompile",
            "scylla", "scylla_x64", "scylla_x86", "lordpe", "pe-bear", "pestudio",
            "detectiteasy", "hxd", "reclass", "extremeinjector", "xenos",
            "httpdebugger", "httpdebuggerui", "httpdebuggerpro", "httpdebuggersvc",
            "fiddler", "fiddlereverywhere", "charles", "wireshark", "tshark", "burpsuite",
            "mitmproxy", "mitmdump", "proxifier", "proxyman", "reqable", "rawcap",
            "networkminer", "keyauthemu", "keyauthcrack", "authbypass",
            "titanhide", "hyperhide", "scyllahide", "sharpod", "sbiectrl", "sandboxierpcss",
            "frida", "frida-server", "ghinjector", "ksdumper", "megadumper"
        };
        private readonly List<string> crackerWindowKeywords = new List<string>
        {
            "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
            "http debugger", "fiddler", "wireshark", "process hacker",
            "system informer", "dnspy", "ghidra", "burp suite", "scylla",
            "charles proxy", "mitmproxy", "reqable", "proxyman"
        };
        private readonly List<string> kernelDriverDevices = new List<string>
        {
            @"\\.\TitanHide", @"\\.\ScyllaHide", @"\\.\HyperHide", @"\\.\SharpOD",
            @"\\.\KProcessHacker2", @"\\.\KProcessHacker3", @"\\.\DBKProcList64",
            @"\\.\CEDRIVER73", @"\\.\HttpDebuggerDrv", @"\\.\PROCMON24"
        };

        /// <summary>Initialize ELITE AUTH app credentials (ELITE SHIELD v2.5)</summary>
        public api(string name, string ownerid, string version, string secret = "YOUR_APP_SECRET_HERE", string apiUrl = "https://auth.excheatsofficial.xyz/")
        {
            if (ownerid.Length != 10)
            {
                error("Invalid OwnerID. Must be exactly 10 characters.");
                TerminateProcess(GetCurrentProcess(), 1);
            }
            this.name = name;
            this.ownerid = ownerid;
            this.version = version;
            string cleanedSecret = (secret ?? "").Trim();
            this.secret = (cleanedSecret == ("YOUR_APP_" + "SECRET_HERE")) ? "" : cleanedSecret;
            if (!string.IsNullOrWhiteSpace(apiUrl))
            {
                this.endpointUrl = apiUrl.EndsWith("/") ? apiUrl : (apiUrl + "/");
            }
        }

        // ── Cryptographic Helpers (HMAC-SHA256 & Anti-Replay) ─
        private static string GenerateNonce()
        {
            byte[] buf = new byte[16];
            using (var rng = new RNGCryptoServiceProvider())
            {
                rng.GetBytes(buf);
            }
            var sb = new StringBuilder(32);
            foreach (byte b in buf) sb.Append(b.ToString("x2"));
            return sb.ToString();
        }

        private static string ComputeHmacSha256Hex(string key, string message)
        {
            using (var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(key)))
            {
                byte[] hash = hmac.ComputeHash(Encoding.UTF8.GetBytes(message));
                var sb = new StringBuilder(hash.Length * 2);
                foreach (byte b in hash) sb.Append(b.ToString("x2"));
                return sb.ToString();
            }
        }

        private static bool ConstantTimeEquals(string a, string b)
        {
            if (a == null || b == null || a.Length != b.Length) return false;
            int diff = 0;
            for (int i = 0; i < a.Length; i++) diff |= a[i] ^ b[i];
            return diff == 0;
        }

        private static string GetHardenedHwid()
        {
            string sid = "";
            string machineGuid = "";
            try { sid = WindowsIdentity.GetCurrent().User.Value; } catch { }
            try
            {
                using (var rk = Registry.LocalMachine.OpenSubKey(@"SOFTWARE\Microsoft\Cryptography"))
                {
                    if (rk != null) machineGuid = Convert.ToString(rk.GetValue("MachineGuid") ?? "");
                }
            }
            catch { }
            string raw = sid + "|" + machineGuid;
            if (string.IsNullOrWhiteSpace(raw.Replace("|", ""))) raw = Environment.MachineName;
            using (var sha = SHA256.Create())
            {
                byte[] h = sha.ComputeHash(Encoding.UTF8.GetBytes(raw));
                var sb = new StringBuilder(32);
                for (int i = 0; i < 16; i++) sb.Append(h[i].ToString("X2"));
                return sb.ToString();
            }
        }

        private static void HideCurrentThreadFromDebugger()
        {
            try
            {
                // ThreadHideFromDebugger = 0x11
                NtSetInformationThread(GetCurrentThread(), 0x11, IntPtr.Zero, 0);
            }
            catch { }
        }

        private void VerifyResponseSignature(ResponseStruct json, string sentNonce, string expectedMode)
        {
            if (json == null || string.IsNullOrEmpty(sentNonce)) return;
            if (string.IsNullOrEmpty(json.sig) || string.IsNullOrEmpty(json.server_ts) || json.nonce != sentNonce)
            {
                ReportCrackAndTerminate("response_tamper:missing_or_mismatched_sig", "mitm");
            }
            long srvTs;
            long nowTs = DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            if (!long.TryParse(json.server_ts, out srvTs) || Math.Abs(nowTs - srvTs) > 300)
            {
                ReportCrackAndTerminate("response_tamper:expired_server_ts", "mitm");
            }
            string sigKey;
            if (expectedMode == "v2")
            {
                if (json.sig_mode != "v2")
                {
                    ReportCrackAndTerminate("response_tamper:sig_downgrade", "mitm");
                }
                sigKey = secret + ":" + sentNonce;
            }
            else
            {
                sigKey = "EA2:" + ownerid + ":" + name + ":" + sentNonce;
            }
            string okBit = json.success ? "1" : "0";
            string respSess = json.sessionid ?? "";
            string respOid = json.ownerid ?? "";
            string respUser = (json.info != null && json.info.username != null) ? json.info.username : "";
            string sigMsg = okBit + "|" + respSess + "|" + respOid + "|" + sentNonce + "|" + json.server_ts + "|" + respUser;
            string expectedSig = ComputeHmacSha256Hex(sigKey, sigMsg);
            if (!ConstantTimeEquals(json.sig, expectedSig))
            {
                ReportCrackAndTerminate("response_tamper:invalid_hmac_sig", "mitm");
            }
        }

        // ── Anti-Crack & Auto-Blacklist Shield ──────────────
        private void ReportCrackAndTerminate(string detectedTool, string detectionType, string username = "", string key = "")
        {
            try
            {
                string hwid = GetHardenedHwid();
                var vals = new NameValueCollection
                {
                    ["type"]           = "anticrack",
                    ["name"]           = name,
                    ["ownerid"]        = ownerid,
                    ["sessionid"]      = sessionid ?? "",
                    ["hwid"]           = hwid,
                    ["username"]       = !string.IsNullOrEmpty(username) ? username : (!string.IsNullOrEmpty(lastUsername) ? lastUsername : (user_data.username ?? "")),
                    ["key"]            = !string.IsNullOrEmpty(key) ? key : lastKey,
                    ["detected_tool"]  = detectedTool,
                    ["detection_type"] = detectionType
                };
                string _n, _m;
                req(vals, false, out _n, out _m);
            }
            catch { }
            error("ELITE SHIELD violation: cracking/debugging/tampering detected (" + detectedTool + "). Your HWID and license key have been permanently blacklisted.");
            TerminateProcess(GetCurrentProcess(), 1);
        }

        public void ScanAntiCrack(string username = "", string key = "")
        {
            if (!antiCrackEnabled) return;
            try
            {
                // 1. Managed + Native + Remote debugger checks
                bool remoteDbg = false;
                CheckRemoteDebuggerPresent(GetCurrentProcess(), ref remoteDbg);
                if (Debugger.IsAttached || IsDebuggerPresent() || remoteDbg)
                {
                    ReportCrackAndTerminate("DebuggerAttached", "debugger", username, key);
                }

                // 2. Anti-Single-Step Timing Trap
                var sw = Stopwatch.StartNew();
                int acc = 0;
                for (int i = 0; i < 50000; i++) acc ^= (i * 31);
                sw.Stop();
                if (sw.ElapsedMilliseconds > 850 && acc != -1)
                {
                    ReportCrackAndTerminate("TimingAnomaly_SingleStep", "debugger", username, key);
                }

                // 3. Kernel Driver Device Detection (TitanHide, ScyllaHide, CheatEngine, HTTP Debugger, ProcessHacker)
                foreach (string drv in kernelDriverDevices)
                {
                    try
                    {
                        IntPtr h = CreateFile(drv, 0x80000000u, 3u, IntPtr.Zero, 3u, 0u, IntPtr.Zero);
                        if (h != IntPtr.Zero && h != INVALID_HANDLE_VALUE)
                        {
                            CloseHandle(h);
                            ReportCrackAndTerminate("kernel_driver:" + drv, "driver", username, key);
                        }
                    }
                    catch { }
                }

                // 4. Windows Hosts File Tampering Check
                string hostsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), @"drivers\etc\hosts");
                if (File.Exists(hostsPath))
                {
                    string hostTarget = new Uri(endpointUrl).Host.ToLowerInvariant();
                    foreach (string rawLine in File.ReadAllLines(hostsPath))
                    {
                        string clean = rawLine.Split('#')[0].Trim().ToLowerInvariant();
                        if (!string.IsNullOrEmpty(hostTarget) && clean.Contains(hostTarget))
                        {
                            ReportCrackAndTerminate("hosts_tamper:" + hostTarget, "hosts", username, key);
                        }
                    }
                }

                // 5. Running Process & Visible Window Title Scan
                foreach (Process p in Process.GetProcesses())
                {
                    try
                    {
                        string pname = (p.ProcessName ?? "").ToLowerInvariant();
                        foreach (string sigRaw in crackerSignatures)
                        {
                            string sig = (sigRaw ?? "").Trim().ToLowerInvariant().Replace(".exe", "");
                            if (string.IsNullOrEmpty(sig)) continue;
                            if ((sig.Length < 3 && pname == sig) || (sig.Length >= 3 && (pname == sig || pname.Contains(sig))))
                            {
                                ReportCrackAndTerminate(p.ProcessName, "process", username, key);
                            }
                        }

                        string title = (p.MainWindowTitle ?? "").ToLowerInvariant();
                        if (!string.IsNullOrEmpty(title))
                        {
                            foreach (string kwRaw in crackerWindowKeywords)
                            {
                                string kw = (kwRaw ?? "").Trim().ToLowerInvariant();
                                if (!string.IsNullOrEmpty(kw) && title.Contains(kw))
                                {
                                    ReportCrackAndTerminate(p.MainWindowTitle, "window", username, key);
                                }
                            }
                        }
                    }
                    catch { }
                }
            }
            catch { }
        }

        private void StartAntiCrackWatchdog()
        {
            if (watchdogStarted || !antiCrackEnabled) return;
            watchdogStarted = true;
            Thread t = new Thread(() =>
            {
                HideCurrentThreadFromDebugger();
                while (true)
                {
                    Thread.Sleep(3000);
                    ScanAntiCrack();
                }
            });
            t.IsBackground = true;
            t.Start();
        }

        // ── Structures ─────────────────────────────────────
        [DataContract]
        private class ResponseStruct
        {
            [DataMember] public bool success { get; set; }
            [DataMember] public string sessionid { get; set; }
            [DataMember] public string message { get; set; }
            [DataMember] public string ownerid { get; set; }
            [DataMember] public string download { get; set; }
            [DataMember(IsRequired = false)] public string nonce { get; set; }
            [DataMember(IsRequired = false)] public string server_ts { get; set; }
            [DataMember(IsRequired = false)] public string sig { get; set; }
            [DataMember(IsRequired = false)] public string sig_mode { get; set; }
            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public UserDataStruct info { get; set; }
            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public AppDataStruct appinfo { get; set; }
        }

        [DataContract]
        private class UserDataStruct
        {
            [DataMember] public string username   { get; set; }
            [DataMember] public string ip         { get; set; }
            [DataMember] public string hwid       { get; set; }
            [DataMember] public string createdate { get; set; }
            [DataMember] public string lastlogin  { get; set; }
            [DataMember] public List<SubscriptionData> subscriptions { get; set; }
        }

        [DataContract]
        private class AntiCrackConfigStruct
        {
            [DataMember(IsRequired = false)] public bool enabled { get; set; }
            [DataMember(IsRequired = false)] public bool autoBan { get; set; }
            [DataMember(IsRequired = false)] public List<string> signatures { get; set; }
            [DataMember(IsRequired = false)] public List<string> windowKeywords { get; set; }
            [DataMember(IsRequired = false)] public List<string> kernelDrivers { get; set; }
        }

        [DataContract]
        private class AppDataStruct
        {
            [DataMember] public string numUsers       { get; set; }
            [DataMember] public string numOnlineUsers { get; set; }
            [DataMember] public string numKeys        { get; set; }
            [DataMember] public string version        { get; set; }
            [DataMember] public string customerPanel  { get; set; }
            [DataMember] public string downloadLink   { get; set; }
            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public AntiCrackConfigStruct antiCrack    { get; set; }
        }

        private static string sessionid, enckey;
        bool initialized;

        // ── Init ────────────────────────────────────────────
        public void init()
        {
            HideCurrentThreadFromDebugger();
            ScanAntiCrack();
            Random rng = new Random();
            StringBuilder sb = new StringBuilder();
            int len = rng.Next(5, 51);
            for (int i = 0; i < len; i++)
                sb.Append((char)rng.Next(32, 127));
            seed = sb.ToString();

            var vals = new NameValueCollection
            {
                ["type"]    = "init",
                ["ver"]     = version,
                ["name"]    = name,
                ["ownerid"] = ownerid,
                ["hwid"]    = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) { error("Connection failed. Could not reach the auth server.\nURL: " + endpointUrl); TerminateProcess(GetCurrentProcess(), 1); return; }
            if (resp == "Syndex_Invalid" || resp == "KeyAuth_Invalid") { error("Application not found.\nCheck your App Name and Owner ID."); TerminateProcess(GetCurrentProcess(), 1); return; }

            ResponseStruct json;
            try { json = decoder.string_to_generic<ResponseStruct>(resp); }
            catch { error("Server returned unexpected data during init.\nResponse: " + resp.Substring(0, Math.Min(resp.Length, 200))); TerminateProcess(GetCurrentProcess(), 1); return; }

            VerifyResponseSignature(json, sentNonce, expectedMode);

            if (json.ownerid == ownerid)
            {
                load_response(json);
                if (json.success)
                {
                    sessionid = json.sessionid;
                    initialized = true;
                    if (json.appinfo != null && json.appinfo.antiCrack != null)
                    {
                        antiCrackEnabled = json.appinfo.antiCrack.enabled;
                        if (json.appinfo.antiCrack.signatures != null)
                        {
                            foreach (var s in json.appinfo.antiCrack.signatures)
                                if (!string.IsNullOrWhiteSpace(s) && !crackerSignatures.Contains(s))
                                    crackerSignatures.Add(s);
                        }
                        if (json.appinfo.antiCrack.windowKeywords != null)
                        {
                            foreach (var kw in json.appinfo.antiCrack.windowKeywords)
                                if (!string.IsNullOrWhiteSpace(kw) && !crackerWindowKeywords.Contains(kw))
                                    crackerWindowKeywords.Add(kw);
                        }
                        if (json.appinfo.antiCrack.kernelDrivers != null)
                        {
                            foreach (var drv in json.appinfo.antiCrack.kernelDrivers)
                                if (!string.IsNullOrWhiteSpace(drv) && !kernelDriverDevices.Contains(drv))
                                    kernelDriverDevices.Add(drv);
                        }
                    }
                    ScanAntiCrack();
                    StartAntiCrackWatchdog();
                }
                else { error("Init failed: " + response.message); TerminateProcess(GetCurrentProcess(), 1); }
            }
            else { error("Owner ID mismatch. Please verify your ownerid."); TerminateProcess(GetCurrentProcess(), 1); }
        }

        // ── Login ───────────────────────────────────────────
        public void login(string username, string pass)
        {
            CheckInit();
            lastUsername = username;
            ScanAntiCrack(username);
            string hwid = GetHardenedHwid();
            var vals = new NameValueCollection
            {
                ["type"]      = "login",
                ["username"]  = username,
                ["pass"]      = pass,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            if (json.ownerid == ownerid)
            {
                GlobalAddAtom(seed); GlobalAddAtom(ownerid);
                load_response(json);
                if (json.success) load_user_data(json.info);
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Register ────────────────────────────────────────
        public void register(string username, string pass, string key, string email = "")
        {
            CheckInit();
            lastUsername = username;
            lastKey = key;
            ScanAntiCrack(username, key);
            string hwid = GetHardenedHwid();
            var vals = new NameValueCollection
            {
                ["type"]      = "register",
                ["username"]  = username,
                ["pass"]      = pass,
                ["key"]       = key,
                ["email"]     = email,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            if (json.ownerid == ownerid)
            {
                GlobalAddAtom(seed); GlobalAddAtom(ownerid);
                load_response(json);
                if (json.success) load_user_data(json.info);
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Direct License Login ─────────────────────────────
        public void license(string key)
        {
            CheckInit();
            lastKey = key;
            ScanAntiCrack("", key);
            string hwid = GetHardenedHwid();
            var vals = new NameValueCollection
            {
                ["type"]      = "license",
                ["key"]       = key,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            if (json.ownerid == ownerid)
            {
                GlobalAddAtom(seed); GlobalAddAtom(ownerid);
                load_response(json);
                if (json.success) load_user_data(json.info);
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Logout ──────────────────────────────────────────
        public void logout()
        {
            CheckInit();
            string _n, _m;
            req(new NameValueCollection {
                ["type"]="logout",["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            }, false, out _n, out _m);
        }

        // ── Web (Google) Login ──────────────────────────────
        public void web_login()
        {
            CheckInit();
            string hwid = GetHardenedHwid();
            Process.Start(endpointUrl + "weblogin?session=" + sessionid);
            // Listens on localhost:1337/handshake/ for OAuth callback
            HttpListener listener = new HttpListener();
            listener.Prefixes.Add("http://localhost:1337/handshake/");
            listener.Start();
            HttpListenerContext ctx = listener.GetContext();
            string data = ctx.Request.RawUrl
                .Replace("/handshake?user=", "")
                .Replace("&token=", " ");
            string user  = data.Split()[0];
            string token = data.Split(' ')[1];
            var vals = new NameValueCollection {
                ["type"]="login",["username"]=user,
                ["token"]=token,["hwid"]=hwid,
                ["sessionid"]=sessionid,["name"]=name,["ownerid"]=ownerid
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            if (json.ownerid == ownerid) { load_response(json); if(json.success) load_user_data(json.info); }
            else TerminateProcess(GetCurrentProcess(), 1);
            listener.Stop();
        }

        // ── Expiry Helper ───────────────────────────────────
        public string expirydaysleft(string type, int sub)
        {
            CheckInit();
            DateTime dt = new DateTime(1970, 1, 1, 0, 0, 0, 0, DateTimeKind.Local)
                .AddSeconds(long.Parse(user_data.subscriptions[sub].expiry)).ToLocalTime();
            TimeSpan diff = dt - DateTime.Now;
            switch (type.ToLower())
            {
                case "months":
                    return Convert.ToString(diff.Days / 30);
                case "days":
                    return Convert.ToString(diff.Days);
                case "hours":
                    return Convert.ToString(diff.Hours);
                default:
                    return "0";
            }
        }

        // ── Forgot Password ─────────────────────────────────
        public void forgot(string username, string email)
        {
            CheckInit();
            string sentNonce, expectedMode;
            var resp = req(new NameValueCollection {
                ["type"]="forgot",["username"]=username,
                ["email"]=email,["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            }, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
        }

        // ── CheckInit ───────────────────────────────────────
        public void CheckInit()
        {
            if (!initialized)
            { error("Call EliteApp.init() first"); TerminateProcess(GetCurrentProcess(), 1); }
        }

        // ── Public Data ─────────────────────────────────────
        public UserDataClass     user_data = new UserDataClass();
        public ResponseClass     response  = new ResponseClass();
        public AppDataClass      app_data  = new AppDataClass();

        public class UserDataClass {
            public string username, ip, hwid, createdate, lastlogin;
            public List<SubscriptionData> subscriptions;
        }
        [DataContract]
        public class SubscriptionData {
            [DataMember] public string subscription { get; set; }
            [DataMember] public string expiry       { get; set; }
            [DataMember] public string timeleft     { get; set; }
        }
        public class ResponseClass  { public bool success; public string message; }
        public class AppDataClass   { public string numUsers, numOnlineUsers, numKeys, version; }

        private void load_response(ResponseStruct d) {
            response.success = d.success; response.message = d.message;
        }
        private void load_user_data(UserDataStruct d) {
            user_data.username=d.username; user_data.ip=d.ip;
            user_data.hwid=d.hwid; user_data.createdate=d.createdate;
            user_data.lastlogin=d.lastlogin; user_data.subscriptions=d.subscriptions;
        }

        // ── Hardened Anti-MITM HTTP Request ─────────────────
        private string req(NameValueCollection data, bool attachProof, out string sentNonce, out string expectedMode)
        {
            sentNonce = "";
            expectedMode = "v1";
            try
            {
                if (attachProof)
                {
                    sentNonce = GenerateNonce();
                    string tsStr = DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString();
                    data["nonce"] = sentNonce;
                    data["ts"] = tsStr;
                    if (!string.IsNullOrEmpty(secret))
                    {
                        expectedMode = "v2";
                        data["sig_mode"] = "v2";
                        // Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
                        data["client_proof"] = ComputeHmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name);
                    }
                    else
                    {
                        data["sig_mode"] = "v1";
                    }
                }
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
                ServicePointManager.ServerCertificateValidationCallback = assertSSL;
                using (var wc = new WebClient())
                {
                    // Completely bypass Windows/Fiddler/HTTP Debugger/Burp system proxies
                    wc.Proxy = null;
                    wc.Headers[HttpRequestHeader.ContentType] = "application/x-www-form-urlencoded";
                    byte[] resp = wc.UploadValues(endpointUrl, data);
                    return Encoding.UTF8.GetString(resp);
                }
            }
            catch (WebException ex)
            {
                string detail = ex.Message;
                if (ex.Response is HttpWebResponse hwr)
                    detail += " (HTTP " + (int)hwr.StatusCode + ")";
                error("Connection failed: " + detail);
                return "";
            }
            catch (Exception ex)
            {
                error("Request error: " + ex.Message);
                return "";
            }
        }

        // Strict TLS validation + MITM Proxy Certificate Blocker (blocks Fiddler, HTTP Debugger, Charles, Burp, mitmproxy)
        private static bool assertSSL(object s, X509Certificate cert, X509Chain chain, SslPolicyErrors err)
        {
            if (err != SslPolicyErrors.None || cert == null) return false;
            string issuer = (cert.Issuer ?? "").ToLowerInvariant();
            string subject = (cert.Subject ?? "").ToLowerInvariant();
            foreach (string marker in MITM_CERT_MARKERS)
            {
                if (issuer.Contains(marker) || subject.Contains(marker))
                {
                    TerminateProcess(GetCurrentProcess(), 1);
                    return false;
                }
            }
            return true;
        }

        public static void error(string msg)
            => System.Windows.Forms.MessageBox.Show(msg, "ELITE SHIELD");

        private json_wrapper decoder = new json_wrapper();
    }

    // ── JSON Wrapper ──────────────────────────────────────
    public class json_wrapper
    {
        public T string_to_generic<T>(string json) {
            var settings = new System.Runtime.Serialization.Json.DataContractJsonSerializerSettings
            {
                UseSimpleDictionaryFormat = true,
            };
            var s = new DataContractJsonSerializer(typeof(T), settings);
            var buf = Encoding.UTF8.GetBytes(json);
            using (var ms = new MemoryStream(buf))
            {
                return (T)s.ReadObject(ms);
            }
        }
    }
}

namespace KeyAuth
{
    public class api : Elite.Auth.api
    {
        public api(string name, string ownerid, string secret, string version, string apiUrl = "https://auth.excheatsofficial.xyz/")
            : base(name, ownerid, version, string.IsNullOrWhiteSpace(secret) ? "YOUR_APP_SECRET_HERE" : secret, apiUrl) { }
    }
}
"""
    },
    "java": {
        "Elite.java": """package elite.auth;
 
import java.net.URI;
import java.net.http.*;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
 
public class api {
    private final String baseUrl;
    private final HttpClient client = HttpClient.newHttpClient();
    public String name;
    public String ownerid;
    public String version;
    private String sessionid;
    private boolean initialized = false;
 
    public api(String name, String ownerid, String version) {
        this(name, ownerid, version, "https://auth.excheatsofficial.xyz");
    }
 
    public api(String name, String ownerid, String version, String baseUrl) {
        if (ownerid.length() != 10) {
            throw new IllegalArgumentException("Invalid OwnerID — must be 10 chars");
        }
        this.name = name;
        this.ownerid = ownerid;
        this.version = version;
        this.baseUrl = baseUrl.replaceAll("/$", "");
    }
 
    public static class SubscriptionData {
        public String subscription = "";
        public String expiry = "";
        public String timeleft = "";
    }
 
    public static class UserDataClass {
        public String username = "";
        public String ip = "";
        public String hwid = "";
        public String createdate = "";
        public String lastlogin = "";
        public List<SubscriptionData> subscriptions = new ArrayList<>();
    }
 
    public static class ResponseClass {
        public boolean success = false;
        public String message = "";
    }
 
    public static class AppDataClass {
        public String numUsers = "";
        public String numOnlineUsers = "";
        public String numKeys = "";
        public String version = "";
    }
 
    public UserDataClass user_data = new UserDataClass();
    public ResponseClass response = new ResponseClass();
    public AppDataClass app_data = new AppDataClass();
 
    private String req(Map<String, String> params) {
        try {
            var sb = new StringBuilder();
            for (var e : params.entrySet()) {
                if (sb.length() > 0) sb.append("&");
                sb.append(URLEncoder.encode(e.getKey(), StandardCharsets.UTF_8)).append("=")
                  .append(URLEncoder.encode(e.getValue(), StandardCharsets.UTF_8));
            }
            var req = HttpRequest.newBuilder().uri(URI.create(baseUrl + "/"))
                .header("Content-Type", "application/x-www-form-urlencoded")
                .POST(HttpRequest.BodyPublishers.ofString(sb.toString())).build();
            return client.send(req, HttpResponse.BodyHandlers.ofString()).body();
        } catch (Exception e) {
            response.success = false;
            response.message = "Connection failed: " + e.getMessage();
            return "{\"success\":false,\"message\":\"Connection failed\"}";
        }
    }
 
    private void checkInit() {
        if (!initialized) {
            throw new IllegalStateException("Call init() first");
        }
    }
 
    private String jsonVal(String json, String key) {
        int idx = json.indexOf("\"" + key + "\"");
        if (idx == -1) return "";
        int start = json.indexOf(":", idx) + 1;
        while (start < json.length() && (json.charAt(start) == ' ' || json.charAt(start) == '\t')) start++;
        int end;
        if (json.charAt(start) == '"') {
            start++;
            end = json.indexOf('"', start);
        } else {
            end = json.indexOf(',', start);
            if (end == -1) end = json.indexOf('}', start);
        }
        return json.substring(start, end).replace("\"", "").trim();
    }
 
    private void parseSubscriptions(String raw) {
        user_data.subscriptions.clear();
        int subPos = raw.indexOf("\"subscriptions\":[");
        if (subPos != -1) {
            int endArray = raw.indexOf("]", subPos);
            if (endArray != -1) {
                String subArr = raw.substring(subPos + 17, endArray);
                int objStart = 0;
                while ((objStart = subArr.indexOf("{", objStart)) != -1) {
                    int objEnd = subArr.indexOf("}", objStart);
                    if (objEnd == -1) break;
                    String objStr = subArr.substring(objStart, objEnd + 1);
                    SubscriptionData subData = new SubscriptionData();
                    subData.subscription = jsonVal(objStr, "subscription");
                    subData.expiry = jsonVal(objStr, "expiry");
                    subData.timeleft = jsonVal(objStr, "timeleft");
                    user_data.subscriptions.add(subData);
                    objStart = objEnd + 1;
                }
            }
        }
    }
 
    public void init() {
        Map<String, String> data = Map.of(
            "type", "init",
            "ver", version,
            "name", name,
            "ownerid", ownerid
        );
        String raw = req(data);
        if (raw.equals("Syndex_Invalid")) {
            response.success = false;
            response.message = "Application not found";
            throw new SecurityException("Application not found");
        }
        String resOwner = jsonVal(raw, "ownerid");
        String resSuccess = jsonVal(raw, "success");
 
        if (resOwner.equals(ownerid) || resSuccess.equals("false")) {
            response.success = resSuccess.equals("true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                sessionid = jsonVal(raw, "sessionid");
                initialized = true;
                
                app_data.numUsers = jsonVal(raw, "numUsers");
                app_data.numOnlineUsers = jsonVal(raw, "numOnlineUsers");
                app_data.numKeys = jsonVal(raw, "numKeys");
                app_data.version = jsonVal(raw, "version");
            }
        } else {
            throw new SecurityException("OwnerID mismatch or security error");
        }
    }
 
    public void login(String username, String pass) {
        checkInit();
        String hwid = UUID.randomUUID().toString();
        Map<String, String> data = Map.of(
            "type", "login",
            "username", username,
            "pass", pass,
            "hwid", hwid,
            "sessionid", sessionid,
            "name", name,
            "ownerid", ownerid
        );
        String raw = req(data);
        String resOwner = jsonVal(raw, "ownerid");
        String resSuccess = jsonVal(raw, "success");
 
        if (resOwner.equals(ownerid) || resSuccess.equals("false")) {
            response.success = resSuccess.equals("true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                user_data.username = jsonVal(raw, "username");
                user_data.ip = jsonVal(raw, "ip");
                user_data.hwid = jsonVal(raw, "hwid");
                user_data.createdate = jsonVal(raw, "createdate");
                user_data.lastlogin = jsonVal(raw, "lastlogin");
                parseSubscriptions(raw);
            }
        } else {
            throw new SecurityException("OwnerID mismatch or security error");
        }
    }
 
    public void register(String username, String pass, String key) {
        register(username, pass, key, "");
    }
 
    public void register(String username, String pass, String key, String email) {
        checkInit();
        String hwid = UUID.randomUUID().toString();
        Map<String, String> data = Map.of(
            "type", "register",
            "username", username,
            "pass", pass,
            "key", key,
            "email", email,
            "hwid", hwid,
            "sessionid", sessionid,
            "name", name,
            "ownerid", ownerid
        );
        String raw = req(data);
        String resOwner = jsonVal(raw, "ownerid");
        String resSuccess = jsonVal(raw, "success");
 
        if (resOwner.equals(ownerid) || resSuccess.equals("false")) {
            response.success = resSuccess.equals("true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                user_data.username = jsonVal(raw, "username");
                user_data.ip = jsonVal(raw, "ip");
                user_data.hwid = jsonVal(raw, "hwid");
                user_data.createdate = jsonVal(raw, "createdate");
                user_data.lastlogin = jsonVal(raw, "lastlogin");
                parseSubscriptions(raw);
            }
        } else {
            throw new SecurityException("OwnerID mismatch or security error");
        }
    }
 
    public void logout() {
        checkInit();
        req(Map.of(
            "type", "logout",
            "sessionid", sessionid,
            "name", name,
            "ownerid", ownerid
        ));
    }
 
    public void web_login() {
        checkInit();
        String hwid = UUID.randomUUID().toString();
        try {
            if (java.awt.Desktop.isDesktopSupported()) {
                java.awt.Desktop.getDesktop().browse(new java.net.URI("https://auth.excheatsofficial.xyz/weblogin?session=" + sessionid));
            }
            
            try (java.net.ServerSocket server = new java.net.ServerSocket(1337)) {
                java.net.Socket socket = server.accept();
                java.io.BufferedReader reader = new java.io.BufferedReader(new java.io.InputStreamReader(socket.getInputStream()));
                String line = reader.readLine();
                if (line != null && line.contains("GET /handshake")) {
                    String path = line.split(" ")[1];
                    String query = path.substring(path.indexOf("?") + 1);
                    Map<String, String> queryParams = new HashMap<>();
                    for (String param : query.split("&")) {
                        String[] pair = param.split("=");
                        if (pair.length > 1) {
                            queryParams.put(pair[0], pair[1]);
                        }
                    }
                    String user = queryParams.getOrDefault("user", "");
                    String token = queryParams.getOrDefault("token", "");
                    
                    java.io.OutputStream out = socket.getOutputStream();
                    String html = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>";
                    out.write(html.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    
                    Map<String, String> data = Map.of(
                        "type", "login",
                        "username", user,
                        "token", token,
                        "hwid", hwid,
                        "sessionid", sessionid,
                        "name", name,
                        "ownerid", ownerid
                    );
                    String raw = req(data);
                    String resOwner = jsonVal(raw, "ownerid");
                    String resSuccess = jsonVal(raw, "success");
 
                    if (resOwner.equals(ownerid) || resSuccess.equals("false")) {
                        response.success = resSuccess.equals("true");
                        response.message = jsonVal(raw, "message");
                        if (response.success) {
                            user_data.username = jsonVal(raw, "username");
                            user_data.ip = jsonVal(raw, "ip");
                            user_data.hwid = jsonVal(raw, "hwid");
                            user_data.createdate = jsonVal(raw, "createdate");
                            user_data.lastlogin = jsonVal(raw, "lastlogin");
                            parseSubscriptions(raw);
                        }
                    } else {
                        throw new SecurityException("OwnerID mismatch or security error");
                    }
                }
            }
        } catch (Exception e) {
            response.success = false;
            response.message = "Web login failed: " + e.getMessage();
        }
    }
 
    public void forgot(String username, String email) {
        checkInit();
        Map<String, String> data = Map.of(
            "type", "forgot",
            "username", username,
            "email", email,
            "sessionid", sessionid,
            "name", name,
            "ownerid", ownerid
        );
        String raw = req(data);
        String resOwner = jsonVal(raw, "ownerid");
        String resSuccess = jsonVal(raw, "success");
 
        if (resOwner.equals(ownerid) || resSuccess.equals("false")) {
            response.success = resSuccess.equals("true");
            response.message = jsonVal(raw, "message");
        } else {
            throw new SecurityException("OwnerID mismatch or security error");
        }
    }
 
    public String expirydaysleft(String type, int sub) {
        checkInit();
        if (sub >= user_data.subscriptions.size()) return "0";
        try {
            long expirySec = Long.parseLong(user_data.subscriptions.get(sub).expiry);
            long nowSec = System.currentTimeMillis() / 1000;
            long diff = expirySec - nowSec;
            if (diff < 0) return "0";
            
            String t = type.toLowerCase();
            if (t.equals("months")) {
                return String.valueOf(diff / (30 * 24 * 3600));
            } else if (t.equals("days")) {
                return String.valueOf(diff / (24 * 3600));
            } else if (t.equals("hours")) {
                return String.valueOf(diff / 3600);
            }
            return "0";
        } catch (Exception e) {
            return "0";
        }
    }
}
"""
    },
    "cpp": {
        "KeyAuth.hpp": r"""#pragma once
// =====================================================
// KeyAuth.hpp — ELITE C++ Client SDK (Single Header) — ELITE SHIELD v2.5
// Zero-Plaintext-Secret HMAC-SHA256 Challenge-Response (Zero OpenSSL dependency)
// Anti-Debug (NtSetInformationThread, HWBP DR0-DR3, Timing Trap) + Kernel Driver & Window Scan
// Strict Anti-MITM TLS (libcurl VERIFYPEER/VERIFYHOST + Proxy Bypass) + Optional PE Header Erase
// Server URL: https://auth.excheatsofficial.xyz/
// =====================================================

#include <string>
#include <vector>
#include <map>
#include <stdexcept>
#include <iostream>
#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <random>
#include <thread>
#include <chrono>
#include <ctime>
#include <cmath>
#include <curl/curl.h>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <tlhelp32.h>
#include <shellapi.h>
#pragma comment(lib, "ws2_32.lib")
#pragma comment(lib, "advapi32.lib")
#else
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#endif

namespace KeyAuth {

namespace detail {
    // Pure single-header FIPS 180-4 SHA-256 + RFC 2104 HMAC-SHA256 (zero OpenSSL required)
    class Sha256 {
        uint32_t state[8];
        uint64_t bitlen;
        uint8_t data[64];
        size_t datalen;

        static inline uint32_t rotr(uint32_t x, uint32_t n) { return (x >> n) | (x << (32 - n)); }

        void transform() {
            static const uint32_t k[64] = {
                0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
                0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
                0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
                0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
                0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
                0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
                0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
                0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
            };
            uint32_t m[64];
            for (int i = 0; i < 16; ++i) {
                m[i] = ((uint32_t)data[i * 4] << 24) | ((uint32_t)data[i * 4 + 1] << 16) |
                       ((uint32_t)data[i * 4 + 2] << 8) | ((uint32_t)data[i * 4 + 3]);
            }
            for (int i = 16; i < 64; ++i) {
                uint32_t s0 = rotr(m[i - 15], 7) ^ rotr(m[i - 15], 18) ^ (m[i - 15] >> 3);
                uint32_t s1 = rotr(m[i - 2], 17) ^ rotr(m[i - 2], 19) ^ (m[i - 2] >> 10);
                m[i] = m[i - 16] + s0 + m[i - 7] + s1;
            }
            uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
            uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
            for (int i = 0; i < 64; ++i) {
                uint32_t S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
                uint32_t ch = (e & f) ^ ((~e) & g);
                uint32_t t1 = h + S1 + ch + k[i] + m[i];
                uint32_t S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
                uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
                uint32_t t2 = S0 + maj;
                h = g; g = f; f = e; e = d + t1;
                d = c; c = b; b = a; a = t1 + t2;
            }
            state[0] += a; state[1] += b; state[2] += c; state[3] += d;
            state[4] += e; state[5] += f; state[6] += g; state[7] += h;
        }

    public:
        Sha256() { reset(); }
        void reset() {
            datalen = 0; bitlen = 0;
            state[0] = 0x6a09e667; state[1] = 0xbb67ae85; state[2] = 0x3c6ef372; state[3] = 0xa54ff53a;
            state[4] = 0x510e527f; state[5] = 0x9b05688c; state[6] = 0x1f83d9ab; state[7] = 0x5be0cd19;
        }
        void update(const uint8_t* in, size_t len) {
            for (size_t i = 0; i < len; ++i) {
                data[datalen++] = in[i];
                if (datalen == 64) { transform(); bitlen += 512; datalen = 0; }
            }
        }
        void final(uint8_t out[32]) {
            size_t i = datalen;
            if (datalen < 56) {
                data[i++] = 0x80;
                while (i < 56) data[i++] = 0x00;
            } else {
                data[i++] = 0x80;
                while (i < 64) data[i++] = 0x00;
                transform();
                std::memset(data, 0, 56);
            }
            bitlen += datalen * 8;
            for (int j = 7; j >= 0; --j) {
                data[56 + (7 - j)] = (uint8_t)((bitlen >> (j * 8)) & 0xff);
            }
            transform();
            for (int j = 0; j < 8; ++j) {
                out[j * 4]     = (uint8_t)((state[j] >> 24) & 0xff);
                out[j * 4 + 1] = (uint8_t)((state[j] >> 16) & 0xff);
                out[j * 4 + 2] = (uint8_t)((state[j] >> 8) & 0xff);
                out[j * 4 + 3] = (uint8_t)(state[j] & 0xff);
            }
        }
    };

    inline std::string toHex(const uint8_t* buf, size_t len) {
        static const char* hex = "0123456789abcdef";
        std::string out;
        out.reserve(len * 2);
        for (size_t i = 0; i < len; ++i) {
            out.push_back(hex[(buf[i] >> 4) & 0xF]);
            out.push_back(hex[buf[i] & 0xF]);
        }
        return out;
    }

    inline std::string sha256Hex(const std::string& msg) {
        Sha256 s;
        s.update(reinterpret_cast<const uint8_t*>(msg.data()), msg.size());
        uint8_t digest[32];
        s.final(digest);
        return toHex(digest, 32);
    }

    inline std::string hmacSha256Hex(const std::string& key, const std::string& msg) {
        uint8_t kpad[64];
        std::memset(kpad, 0, 64);
        if (key.size() > 64) {
            Sha256 ks;
            ks.update(reinterpret_cast<const uint8_t*>(key.data()), key.size());
            ks.final(kpad);
        } else {
            std::memcpy(kpad, key.data(), key.size());
        }
        uint8_t ipad[64], opad[64];
        for (int i = 0; i < 64; ++i) {
            ipad[i] = kpad[i] ^ 0x36;
            opad[i] = kpad[i] ^ 0x5c;
        }
        uint8_t inner[32], outer[32];
        Sha256 s1;
        s1.update(ipad, 64);
        s1.update(reinterpret_cast<const uint8_t*>(msg.data()), msg.size());
        s1.final(inner);

        Sha256 s2;
        s2.update(opad, 64);
        s2.update(inner, 32);
        s2.final(outer);
        return toHex(outer, 32);
    }

    inline bool constantTimeEquals(const std::string& a, const std::string& b) {
        if (a.size() != b.size()) return false;
        unsigned char diff = 0;
        for (size_t i = 0; i < a.size(); ++i) {
            diff |= static_cast<unsigned char>(a[i]) ^ static_cast<unsigned char>(b[i]);
        }
        return diff == 0;
    }
} // namespace detail

struct SubscriptionData {
    std::string subscription;
    std::string expiry;
    std::string timeleft;
};

struct UserDataClass {
    std::string username;
    std::string ip;
    std::string hwid;
    std::string createdate;
    std::string lastlogin;
    std::vector<SubscriptionData> subscriptions;
};

struct ResponseClass {
    bool success = false;
    std::string message;
};

struct AppDataClass {
    std::string numUsers;
    std::string numOnlineUsers;
    std::string numKeys;
    std::string version;
};

class api {
private:
    std::string baseUrl;
    std::string secret;
    std::string sessionid;
    bool initialized = false;
    bool antiCrackEnabled = true;
    bool watchdogStarted = false;
    std::string lastUsername;
    std::string lastKey;
    std::vector<std::string> crackerSignatures = {
        "ida", "ida64", "idaq", "idaq64", "idaw", "idaw64", "idag", "idag64",
        "x64dbg", "x32dbg", "x96dbg", "ollydbg", "windbg", "immunitydebugger",
        "ghidra", "radare2", "cutter", "binaryninja",
        "cheatengine", "cheatengine-x86_64", "cheatengine-i386", "ceserver",
        "processhacker", "systeminformer", "procmon", "procmon64", "procexp",
        "procexp64", "apimonitor", "dnspy", "ilspy", "dotpeek", "justdecompile",
        "scylla", "scylla_x64", "scylla_x86", "lordpe", "pe-bear", "pestudio",
        "detectiteasy", "hxd", "reclass", "extremeinjector", "xenos",
        "httpdebugger", "httpdebuggerui", "httpdebuggerpro", "httpdebuggersvc",
        "fiddler", "fiddlereverywhere", "charles", "wireshark", "tshark", "burpsuite",
        "mitmproxy", "mitmdump", "proxifier", "proxyman", "reqable", "rawcap",
        "networkminer", "keyauthemu", "keyauthcrack", "authbypass",
        "titanhide", "hyperhide", "scyllahide", "sharpod", "sbiectrl", "sandboxierpcss",
        "frida", "frida-server", "ghinjector", "ksdumper", "megadumper"
    };
    std::vector<std::string> crackerWindowKeywords = {
        "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
        "http debugger", "fiddler", "wireshark", "process hacker",
        "system informer", "dnspy", "ghidra", "burp suite", "scylla",
        "charles proxy", "mitmproxy", "reqable", "proxyman"
    };
    std::vector<std::string> kernelDriverDevices = {
        "\\\\.\\TitanHide", "\\\\.\\ScyllaHide", "\\\\.\\HyperHide", "\\\\.\\SharpOD",
        "\\\\.\\KProcessHacker2", "\\\\.\\KProcessHacker3", "\\\\.\\DBKProcList64",
        "\\\\.\\CEDRIVER73", "\\\\.\\HttpDebuggerDrv", "\\\\.\\PROCMON24"
    };

    static std::string toLower(std::string s) {
        std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); });
        return s;
    }

    static std::string generateNonce() {
        std::random_device rd;
        uint64_t a = ((uint64_t)rd() << 32) ^ (uint64_t)rd() ^ (uint64_t)std::chrono::high_resolution_clock::now().time_since_epoch().count();
        uint64_t b = ((uint64_t)rd() << 32) ^ (uint64_t)rd();
        std::ostringstream oss;
        oss << std::hex << std::setfill('0') << std::setw(16) << a << std::setw(16) << b;
        return oss.str();
    }

    std::string getHwid() {
        std::string raw;
#ifdef _WIN32
        DWORD serial = 0;
        if (GetVolumeInformationA("C:\\", NULL, 0, &serial, NULL, NULL, NULL, 0)) {
            char buf[32];
            snprintf(buf, sizeof(buf), "WIN-%08lX", serial);
            raw += buf;
        }
        HKEY hKey = NULL;
        if (RegOpenKeyExA(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Cryptography", 0, KEY_READ | KEY_WOW64_64KEY, &hKey) == ERROR_SUCCESS) {
            char guid[128] = {0};
            DWORD sz = sizeof(guid);
            if (RegQueryValueExA(hKey, "MachineGuid", NULL, NULL, reinterpret_cast<LPBYTE>(guid), &sz) == ERROR_SUCCESS) {
                if (!raw.empty()) raw += "|";
                raw += guid;
            }
            RegCloseKey(hKey);
        }
#endif
        if (raw.empty()) raw = "cpp_hwid";
        std::string h = detail::sha256Hex(raw).substr(0, 32);
        std::transform(h.begin(), h.end(), h.begin(), [](unsigned char c) { return (char)std::toupper(c); });
        return h;
    }

    static void hideThreadFromDebugger() {
#ifdef _WIN32
        typedef long (NTAPI *pNtSetInformationThread)(HANDLE, ULONG, PVOID, ULONG);
        HMODULE ntdll = GetModuleHandleA("ntdll.dll");
        if (ntdll) {
            auto fn = reinterpret_cast<pNtSetInformationThread>(GetProcAddress(ntdll, "NtSetInformationThread"));
            if (fn) {
                // ThreadHideFromDebugger = 0x11
                fn(GetCurrentThread(), 0x11, NULL, 0);
            }
        }
#endif
    }

    void parseJsonStringArray(const std::string& raw, const std::string& fieldName, std::vector<std::string>& dest, bool lowerCase = true) {
        std::string needle = "\"" + fieldName + "\":[";
        size_t pos = raw.find(needle);
        if (pos == std::string::npos) return;
        size_t start = pos + needle.size();
        size_t end = raw.find("]", start);
        if (end == std::string::npos) return;
        std::string arr = raw.substr(start, end - start);
        size_t q1 = 0;
        while ((q1 = arr.find("\"", q1)) != std::string::npos) {
            size_t q2 = arr.find("\"", q1 + 1);
            if (q2 == std::string::npos) break;
            std::string val = arr.substr(q1 + 1, q2 - q1 - 1);
            if (lowerCase) val = toLower(val);
            if (!val.empty() && std::find(dest.begin(), dest.end(), val) == dest.end()) {
                dest.push_back(val);
            }
            q1 = q2 + 1;
        }
    }

    void reportCrackAndExit(const std::string& detectedTool, const std::string& detectionType, const std::string& username = "", const std::string& key = "") {
        std::string u = !username.empty() ? username : (!lastUsername.empty() ? lastUsername : user_data.username);
        std::string k = !key.empty() ? key : lastKey;
        reqRaw({
            {"type", "anticrack"},
            {"name", name},
            {"ownerid", ownerid},
            {"sessionid", sessionid},
            {"hwid", getHwid()},
            {"username", u},
            {"key", k},
            {"detected_tool", detectedTool},
            {"detection_type", detectionType}
        });
        std::cerr << "[ELITE SHIELD] Security violation: cracking/debugging/tampering detected (" << detectedTool << "). HWID and license key permanently blacklisted." << std::endl;
#ifdef _WIN32
        ExitProcess(1);
#else
        _exit(1);
#endif
    }

#ifdef _WIN32
    struct EnumWinCtx {
        const std::vector<std::string>* keywords;
        std::string matched;
    };

    static BOOL CALLBACK enumWinProc(HWND hwnd, LPARAM lp) {
        if (!IsWindowVisible(hwnd)) return TRUE;
        char buf[256] = {0};
        int len = GetWindowTextA(hwnd, buf, sizeof(buf) - 1);
        if (len <= 0) return TRUE;
        std::string title(buf, len);
        std::string low = toLower(title);
        auto* ctx = reinterpret_cast<EnumWinCtx*>(lp);
        for (const auto& kw : *(ctx->keywords)) {
            if (!kw.empty() && low.find(toLower(kw)) != std::string::npos) {
                ctx->matched = title;
                return FALSE;
            }
        }
        return TRUE;
    }
#endif

    void scanAntiCrack(const std::string& username = "", const std::string& key = "") {
        if (!antiCrackEnabled) return;
#ifdef _WIN32
        // 1. Native + Remote Debugger Checks
        BOOL remoteDbg = FALSE;
        CheckRemoteDebuggerPresent(GetCurrentProcess(), &remoteDbg);
        if (IsDebuggerPresent() || remoteDbg) {
            reportCrackAndExit("IsDebuggerPresent", "debugger", username, key);
        }

        // 2. Hardware Breakpoint Check (Debug Registers DR0-DR3)
        CONTEXT ctx;
        std::memset(&ctx, 0, sizeof(ctx));
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS;
        if (GetThreadContext(GetCurrentThread(), &ctx)) {
            if (ctx.Dr0 != 0 || ctx.Dr1 != 0 || ctx.Dr2 != 0 || ctx.Dr3 != 0) {
                reportCrackAndExit("HardwareBreakpoint_DRx", "debugger", username, key);
            }
        }

        // 3. Anti-Single-Step Timing Trap
        ULONGLONG t0 = GetTickCount64();
        volatile uint32_t acc = 0;
        for (uint32_t i = 0; i < 100000; ++i) acc ^= (i * 2654435761u);
        ULONGLONG dt = GetTickCount64() - t0;
        if (dt > 800 && acc != 0xFFFFFFFFu) {
            reportCrackAndExit("TimingAnomaly_SingleStep", "debugger", username, key);
        }

        // 4. Kernel Anti-Debug / Cheat / HTTP Debugger Driver Device Scan
        for (const auto& drv : kernelDriverDevices) {
            HANDLE hDrv = CreateFileA(drv.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
            if (hDrv != INVALID_HANDLE_VALUE) {
                CloseHandle(hDrv);
                reportCrackAndExit("kernel_driver:" + drv, "driver", username, key);
            }
        }

        // 5. Visible Debugger / Cracker Window Title Scan
        {
            EnumWinCtx wctx{ &crackerWindowKeywords, "" };
            EnumWindows(enumWinProc, reinterpret_cast<LPARAM>(&wctx));
            if (!wctx.matched.empty()) {
                reportCrackAndExit(wctx.matched, "window", username, key);
            }
        }

        // 6. Windows Hosts File Tampering Check
        {
            std::string hostTarget = baseUrl;
            size_t schemePos = hostTarget.find("://");
            if (schemePos != std::string::npos) hostTarget = hostTarget.substr(schemePos + 3);
            size_t slashPos = hostTarget.find("/");
            if (slashPos != std::string::npos) hostTarget = hostTarget.substr(0, slashPos);
            hostTarget = toLower(hostTarget);

            std::ifstream hf("C:\\Windows\\System32\\drivers\\etc\\hosts");
            if (hf.is_open() && !hostTarget.empty()) {
                std::string line;
                while (std::getline(hf, line)) {
                    size_t hashPos = line.find('#');
                    if (hashPos != std::string::npos) line = line.substr(0, hashPos);
                    if (toLower(line).find(hostTarget) != std::string::npos) {
                        reportCrackAndExit("hosts_tamper:" + hostTarget, "hosts", username, key);
                    }
                }
            }
        }

        // 7. Running Process Scan against Built-In + Server-Synced Signatures
        HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        if (snap != INVALID_HANDLE_VALUE) {
            PROCESSENTRY32 pe;
            pe.dwSize = sizeof(PROCESSENTRY32);
            if (Process32First(snap, &pe)) {
                do {
                    std::string pname = toLower(std::string(pe.szExeFile));
                    if (pname.size() > 4 && pname.substr(pname.size() - 4) == ".exe") {
                        pname = pname.substr(0, pname.size() - 4);
                    }
                    for (const auto& sigRaw : crackerSignatures) {
                        std::string sig = toLower(sigRaw);
                        if (sig.size() > 4 && sig.substr(sig.size() - 4) == ".exe") {
                            sig = sig.substr(0, sig.size() - 4);
                        }
                        if (sig.empty()) continue;
                        if ((sig.size() < 3 && pname == sig) || (sig.size() >= 3 && (pname == sig || pname.find(sig) != std::string::npos))) {
                            CloseHandle(snap);
                            reportCrackAndExit(std::string(pe.szExeFile), "process", username, key);
                        }
                    }
                } while (Process32Next(snap, &pe));
            }
            CloseHandle(snap);
        }
#endif
    }

    void startAntiCrackWatchdog() {
        if (watchdogStarted || !antiCrackEnabled) return;
        watchdogStarted = true;
        std::thread([this]() {
            hideThreadFromDebugger();
            while (true) {
                std::this_thread::sleep_for(std::chrono::seconds(3));
                this->scanAntiCrack();
            }
        }).detach();
    }

    static size_t write_cb(char* ptr, size_t s, size_t n, std::string* out) {
        out->append(ptr, s * n);
        return s * n;
    }

    std::string reqRaw(const std::map<std::string, std::string>& params) {
        CURL* c = curl_easy_init();
        if (!c) return "{}";
        std::string resp, body;
        for (const auto& kv : params) {
            if (!body.empty()) body += "&";
            char* escaped_k = curl_easy_escape(c, kv.first.c_str(), (int)kv.first.length());
            char* escaped_v = curl_easy_escape(c, kv.second.c_str(), (int)kv.second.length());
            body += std::string(escaped_k) + "=" + std::string(escaped_v);
            curl_free(escaped_k);
            curl_free(escaped_v);
        }
        std::string url = baseUrl + "/";
        curl_easy_setopt(c, CURLOPT_URL, url.c_str());
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, body.c_str());
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, write_cb);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &resp);
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 10L);
        // Strict Anti-MITM TLS & System Proxy Bypass
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYPEER, 1L);
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYHOST, 2L);
        curl_easy_setopt(c, CURLOPT_PROXY, "");
        curl_easy_setopt(c, CURLOPT_NOPROXY, "*");
        curl_easy_perform(c);
        curl_easy_cleanup(c);
        return resp;
    }

    std::string jsonVal(const std::string& json, const std::string& key) {
        size_t idx = json.find("\"" + key + "\"");
        if (idx == std::string::npos) return "";
        size_t colon = json.find(":", idx);
        if (colon == std::string::npos) return "";
        size_t start = colon + 1;
        while (start < json.length() && (json[start] == ' ' || json[start] == '\t')) start++;
        if (start >= json.length()) return "";
        size_t end;
        if (json[start] == '"') {
            start++;
            end = json.find("\"", start);
        } else {
            end = json.find(",", start);
            size_t brace = json.find("}", start);
            if (end == std::string::npos || (brace != std::string::npos && brace < end)) end = brace;
        }
        if (end == std::string::npos) return "";
        return json.substr(start, end - start);
    }

    void verifyResponseSignature(const std::string& raw, const std::string& sentNonce, const std::string& expectedMode) {
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid" || raw.empty()) return;
        std::string respNonce = jsonVal(raw, "nonce");
        std::string serverTs = jsonVal(raw, "server_ts");
        std::string sig = jsonVal(raw, "sig");
        std::string sigMode = jsonVal(raw, "sig_mode");

        if (sig.empty() || serverTs.empty() || respNonce != sentNonce) {
            reportCrackAndExit("response_tamper:missing_or_mismatched_sig", "mitm");
        }
        try {
            long long srvTs = std::stoll(serverTs);
            long long nowTs = static_cast<long long>(std::time(nullptr));
            if (std::llabs(nowTs - srvTs) > 300) {
                reportCrackAndExit("response_tamper:expired_server_ts", "mitm");
            }
        } catch (...) {
            reportCrackAndExit("response_tamper:bad_server_ts", "mitm");
        }

        std::string sigKey;
        if (expectedMode == "v2") {
            if (sigMode != "v2") {
                reportCrackAndExit("response_tamper:sig_downgrade", "mitm");
            }
            sigKey = secret + ":" + sentNonce;
        } else {
            sigKey = "EA2:" + ownerid + ":" + name + ":" + sentNonce;
        }

        std::string resSuccess = jsonVal(raw, "success");
        std::string okBit = (resSuccess == "true") ? "1" : "0";
        std::string respSess = jsonVal(raw, "sessionid");
        std::string respOid = jsonVal(raw, "ownerid");
        std::string respUser = "";
        size_t infoPos = raw.find("\"info\":");
        if (infoPos != std::string::npos) {
            respUser = jsonVal(raw.substr(infoPos), "username");
        }
        std::string sigMsg = okBit + "|" + respSess + "|" + respOid + "|" + sentNonce + "|" + serverTs + "|" + respUser;
        std::string expectedSig = detail::hmacSha256Hex(sigKey, sigMsg);
        if (!detail::constantTimeEquals(sig, expectedSig)) {
            reportCrackAndExit("response_tamper:invalid_hmac_sig", "mitm");
        }
    }

    std::string reqAuth(std::map<std::string, std::string> params) {
        std::string sentNonce = generateNonce();
        std::string tsStr = std::to_string(static_cast<long long>(std::time(nullptr)));
        std::string expectedMode = "v1";
        params["nonce"] = sentNonce;
        params["ts"] = tsStr;
        if (!secret.empty()) {
            expectedMode = "v2";
            params["sig_mode"] = "v2";
            // Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
            params["client_proof"] = detail::hmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name);
        } else {
            params["sig_mode"] = "v1";
        }
        std::string raw = reqRaw(params);
        verifyResponseSignature(raw, sentNonce, expectedMode);
        return raw;
    }

    void checkInit() {
        if (!initialized) {
            throw std::runtime_error("Call init() first before authenticating");
        }
    }

    void parseSubscriptions(const std::string& raw) {
        user_data.subscriptions.clear();
        size_t sub_pos = raw.find("\"subscriptions\":[");
        if (sub_pos != std::string::npos) {
            size_t end_array = raw.find("]", sub_pos);
            if (end_array != std::string::npos) {
                std::string sub_arr = raw.substr(sub_pos + 17, end_array - (sub_pos + 17));
                size_t obj_start = 0;
                while ((obj_start = sub_arr.find("{", obj_start)) != std::string::npos) {
                    size_t obj_end = sub_arr.find("}", obj_start);
                    if (obj_end == std::string::npos) break;
                    std::string obj_str = sub_arr.substr(obj_start, obj_end - obj_start + 1);
                    SubscriptionData sub_data;
                    sub_data.subscription = jsonVal(obj_str, "subscription");
                    sub_data.expiry = jsonVal(obj_str, "expiry");
                    sub_data.timeleft = jsonVal(obj_str, "timeleft");
                    user_data.subscriptions.push_back(sub_data);
                    obj_start = obj_end + 1;
                }
            }
        }
    }

public:
    std::string name;
    std::string ownerid;
    std::string version;

    UserDataClass user_data;
    ResponseClass response;
    AppDataClass app_data;

    api(
        const std::string& name,
        const std::string& ownerid,
        const std::string& version,
        const std::string& baseUrl = "https://auth.excheatsofficial.xyz",
        const std::string& appSecret = "YOUR_APP_SECRET_HERE"
    ) {
        if (ownerid.length() != 10) {
            throw std::invalid_argument("Invalid OwnerID - must be 10 characters");
        }
        this->name = name;
        this->ownerid = ownerid;
        this->version = version;
        this->baseUrl = baseUrl;
        if (!this->baseUrl.empty() && this->baseUrl.back() == '/') {
            this->baseUrl.pop_back();
        }
        this->secret = (appSecret == (std::string("YOUR_APP_") + "SECRET_HERE")) ? "" : appSecret;
    }

    // Optional Anti-Dump Helper: wipe in-memory PE header so Scylla/KsDumper cannot reconstruct binary
    static void erasePEHeader() {
#ifdef _WIN32
        DWORD oldProtect = 0;
        char* baseAddr = reinterpret_cast<char*>(GetModuleHandleA(NULL));
        if (baseAddr && VirtualProtect(baseAddr, 4096, PAGE_READWRITE, &oldProtect)) {
            SecureZeroMemory(baseAddr, 4096);
            VirtualProtect(baseAddr, 4096, oldProtect, &oldProtect);
        }
#endif
    }

    void init() {
        hideThreadFromDebugger();
        scanAntiCrack();
        std::map<std::string, std::string> data = {
            {"type", "init"},
            {"ver", version},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        std::string raw = reqAuth(data);
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid") {
            response.success = false;
            response.message = "Application not found";
            throw std::runtime_error("Application not found");
        }
        std::string resOwner = jsonVal(raw, "ownerid");
        std::string resSuccess = jsonVal(raw, "success");

        if (resOwner == ownerid || resSuccess == "false") {
            response.success = (resSuccess == "true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                sessionid = jsonVal(raw, "sessionid");
                initialized = true;
                app_data.numUsers = jsonVal(raw, "numUsers");
                app_data.numOnlineUsers = jsonVal(raw, "numOnlineUsers");
                app_data.numKeys = jsonVal(raw, "numKeys");
                app_data.version = jsonVal(raw, "version");
                std::string acEnabled = jsonVal(raw, "enabled");
                if (acEnabled == "false") antiCrackEnabled = false;
                parseJsonStringArray(raw, "signatures", crackerSignatures, true);
                parseJsonStringArray(raw, "windowKeywords", crackerWindowKeywords, true);
                parseJsonStringArray(raw, "kernelDrivers", kernelDriverDevices, false);
                scanAntiCrack();
                startAntiCrackWatchdog();
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void login(const std::string& username, const std::string& pass) {
        checkInit();
        lastUsername = username;
        scanAntiCrack(username);
        std::map<std::string, std::string> data = {
            {"type", "login"},
            {"username", username},
            {"pass", pass},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        std::string raw = reqAuth(data);
        std::string resOwner = jsonVal(raw, "ownerid");
        std::string resSuccess = jsonVal(raw, "success");

        if (resOwner == ownerid || resSuccess == "false") {
            response.success = (resSuccess == "true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                user_data.username = jsonVal(raw, "username");
                user_data.ip = jsonVal(raw, "ip");
                user_data.hwid = jsonVal(raw, "hwid");
                user_data.createdate = jsonVal(raw, "createdate");
                user_data.lastlogin = jsonVal(raw, "lastlogin");
                parseSubscriptions(raw);
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void license(const std::string& key) {
        checkInit();
        lastKey = key;
        scanAntiCrack("", key);
        std::map<std::string, std::string> data = {
            {"type", "license"},
            {"key", key},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        std::string raw = reqAuth(data);
        std::string resOwner = jsonVal(raw, "ownerid");
        std::string resSuccess = jsonVal(raw, "success");

        if (resOwner == ownerid || resSuccess == "false") {
            response.success = (resSuccess == "true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                user_data.username = jsonVal(raw, "username");
                user_data.ip = jsonVal(raw, "ip");
                user_data.hwid = jsonVal(raw, "hwid");
                user_data.createdate = jsonVal(raw, "createdate");
                user_data.lastlogin = jsonVal(raw, "lastlogin");
                parseSubscriptions(raw);
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void register_user(const std::string& username, const std::string& pass, const std::string& key, const std::string& email = "") {
        checkInit();
        lastUsername = username;
        lastKey = key;
        scanAntiCrack(username, key);
        std::map<std::string, std::string> data = {
            {"type", "register"},
            {"username", username},
            {"pass", pass},
            {"key", key},
            {"email", email},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        std::string raw = reqAuth(data);
        std::string resOwner = jsonVal(raw, "ownerid");
        std::string resSuccess = jsonVal(raw, "success");

        if (resOwner == ownerid || resSuccess == "false") {
            response.success = (resSuccess == "true");
            response.message = jsonVal(raw, "message");
            if (response.success) {
                user_data.username = jsonVal(raw, "username");
                user_data.ip = jsonVal(raw, "ip");
                user_data.hwid = jsonVal(raw, "hwid");
                user_data.createdate = jsonVal(raw, "createdate");
                user_data.lastlogin = jsonVal(raw, "lastlogin");
                parseSubscriptions(raw);
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void logout() {
        checkInit();
        reqRaw({
            {"type", "logout"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        });
    }

    void web_login() {
        checkInit();
        std::string url = baseUrl + "/weblogin?session=" + sessionid;
#ifdef _WIN32
        ShellExecuteA(NULL, "open", url.c_str(), NULL, NULL, SW_SHOWNORMAL);
#elif __APPLE__
        system(("open " + url).c_str());
#else
        system(("xdg-open " + url).c_str());
#endif

#ifdef _WIN32
        WSADATA wsaData;
        WSAStartup(MAKEWORD(2, 2), &wsaData);
#endif

        int server_fd = socket(AF_INET, SOCK_STREAM, 0);
        if (server_fd < 0) return;

        int opt = 1;
        setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, (const char*)&opt, sizeof(opt));

        struct sockaddr_in address;
        address.sin_family = AF_INET;
        address.sin_addr.s_addr = INADDR_ANY;
        address.sin_port = htons(1337);

        if (bind(server_fd, (struct sockaddr*)&address, sizeof(address)) < 0) {
#ifdef _WIN32
            closesocket(server_fd);
            WSACleanup();
#else
            close(server_fd);
#endif
            return;
        }

        if (listen(server_fd, 1) < 0) {
#ifdef _WIN32
            closesocket(server_fd);
            WSACleanup();
#else
            close(server_fd);
#endif
            return;
        }

        int client_fd = accept(server_fd, NULL, NULL);
        if (client_fd >= 0) {
            char buffer[2048] = {0};
            recv(client_fd, buffer, sizeof(buffer) - 1, 0);

            std::string request(buffer);
            size_t pos = request.find("GET /handshake");
            if (pos != std::string::npos) {
                size_t end_pos = request.find(" HTTP/", pos);
                if (end_pos != std::string::npos) {
                    std::string query = request.substr(pos + 14, end_pos - (pos + 14));
                    std::string user = "", token = "";
                    size_t u_pos = query.find("user=");
                    size_t t_pos = query.find("token=");
                    if (u_pos != std::string::npos) {
                        size_t u_end = query.find("&", u_pos);
                        if (u_end == std::string::npos) u_end = query.length();
                        user = query.substr(u_pos + 5, u_end - (u_pos + 5));
                    }
                    if (t_pos != std::string::npos) {
                        size_t t_end = query.find("&", t_pos);
                        if (t_end == std::string::npos) t_end = query.length();
                        token = query.substr(t_pos + 6, t_end - (t_pos + 6));
                    }

                    std::string html = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>";
                    send(client_fd, html.c_str(), html.length(), 0);

                    std::map<std::string, std::string> data = {
                        {"type", "login"},
                        {"username", user},
                        {"token", token},
                        {"hwid", getHwid()},
                        {"sessionid", sessionid},
                        {"name", name},
                        {"ownerid", ownerid}
                    };
                    std::string raw = reqAuth(data);
                    std::string resOwner = jsonVal(raw, "ownerid");
                    std::string resSuccess = jsonVal(raw, "success");

                    if (resOwner == ownerid || resSuccess == "false") {
                        response.success = (resSuccess == "true");
                        response.message = jsonVal(raw, "message");
                        if (response.success) {
                            user_data.username = jsonVal(raw, "username");
                            user_data.ip = jsonVal(raw, "ip");
                            user_data.hwid = jsonVal(raw, "hwid");
                            user_data.createdate = jsonVal(raw, "createdate");
                            user_data.lastlogin = jsonVal(raw, "lastlogin");
                            parseSubscriptions(raw);
                        }
                    } else {
                        throw std::runtime_error("OwnerID mismatch or security error");
                    }
                }
            }
#ifdef _WIN32
            closesocket(client_fd);
#else
            close(client_fd);
#endif
        }

#ifdef _WIN32
        closesocket(server_fd);
        WSACleanup();
#else
        close(server_fd);
#endif
    }

    void forgot(const std::string& username, const std::string& email) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "forgot"},
            {"username", username},
            {"email", email},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        std::string raw = reqAuth(data);
        std::string resOwner = jsonVal(raw, "ownerid");
        std::string resSuccess = jsonVal(raw, "success");
        if (resOwner == ownerid || resSuccess == "false") {
            response.success = (resSuccess == "true");
            response.message = jsonVal(raw, "message");
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    std::string expirydaysleft(const std::string& type, int sub) {
        checkInit();
        if (sub >= (int)user_data.subscriptions.size()) return "0";
        try {
            long long expiry_sec = std::stoll(user_data.subscriptions[sub].expiry);
            time_t now = time(nullptr);
            time_t diff = expiry_sec - now;
            if (diff < 0) return "0";
            
            std::string t = type;
            for (auto& c : t) c = tolower(c);
            
            if (t == "months") {
                return std::to_string(diff / (30 * 24 * 3600));
            } else if (t == "days") {
                return std::to_string(diff / (24 * 3600));
            } else if (t == "hours") {
                return std::to_string(diff / 3600);
            }
            return "0";
        } catch (...) {
            return "0";
        }
    }
};

} // namespace KeyAuth

namespace elite {
    namespace auth = KeyAuth;
}
"""
    },
    "lua": {
        "elite.lua": """local Elite = {}
Elite.__index = Elite
 
function Elite.new(base_url)
    local self = setmetatable({
        base_url = (base_url or "https://auth.excheatsofficial.xyz"):gsub("/$",""),
        user_data = { username = "", ip = "", hwid = "", createdate = "", lastlogin = "", subscriptions = {} },
        response = { success = false, message = "" },
        app_data = { numUsers = "", numOnlineUsers = "", numKeys = "", version = "" },
        sessionid = nil,
        initialized = false
    }, Elite)
    return self
end
 
function SynDexAuth:jsonVal(json, key)
    local pattern = '"' .. key .. '"%s*:%s*"?([^",}]+)"?'
    local val = json:match(pattern)
    if val then return val:gsub('"', ''):gsub('^%s*(.-)%s*$', '%1') end
    return ""
end
 
function SynDexAuth:post(params)
    local parts = {}
    for k, v in pairs(params) do table.insert(parts, k.."="..tostring(v)) end
    local body = table.concat(parts, "&")
    local http = require("socket.http")
    local ltn12 = require("ltn12")
    local resp = {}
    
    local ok, code, headers, status = http.request{
        url = self.base_url.."/",
        method = "POST",
        headers = {
            ["content-type"] = "application/x-www-form-urlencoded",
            ["content-length"] = tostring(#body)
        },
        source = ltn12.source.string(body),
        sink = ltn12.sink.table(resp)
    }
    
    if not ok then
        self.response.success = false
        self.response.message = "Connection failed"
        return '{"success":false,"message":"Connection failed"}'
    end
    return table.concat(resp)
end
 
function SynDexAuth:checkInit()
    if not self.initialized then
        error("Call init() first")
    end
end
 
function SynDexAuth:init(name, ownerid, ver)
    self.name = name
    self.ownerid = ownerid
    self.version = ver or "1.0"
    
    local raw = self:post({type="init", name=name, ownerid=ownerid, ver=self.version})
    if raw == "Syndex_Invalid" then
        self.response.success = false
        self.response.message = "Application not found"
        error("Application not found")
    end
    local resOwner = self:jsonVal(raw, "ownerid")
    local resSuccess = self:jsonVal(raw, "success")
    
    if resOwner == ownerid or resSuccess == "false" then
        self.response.success = (resSuccess == "true")
        self.response.message = self:jsonVal(raw, "message")
        if self.response.success then
            self.sessionid = self:jsonVal(raw, "sessionid")
            self.initialized = true
            self.app_data.numUsers = self:jsonVal(raw, "numUsers")
            self.app_data.numOnlineUsers = self:jsonVal(raw, "numOnlineUsers")
            self.app_data.numKeys = self:jsonVal(raw, "numKeys")
            self.app_data.version = self:jsonVal(raw, "version")
        end
    else
        error("OwnerID mismatch or security error")
    end
end
 
function SynDexAuth:login(username, password)
    self:checkInit()
    local raw = self:post({
        type = "login",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        pass = password,
        hwid = "lua_hwid",
        sessionid = self.sessionid
    })
    local resOwner = self:jsonVal(raw, "ownerid")
    local resSuccess = self:jsonVal(raw, "success")
    
    if resOwner == self.ownerid or resSuccess == "false" then
        self.response.success = (resSuccess == "true")
        self.response.message = self:jsonVal(raw, "message")
        if self.response.success then
            self.user_data.username = self:jsonVal(raw, "username")
            self.user_data.ip = self:jsonVal(raw, "ip")
            self.user_data.hwid = self:jsonVal(raw, "hwid")
            self.user_data.createdate = self:jsonVal(raw, "createdate")
            self.user_data.lastlogin = self:jsonVal(raw, "lastlogin")
            
            self.user_data.subscriptions = {}
            local sub_arr = raw:match('"subscriptions"%s*:%s*%[(.-)%]')
            if sub_arr then
                for obj_str in sub_arr:gmatch("{(.-)}") do
                    local sub_data = {
                        subscription = self:jsonVal(obj_str, "subscription"),
                        expiry = self:jsonVal(obj_str, "expiry"),
                        timeleft = self:jsonVal(obj_str, "timeleft")
                    }
                    table.insert(self.user_data.subscriptions, sub_data)
                end
            end
        end
    else
        error("OwnerID mismatch or security error")
    end
end
 
function SynDexAuth:register(username, password, key)
    self:checkInit()
    local raw = self:post({
        type = "register",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        pass = password,
        key = key,
        hwid = "lua_hwid",
        sessionid = self.sessionid
    })
    local resOwner = self:jsonVal(raw, "ownerid")
    local resSuccess = self:jsonVal(raw, "success")
    
    if resOwner == self.ownerid or resSuccess == "false" then
        self.response.success = (resSuccess == "true")
        self.response.message = self:jsonVal(raw, "message")
        if self.response.success then
            self.user_data.username = self:jsonVal(raw, "username")
            self.user_data.ip = self:jsonVal(raw, "ip")
            self.user_data.hwid = self:jsonVal(raw, "hwid")
            self.user_data.createdate = self:jsonVal(raw, "createdate")
            self.user_data.lastlogin = self:jsonVal(raw, "lastlogin")
            
            self.user_data.subscriptions = {}
            local sub_arr = raw:match('"subscriptions"%s*:%s*%[(.-)%]')
            if sub_arr then
                for obj_str in sub_arr:gmatch("{(.-)}") do
                    local sub_data = {
                        subscription = self:jsonVal(obj_str, "subscription"),
                        expiry = self:jsonVal(obj_str, "expiry"),
                        timeleft = self:jsonVal(obj_str, "timeleft")
                    }
                    table.insert(self.user_data.subscriptions, sub_data)
                end
            end
        end
    else
        error("OwnerID mismatch or security error")
    end
end
 
function SynDexAuth:logout()
    self:checkInit()
    self:post({type="logout", name=self.name, ownerid=self.ownerid, sessionid=self.sessionid})
end
 
function SynDexAuth:web_login()
    self:checkInit()
    local url = "https://auth.excheatsofficial.xyz/weblogin?session=" .. self.sessionid
    local os_name = package.config:sub(1,1) == "\" and "windows" or "unix"
    if os_name == "windows" then
        os.execute('start "" "' .. url .. '"')
    else
        os.execute('open "' .. url .. '" || xdg-open "' .. url .. '"')
    end
    
    local socket = require("socket")
    local server = socket.bind("localhost", 1337)
    if not server then return end
    
    server:settimeout(60)
    local client = server:accept()
    if client then
        client:settimeout(10)
        local line = client:receive()
        if line and line:find("GET /handshake") then
            local path = line:match("GET%s+(%S+)")
            local query = path:match("%?(.*)$") or ""
            local user = query:match("user=([^&]+)") or ""
            local token = query:match("token=([^&]+)") or ""
            
            local html = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>"
            client:send(html)
            client:close()
            
            local raw = self:post({
                type = "login",
                name = self.name,
                ownerid = self.ownerid,
                username = user,
                token = token,
                hwid = "lua_hwid",
                sessionid = self.sessionid
            })
            local resOwner = self:jsonVal(raw, "ownerid")
            local resSuccess = self:jsonVal(raw, "success")
            if resOwner == self.ownerid or resSuccess == "false" then
                self.response.success = (resSuccess == "true")
                self.response.message = self:jsonVal(raw, "message")
                if self.response.success then
                    self.user_data.username = self:jsonVal(raw, "username")
                    self.user_data.ip = self:jsonVal(raw, "ip")
                    self.user_data.hwid = self:jsonVal(raw, "hwid")
                    self.user_data.createdate = self:jsonVal(raw, "createdate")
                    self.user_data.lastlogin = self:jsonVal(raw, "lastlogin")
                    
                    self.user_data.subscriptions = {}
                    local sub_arr = raw:match('"subscriptions"%s*:%s*%[(.-)%]')
                    if sub_arr then
                        for obj_str in sub_arr:gmatch("{(.-)}") do
                            local sub_data = {
                                subscription = self:jsonVal(obj_str, "subscription"),
                                expiry = self:jsonVal(obj_str, "expiry"),
                                timeleft = self:jsonVal(obj_str, "timeleft")
                            }
                            table.insert(self.user_data.subscriptions, sub_data)
                        end
                    end
                end
            else
                error("OwnerID mismatch or security error")
            end
        else
            client:close()
        end
    end
    server:close()
end
 
function SynDexAuth:forgot(username, email)
    self:checkInit()
    local raw = self:post({
        type = "forgot",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        email = email,
        sessionid = self.sessionid
    })
    local resOwner = self:jsonVal(raw, "ownerid")
    local resSuccess = self:jsonVal(raw, "success")
    if resOwner == self.ownerid or resSuccess == "false" then
        self.response.success = (resSuccess == "true")
        self.response.message = self:jsonVal(raw, "message")
    else
        error("OwnerID mismatch or security error")
    end
end
 
function SynDexAuth:expirydaysleft(type, sub)
    self:checkInit()
    local sub_idx = tonumber(sub) or 1
    local subscription = self.user_data.subscriptions[sub_idx]
    if not subscription then return "0" end
    
    local expiry_sec = tonumber(subscription.expiry) or 0
    local now_sec = os.time()
    local diff = expiry_sec - now_sec
    if diff < 0 then return "0" end
    
    local t = type:lower()
    if t == "months" then
        return tostring(math.floor(diff / (30 * 24 * 3600)))
    elseif t == "days" then
        return tostring(math.floor(diff / (24 * 3600)))
    elseif t == "hours" then
        return tostring(math.floor(diff / 3600))
    end
    return "0"
end
 
return SynDexAuth
"""
    },
    "powershell": {
        "Elite.psm1": """
<#
.SYNOPSIS
    ELITE Auth SDK for PowerShell.
.DESCRIPTION
    Thin wrapper around the ELITE Auth API.
#>

$script:ApiBase    = "https://auth.excheatsofficial.xyz"
$script:OwnerID    = "YOUR_OWNER_ID_HERE"
$script:AppName    = "YOUR_APP_NAME_HERE"
$script:AppVersion = "1.0"
$script:SessionID  = $null
$script:Initialized = $false

$script:UserData = [PSCustomObject]@{
    Username      = ""
    IP            = ""
    HWID          = ""
    CreateDate    = ""
    LastLogin     = ""
    Subscriptions = @()
}

$script:Response = [PSCustomObject]@{
    Success = $false
    Message = ""
}

$script:AppData = [PSCustomObject]@{
    NumUsers       = ""
    NumOnlineUsers = ""
    NumKeys        = ""
    Version        = ""
}

function Get-HWID {
    try {
        $uuid = (Get-WmiObject -Class Win32_ComputerSystemProduct -ErrorAction Stop).UUID
        return $uuid
    } catch {
        return [System.Environment]::MachineName
    }
}

function Invoke-SynDexRequest {
    param([hashtable]$Body)
    # Validate owner ID to prevent API tampering
    if ($script:OwnerID.Length -ne 10) {
        Write-Error "Invalid OwnerID — must be exactly 10 characters."
        return $null
    }
    $encoded = ($Body.GetEnumerator() | ForEach-Object {
        [uri]::EscapeDataString($_.Key) + "=" + [uri]::EscapeDataString($_.Value)
    }) -join "&"
    try {
        $resp = Invoke-RestMethod -Uri $script:ApiBase -Method Post             -ContentType "application/x-www-form-urlencoded"             -Body $encoded -ErrorAction Stop
        return $resp
    } catch {
        return $null
    }
}

function Initialize-SynDex {
    <#
    .SYNOPSIS Initialise the SDK and verify application status. #>
    [CmdletBinding()]
    param()
    if ($script:OwnerID.Length -ne 10) {
        Write-Error "[SynDex] Invalid OwnerID."
        return
    }
    $body = @{
        type      = "init"
        ver       = $script:AppVersion
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    $resp = Invoke-SynDexRequest -Body $body
    if ($null -eq $resp -or $resp -eq "Syndex_Invalid") {
        Write-Error "[SynDex] Init failed — server unreachable or invalid response."
        return
    }
    $script:SessionID   = $resp.sessionid
    $script:AppData.NumUsers       = $resp.appinfo.numUsers
    $script:AppData.NumOnlineUsers = $resp.appinfo.numOnlineUsers
    $script:AppData.NumKeys        = $resp.appinfo.numKeys
    $script:AppData.Version        = $resp.appinfo.ver
    $script:Initialized = $true
    Write-Host "[SynDex] Initialized. Session: $($script:SessionID)"
}

function Invoke-SynDexLogin {
    <#
    .SYNOPSIS Log in with username and password. #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Password
    )
    if (-not $script:Initialized) {
        Write-Error "[SynDex] Call Initialize-SynDex first."; return $false
    }
    $hwid = Get-HWID
    $body = @{
        type      = "login"
        username  = $Username
        pass      = $Password
        hwid      = $hwid
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    $resp = Invoke-SynDexRequest -Body $body
    if ($null -eq $resp -or $resp -eq "Syndex_Invalid") {
        $script:Response.Success = $false
        $script:Response.Message = "Invalid server response."
        return $false
    }
    $script:Response.Success = $resp.success -eq $true
    $script:Response.Message = $resp.message
    if ($script:Response.Success) {
        $script:UserData.Username   = $resp.info.username
        $script:UserData.IP         = $resp.info.ip
        $script:UserData.HWID       = $resp.info.hwid
        $script:UserData.CreateDate = $resp.info.createdate
        $script:UserData.LastLogin  = $resp.info.lastlogin
        $script:UserData.Subscriptions = $resp.info.subscriptions
    }
    return $script:Response.Success
}

function Invoke-SynDexRegister {
    <#
    .SYNOPSIS Register a new user account with a licence key. #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Password,
        [Parameter(Mandatory)][string]$LicenseKey,
        [string]$Email = ""
    )
    if (-not $script:Initialized) {
        Write-Error "[SynDex] Call Initialize-SynDex first."; return $false
    }
    $hwid = Get-HWID
    $body = @{
        type      = "register"
        username  = $Username
        pass      = $Password
        key       = $LicenseKey
        email     = $Email
        hwid      = $hwid
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    $resp = Invoke-SynDexRequest -Body $body
    if ($null -eq $resp -or $resp -eq "Syndex_Invalid") {
        $script:Response.Success = $false
        $script:Response.Message = "Invalid server response."
        return $false
    }
    $script:Response.Success = $resp.success -eq $true
    $script:Response.Message = $resp.message
    return $script:Response.Success
}

function Invoke-SynDexWebLogin {
    <#
    .SYNOPSIS Open a browser-based OAuth login and catch the callback on port 1337. #>
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) {
        Write-Error "[SynDex] Call Initialize-SynDex first."; return $false
    }
    $listener = [System.Net.HttpListener]::new()
    $listener.Prefixes.Add("http://localhost:1337/")
    $listener.Start()
    $loginUrl = "https://syndex.me/user/login?callback=http://localhost:1337/"
    Start-Process $loginUrl
    Write-Host "[SynDex] Browser opened. Waiting for OAuth callback on port 1337..."
    $ctx   = $listener.GetContext()
    $query = $ctx.Request.QueryString
    $listener.Stop()
    $token = $query["token"]
    if (-not $token) {
        $script:Response.Success = $false
        $script:Response.Message = "No token in OAuth callback."
        return $false
    }
    $body = @{
        type      = "web_login"
        token     = $token
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    $resp = Invoke-SynDexRequest -Body $body
    if ($null -eq $resp -or $resp -eq "Syndex_Invalid") {
        $script:Response.Success = $false
        $script:Response.Message = "Invalid server response."
        return $false
    }
    $script:Response.Success = $resp.success -eq $true
    $script:Response.Message = $resp.message
    if ($script:Response.Success) {
        $script:UserData.Username   = $resp.info.username
        $script:UserData.IP         = $resp.info.ip
        $script:UserData.HWID       = $resp.info.hwid
        $script:UserData.CreateDate = $resp.info.createdate
        $script:UserData.LastLogin  = $resp.info.lastlogin
        $script:UserData.Subscriptions = $resp.info.subscriptions
    }
    return $script:Response.Success
}

function Invoke-SynDexForgot {
    <#
    .SYNOPSIS Trigger a password-reset e-mail. #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Email
    )
    if (-not $script:Initialized) {
        Write-Error "[SynDex] Call Initialize-SynDex first."; return $false
    }
    $body = @{
        type      = "forgot"
        username  = $Username
        email     = $Email
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    $resp = Invoke-SynDexRequest -Body $body
    if ($null -eq $resp -or $resp -eq "Syndex_Invalid") {
        $script:Response.Success = $false
        $script:Response.Message = "Invalid server response."
        return $false
    }
    $script:Response.Success = $resp.success -eq $true
    $script:Response.Message = $resp.message
    return $script:Response.Success
}

function Get-ExpiryDaysLeft {
    <#
    .SYNOPSIS Return days left for a specific subscription. #>
    [CmdletBinding()]
    param(
        [string]$SubName  = "days",
        [int]   $SubIndex = 1
    )
    if ($script:UserData.Subscriptions.Count -eq 0) { return 0 }
    $sub = $script:UserData.Subscriptions | Where-Object { $_.subscription -eq $SubName } | Select-Object -First 1
    if ($null -eq $sub) { $sub = $script:UserData.Subscriptions[$SubIndex - 1] }
    if ($null -eq $sub) { return 0 }
    $expiry = [datetime]::Parse($sub.expiry)
    return [int]($expiry - [datetime]::UtcNow).TotalDays
}

Export-ModuleMember -Function Initialize-Elite, Invoke-EliteLogin, Invoke-EliteRegister, `
    Invoke-EliteWebLogin, Invoke-EliteForgot, Get-ExpiryDaysLeft
"""
    }
}

LANGUAGE_META = {
    "all":        {"label": "All SDKs",   "icon": "📦",  "ext": ".zip"},
    "python":     {"label": "Python",     "icon": "🐍",  "ext": ".py"},
    "csharp":     {"label": "C# (.NET)",  "icon": "🟦",  "ext": ".cs"},
    "java":       {"label": "Java",       "icon": "☕",  "ext": ".java"},
    "cpp":        {"label": "C++ Loader", "icon": "⚙️",  "ext": ".hpp"},
    "lua":        {"label": "Lua",        "icon": "🌙",  "ext": ".lua"},
    "powershell": {"label": "PowerShell", "icon": "📦",  "ext": ".ps1"},
}


def _render_sdk_content(
    content: str,
    api_key: str,
    app_id: str,
    app_name: str,
    owner_id_str: str,
    base_url: str | None = None,
    app_secret: str = "",
) -> str:
    content = content.replace("YOUR_API_KEY_HERE", api_key).replace("YOUR_API_KEY", api_key)
    content = content.replace("YOUR_APP_ID_HERE", app_id).replace("YOUR_APP_ID", app_id)
    content = content.replace("YOUR_APP_NAME_HERE", app_name)
    content = content.replace("YOUR_OWNER_ID_HERE", owner_id_str)
    content = content.replace("YOUR_APP_SECRET_HERE", app_secret or "")
    content = _apply_base_url(content, base_url)
    return content


def generate_sdk(
    language: str,
    api_key: str,
    app_id: str,
    app_name: str,
    owner_id_str: str,
    base_url: str | None = None,
    app_secret: str = "",
) -> bytes:
    """Generate SDK package containing ONLY the single SDK source file (no config.json, no extra files)."""
    if language == "all":
        return generate_all_sdks(
            api_key, app_id, app_name, owner_id_str, base_url=base_url, app_secret=app_secret
        )
    if language not in SDK_TEMPLATES:
        raise ValueError(f"Unsupported language: {language}")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, content in SDK_TEMPLATES[language].items():
            content = _render_sdk_content(
                content, api_key, app_id, app_name, owner_id_str, base_url=base_url, app_secret=app_secret
            )
            # Write strictly the single file directly at the root of the zip!
            zf.writestr(filename, content)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def generate_all_sdks(
    api_key: str,
    app_id: str,
    app_name: str,
    owner_id_str: str,
    base_url: str | None = None,
    app_secret: str = "",
) -> bytes:
    """Generate Unified ZIP containing ONLY the single SDK files (no config, no readme)."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for lang, files in SDK_TEMPLATES.items():
            for filename, content in files.items():
                content = _render_sdk_content(
                    content, api_key, app_id, app_name, owner_id_str, base_url=base_url, app_secret=app_secret
                )
                zf.writestr(filename, content)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def get_sdk_file(
    language: str,
    filename: str,
    api_key: str,
    app_id: str,
    app_name: str,
    owner_id_str: str,
    base_url: str | None = None,
    app_secret: str = "",
) -> str:
    """Get single processed SDK source file."""
    lang_files = SDK_TEMPLATES.get(language, {})
    content = None
    if filename in lang_files:
        content = lang_files[filename]
    else:
        for k, v in lang_files.items():
            if k.lower() == filename.lower():
                content = v
                break

    if content is None:
        if lang_files:
            content = next(iter(lang_files.values()))
        else:
            raise ValueError(f"File {filename} not found for {language}")

    return _render_sdk_content(
        content, api_key, app_id, app_name, owner_id_str, base_url=base_url, app_secret=app_secret
    )


def list_languages() -> list[dict]:
    return [{"id": k, **v} for k, v in LANGUAGE_META.items()]
