"""SDK generator for multiple programming languages — Pure Single File SDKs."""
from __future__ import annotations

import hashlib
import io
import secrets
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
        "elite.py": r'''"""ELITE Auth SDK for Python — ELITE SHIELD v6.0 (Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Anti-Modification Core Self-Attestation + Outdated SDK Gate + Zero-Secret Mode)."""
import requests
import hashlib
import hmac
import json
import secrets
import platform
import subprocess
import sys
import os
import ctypes
import threading
import time
import urllib.parse

# ── Pure-Python RFC 8032 Ed25519 Asymmetric Verifier (Zero External Crypto Deps) ──
_ED_P = (1 << 255) - 19
_ED_L = (1 << 252) + 27742317777372353535851937790883648493
_ED_D = (-121665 * pow(121666, _ED_P - 2, _ED_P)) % _ED_P
_ED_I = pow(2, (_ED_P - 1) // 4, _ED_P)
_ED_BY = (4 * pow(5, _ED_P - 2, _ED_P)) % _ED_P

def _ed_xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_ED_D * y * y + 1, _ED_P - 2, _ED_P) % _ED_P
    x = pow(xx, (_ED_P + 3) // 8, _ED_P)
    if (x * x - xx) % _ED_P != 0:
        x = (x * _ED_I) % _ED_P
    if x & 1:
        x = _ED_P - x
    return x

_ED_BX = _ed_xrecover(_ED_BY)
_ED_B = (_ED_BX % _ED_P, _ED_BY % _ED_P, 1, (_ED_BX * _ED_BY) % _ED_P)

def _ed_add(p1, p2):
    x1, y1, z1, t1 = p1
    x2, y2, z2, t2 = p2
    a = ((y1 - x1) * (y2 - x2)) % _ED_P
    b = ((y1 + x1) * (y2 + x2)) % _ED_P
    c = (2 * _ED_D * t1 * t2) % _ED_P
    d = (2 * z1 * z2) % _ED_P
    e, f, g, h = (b - a) % _ED_P, (d - c) % _ED_P, (d + c) % _ED_P, (b + a) % _ED_P
    return ((e * f) % _ED_P, (g * h) % _ED_P, (f * g) % _ED_P, (e * h) % _ED_P)

def _ed_mul(pt, e: int):
    q = (0, 1, 1, 0)
    while e > 0:
        if e & 1:
            q = _ed_add(q, pt)
        pt = _ed_add(pt, pt)
        e >>= 1
    return q

def _ed_decode(b: bytes):
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    if y >= _ED_P:
        return None
    xx = (y * y - 1) * pow(_ED_D * y * y + 1, _ED_P - 2, _ED_P) % _ED_P
    x = pow(xx, (_ED_P + 3) // 8, _ED_P)
    if (x * x - xx) % _ED_P != 0:
        x = (x * _ED_I) % _ED_P
    if (x * x - xx) % _ED_P != 0:
        return None
    if (x & 1) != sign:
        x = (_ED_P - x) % _ED_P
    return (x, y, 1, (x * y) % _ED_P)

def _ed25519_verify_hex(sig_hex: str, message: str, pub_hex: str) -> bool:
    try:
        sig = bytes.fromhex(sig_hex.strip())
        pub = bytes.fromhex(pub_hex.strip())
        if len(sig) != 64 or len(pub) != 32:
            return False
        a_pt = _ed_decode(pub)
        r_pt = _ed_decode(sig[:32])
        s_val = int.from_bytes(sig[32:], "little")
        if a_pt is None or r_pt is None or s_val >= _ED_L:
            return False
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + message.encode("utf-8")).digest(), "little") % _ED_L
        lhs = _ed_mul(_ED_B, s_val)
        rhs = _ed_add(r_pt, _ed_mul(a_pt, k))
        return (lhs[0] * rhs[2] - rhs[0] * lhs[2]) % _ED_P == 0 and (lhs[1] * rhs[2] - rhs[1] * lhs[2]) % _ED_P == 0
    except Exception:
        return False

class api:
    SDK_VERSION = "6.0.0"
    _EMBEDDED_SECRET_MASKED = [YOUR_APP_SECRET_XOR_BYTES]
    _EMBEDDED_SECRET_KEY = [YOUR_APP_SECRET_XOR_KEY]
    _EMBEDDED_CORE_MASKED = [YOUR_CORE_SHA256_XOR_BYTES]
    _EMBEDDED_CORE_KEY = [YOUR_CORE_SHA256_XOR_KEY]
    _SERVER_ED25519_PUBLIC_KEY = "YOUR_ED25519_PUBLIC_KEY_HERE"
    _DEFAULT_INJECTED_MODULES = [
        "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
        "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
        "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
        "api_log", "dir_watch", "snxhk", "vmcheck",
    ]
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

    @classmethod
    def _decode_embedded_secret(cls) -> str:
        try:
            if not cls._EMBEDDED_SECRET_MASKED or not cls._EMBEDDED_SECRET_KEY:
                return ""
            klen = len(cls._EMBEDDED_SECRET_KEY)
            raw = bytes(b ^ cls._EMBEDDED_SECRET_KEY[i % klen] for i, b in enumerate(cls._EMBEDDED_SECRET_MASKED))
            return raw.decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""

    def __init__(
        self,
        name: str,
        ownerid: str,
        version: str,
        base_url: str = "https://auth.excheatsofficial.xyz",
        secret: str = "",
    ):
        if len(ownerid) != 10:
            print("Invalid OwnerID — must be 10 chars")
            sys.exit(1)
        self.name = name
        self.ownerid = ownerid
        self.version = version
        self.base_url = base_url.rstrip("/")
        raw_secret = (secret or "").strip()
        self.secret = raw_secret if raw_secret else self._decode_embedded_secret()
        self.sessionid = None
        self.initialized = False
        self._anti_crack_enabled = True
        self._anti_crack_auto_ban = True
        self._cracker_signatures = list(self._DEFAULT_CRACKER_PROCS)
        self._window_keywords = list(self._DEFAULT_WINDOW_KEYWORDS)
        self._kernel_drivers = list(self._DEFAULT_KERNEL_DRIVERS)
        self._injected_modules = list(self._DEFAULT_INJECTED_MODULES)
        self._last_username = ""
        self._last_key = ""
        self._watchdog_started = False
        self._step_kat = False
        self._step_ac = False
        self._step_canon = False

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
        # Never report back over a compromised MITM/pinning/crypto channel (prevents recursion & data leak)
        action = getattr(self, "_anti_crack_action", "exit_only")
        if detection_type != "mitm" and action == "auto_blacklist":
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
        print(f"[ELITE SHIELD v5.0] Security violation detected ({detection_type}: {detected_tool}). Terminating.")
        os._exit(1)

# <ELITE_SHIELD_CORE>
    def _scan_anti_crack(self, username: str = "", key: str = ""):
        if not self._anti_crack_enabled:
            self._step_ac = True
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
            # 3. Native Windows debugger, remote debugger, NtQueryInformationProcess, inline API hook, injected DLL & driver checks
            try:
                k32 = ctypes.windll.kernel32
                ntdll = ctypes.windll.ntdll
                k32.GetCurrentProcess.restype = ctypes.c_void_p
                k32.GetCurrentProcessId.restype = ctypes.c_uint32
                k32.CheckRemoteDebuggerPresent.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_bool)]
                if k32.IsDebuggerPresent():
                    self._trigger_anti_crack("IsDebuggerPresent", "debugger", username, key)
                remote_dbg = ctypes.c_bool(False)
                if k32.CheckRemoteDebuggerPresent(k32.GetCurrentProcess(), ctypes.byref(remote_dbg)) and remote_dbg.value:
                    self._trigger_anti_crack("CheckRemoteDebuggerPresent", "debugger", username, key)

                # NtQueryInformationProcess(ProcessDebugPort=0x7 & ProcessDebugFlags=0x1F)
                ntdll.NtQueryInformationProcess.argtypes = [
                    ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)
                ]
                dbg_port = ctypes.c_void_p(0)
                if ntdll.NtQueryInformationProcess(k32.GetCurrentProcess(), 0x7, ctypes.byref(dbg_port), ctypes.sizeof(dbg_port), None) == 0:
                    if dbg_port.value:
                        self._trigger_anti_crack("NtQuery_ProcessDebugPort", "debugger", username, key)
                dbg_flags = ctypes.c_uint32(1)
                if ntdll.NtQueryInformationProcess(k32.GetCurrentProcess(), 0x1F, ctypes.byref(dbg_flags), ctypes.sizeof(dbg_flags), None) == 0:
                    if dbg_flags.value == 0:
                        self._trigger_anti_crack("NtQuery_ProcessDebugFlags", "debugger", username, key)

                # Inline API Hook / INT3 Software Breakpoint detector (blocks ScyllaHide, Frida, x64dbg detours)
                k32.GetModuleHandleA.restype = ctypes.c_void_p
                k32.GetModuleHandleA.argtypes = [ctypes.c_char_p]
                k32.GetProcAddress.restype = ctypes.c_void_p
                k32.GetProcAddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
                for mod_name, fn_name in (
                    (b"ntdll.dll", b"NtSetInformationThread"),
                    (b"ntdll.dll", b"NtQueryInformationProcess"),
                    (b"kernel32.dll", b"IsDebuggerPresent"),
                ):
                    hm = k32.GetModuleHandleA(mod_name)
                    addr = k32.GetProcAddress(hm, fn_name) if hm else None
                    if addr:
                        b0 = ctypes.c_ubyte.from_address(addr).value
                        if b0 in (0xCC, 0xE9, 0xEB):
                            self._trigger_anti_crack(f"api_hook:{fn_name.decode()}", "hook", username, key)

                # Loaded / Injected Cracker & Sandboxie DLL Scanner inside current process
                class _MODULEENTRY32W(ctypes.Structure):
                    _fields_ = [
                        ("dwSize", ctypes.c_uint32), ("th32ModuleID", ctypes.c_uint32),
                        ("th32ProcessID", ctypes.c_uint32), ("GlblcntUsage", ctypes.c_uint32),
                        ("ProccntUsage", ctypes.c_uint32), ("modBaseAddr", ctypes.c_void_p),
                        ("modBaseSize", ctypes.c_uint32), ("hModule", ctypes.c_void_p),
                        ("szModule", ctypes.c_wchar * 256), ("szExePath", ctypes.c_wchar * 260),
                    ]
                k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
                k32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
                k32.Module32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MODULEENTRY32W)]
                k32.Module32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MODULEENTRY32W)]
                k32.CloseHandle.argtypes = [ctypes.c_void_p]
                snap = k32.CreateToolhelp32Snapshot(0x00000018, k32.GetCurrentProcessId())
                inv_h = ctypes.c_void_p(-1).value
                if snap and snap != inv_h and snap != -1:
                    try:
                        me = _MODULEENTRY32W()
                        me.dwSize = ctypes.sizeof(_MODULEENTRY32W)
                        mods_low = [m.lower() for m in self._injected_modules if m]
                        if k32.Module32FirstW(snap, ctypes.byref(me)):
                            while True:
                                mname = (me.szModule or "").lower()
                                for bad_m in mods_low:
                                    if bad_m in mname:
                                        k32.CloseHandle(snap)
                                        self._trigger_anti_crack("injected_dll:" + me.szModule, "injection", username, key)
                                if not k32.Module32NextW(snap, ctypes.byref(me)):
                                    break
                    finally:
                        k32.CloseHandle(snap)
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
        self._step_ac = True

    def _get_binary_hash(self) -> str:
        try:
            target = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0] or __file__)
            if target and os.path.isfile(target):
                h = hashlib.sha256()
                with open(target, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
                return h.hexdigest()
        except Exception:
            pass
        return ""

    def _start_anti_crack_watchdog(self):
        if self._watchdog_started or not self._anti_crack_enabled:
            return
        self._watchdog_started = True
        def _loop():
            self._hide_thread_from_debugger()
            ticks = 0
            while True:
                time.sleep(3)
                self._scan_anti_crack()
                ticks += 1
                # Capped ~18s live ban/revocation heartbeat (faster than AuthLX 20s!)
                if ticks % 6 == 0 and self.initialized and self.sessionid:
                    try:
                        if not self.check():
                            print("[ELITE SHIELD v4.0] Live session revoked, banned, or expired. Terminating.")
                            os._exit(1)
                    except Exception:
                        pass
        threading.Thread(target=_loop, daemon=True).start()

    def set_allowed_hosts(self, hosts: list):
        self._allowed_hosts = [str(h).strip().lower() for h in (hosts or []) if str(h).strip()]

    def set_anti_crack_action(self, action: str = "exit_only"):
        """Set policy: 'exit_only' (safe default) or 'auto_blacklist'."""
        self._anti_crack_action = str(action or "exit_only").strip().lower()

    def get_security_status(self) -> dict:
        pub = (self._SERVER_ED25519_PUBLIC_KEY or "").strip()
        return {
            "protection": "ELITE-SHIELD-V6.0",
            "sdk_version": self.SDK_VERSION,
            "ed25519_full_body_active": len(pub) == 64,
            "zero_secret_mode": not bool(self.secret),
            "hmac_dual_layer_active": bool(self.secret),
            "core_seal_active": len(self._EMBEDDED_CORE_MASKED) == 64,
            "allowed_host_count": len(getattr(self, "_allowed_hosts", []) or []),
            "anti_crack_enabled": bool(self._anti_crack_enabled),
            "anti_crack_action": getattr(self, "_anti_crack_action", "exit_only"),
        }

    def _verify_shield_source_seal(self) -> bool:
        masked = getattr(self, "_EMBEDDED_CORE_MASKED", None)
        key = getattr(self, "_EMBEDDED_CORE_KEY", None)
        if not masked or not key or len(masked) != 64:
            return True
        try:
            klen = len(key)
            expected_digest = bytes(b ^ key[i % klen] for i, b in enumerate(masked)).decode("utf-8", errors="ignore")
            src_path = os.path.abspath(__file__)
            if not os.path.isfile(src_path):
                return True
            with open(src_path, "r", encoding="utf-8", errors="ignore") as f:
                src_text = f.read()
            start_tag, end_tag = "# <ELITE_SHIELD_CORE>", "# </ELITE_SHIELD_CORE>"
            s_idx = src_text.find(start_tag)
            e_idx = src_text.find(end_tag)
            if s_idx == -1 or e_idx == -1 or e_idx <= s_idx:
                print("[ELITE SHIELD CORRUPT] Security core markers stripped. Aborting.", flush=True)
                os._exit(1)
            inner = src_text[s_idx + len(start_tag):e_idx]
            norm = "\n".join(ln.strip() for ln in inner.splitlines() if ln.strip())
            actual_digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(actual_digest, expected_digest):
                print("[ELITE SHIELD CORRUPT] Security core code was modified or tampered. Aborting.", flush=True)
                os._exit(1)
            return True
        except SystemExit:
            raise
        except Exception:
            return False

    def _verify_shield_core_kat(self):
        kat_pk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
        kat_sig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
        if _ed25519_verify_hex(kat_sig, "", kat_pk) and self._verify_shield_source_seal():
            self._step_kat = True
        else:
            print("[ELITE SHIELD CORRUPT] Cryptographic KAT verification failed.", flush=True)
            os._exit(1)

    def _prepare_canonical_seal(self):
        chk = json.dumps({"b": 1, "a": 2}, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        if chk == '{"a":2,"b":1}':
            self._step_canon = True

    def _verify_response_sig(self, res: dict, sent_nonce: str, expected_mode: str):
        """Full-Body Canonical JSON Dual Cryptographic Verification (ELITE SHIELD v6.0):
        Authenticates 100% of EVERY field (subscriptions/expiry/timeleft, variables, download_url,
        file_hash, antiCrack.enabled, message) using BOTH RFC 8032 Ed25519 AND HMAC-SHA256."""
        if not isinstance(res, dict):
            return
        resp_nonce = str(res.get("nonce") or "")
        server_ts = str(res.get("server_ts") or "")
        sig = str(res.get("sig") or "")
        sig_mode = str(res.get("sig_mode") or "")
        sig_ver = str(res.get("sig_ver") or "")
        ed_sig = str(res.get("ed25519_sig") or "")

        if not sig or not server_ts or resp_nonce != sent_nonce:
            self._trigger_anti_crack("response_tamper:missing_or_mismatched_sig", "mitm")
        if sig_ver != "5":
            self._trigger_anti_crack("response_tamper:sig_version_downgrade", "mitm")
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

        # Canonicalize the ENTIRE JSON payload (excluding only sig & ed25519_sig)
        body_to_verify = {k: v for k, v in res.items() if k not in ("sig", "ed25519_sig")}
        canonical_payload = json.dumps(body_to_verify, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

        # 1. Verify Full-Body HMAC-SHA256
        expected_sig = hmac.new(sig_key.encode("utf-8"), canonical_payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            self._trigger_anti_crack("response_tamper:invalid_fullbody_hmac_sig", "mitm")

        # 2. Verify Full-Body Asymmetric RFC 8032 Ed25519 Signature (unforgeable even if RAM/secret is dumped!)
        pub_key = (self._SERVER_ED25519_PUBLIC_KEY or "").strip()
        if len(pub_key) == 64:
            if not ed_sig or not _ed25519_verify_hex(ed_sig, canonical_payload, pub_key):
                self._trigger_anti_crack("response_tamper:invalid_fullbody_ed25519_sig", "mitm")

    def _req(self, data: dict, verify_sig: bool = True):
        # Host Locking Guard (blocks DNS / URL redirect spoofing)
        allowed = getattr(self, "_allowed_hosts", None)
        if allowed:
            host = (urllib.parse.urlparse(self.base_url).hostname or "").lower()
            if host and host not in allowed:
                self._trigger_anti_crack("host_lock_violation:" + host, "mitm")

        self._step_kat = False
        self._step_ac = False
        self._step_canon = False
        self._verify_shield_core_kat()
        self._scan_anti_crack()
        self._prepare_canonical_seal()
        acc = (0x11A5C3 if self._step_kat else 0) ^ (0x22B6D4 if self._step_ac else 0) ^ (0x44D8F6 if self._step_canon else 0)
        shield_mask = f"{acc:06x}"

        payload = dict(data)
        sent_nonce = ""
        expected_mode = "v1"
        if verify_sig:
            sent_nonce = secrets.token_hex(16)
            ts_str = str(int(time.time()))
            payload["nonce"] = sent_nonce
            payload["ts"] = ts_str
            payload["sig_ver"] = "5"
            payload["sdk_ver"] = self.SDK_VERSION
            payload["shield_mask"] = shield_mask
            if self.secret:
                expected_mode = "v2"
                payload["sig_mode"] = "v2"
                proof_msg = f"{sent_nonce}|{ts_str}|{self.ownerid}|{self.name}".encode("utf-8")
                payload["client_proof"] = hmac.new(self.secret.encode("utf-8"), proof_msg, hashlib.sha256).hexdigest()
                shield_key = self.secret
            else:
                payload["sig_mode"] = "v1"
                shield_key = f"EA2:{self.ownerid}:{self.name}"
            sp_msg = f"{sent_nonce}|{ts_str}|{self.SDK_VERSION}|{shield_mask}|{self.ownerid}|{self.name}".encode("utf-8")
            payload["shield_proof"] = hmac.new(shield_key.encode("utf-8"), sp_msg, hashlib.sha256).hexdigest()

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
            if parsed.get("update_required"):
                latest = parsed.get("latest_sdk_version", "6.0.0")
                dl_url = parsed.get("sdk_download_url", "")
                print(f"[ELITE SHIELD v{self.SDK_VERSION}] SDK Update Required -> v{latest} | Download: {dl_url}")
        return parsed
# </ELITE_SHIELD_CORE>

    def check_sdk_update(self) -> dict:
        try:
            r = self._http.get(f"{self.base_url}/api/sdk/manifest", timeout=8)
            return r.json()
        except Exception as e:
            return {"success": False, "message": str(e)}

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
            "hash": self._get_binary_hash(),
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
                        if isinstance(ac.get("injectedModules"), list) and ac["injectedModules"]:
                            self._injected_modules = list(dict.fromkeys(self._injected_modules + [str(m) for m in ac["injectedModules"]]))
                    self._scan_anti_crack()
                    self._start_anti_crack_watchdog()
            else:
                print("Security error: OwnerID mismatch")
                sys.exit(1)

    def check(self) -> bool:
        """Live authenticated session heartbeat (detects mid-session ban/pause/expiry/forged token)."""
        self._check_init()
        data = {
            "type": "check",
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
            "username": self.user_data.username or self._last_username,
        }
        res = self._req(data, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return self.response.success
        return False

    def var(self, varid: str) -> str:
        """Fetch server-side protected variable (only delivered to valid authenticated sessions)."""
        self._check_init()
        data = {
            "type": "var",
            "varid": varid,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }
        res = self._req(data, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                return str(res.get("message") or "")
        return ""

    def set_user_var(self, key: str, value: str) -> bool:
        """Store a per-user cloud variable bound to the authenticated session."""
        self._check_init()
        res = self._req({
            "type": "set_user_var",
            "username": self.user_data.username or self._last_username,
            "key": key,
            "value": str(value),
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return self.response.success
        return False

    def get_user_var(self, key: str) -> str:
        """Fetch a per-user cloud variable bound to the authenticated session."""
        self._check_init()
        res = self._req({
            "type": "get_user_var",
            "username": self.user_data.username or self._last_username,
            "key": key,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                return str(res.get("message") or "")
        return ""

    def upgrade(self, username: str, key: str) -> bool:
        """Apply a license key to extend/upgrade an existing user account."""
        self._check_init()
        self._scan_anti_crack(username=username, key=key)
        res = self._req({
            "type": "upgrade",
            "username": username,
            "key": key,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return self.response.success
        return False

    def change_username(self, new_username: str) -> bool:
        """Rename the currently logged-in user account."""
        self._check_init()
        res = self._req({
            "type": "changeusername",
            "username": self.user_data.username or self._last_username,
            "new_username": new_username,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                self.user_data.username = new_username
                self._last_username = new_username
            return self.response.success
        return False

    def forgot_hwid(self, username: str, new_password: str) -> bool:
        """HWID-verified instant password reset."""
        self._check_init()
        res = self._req({
            "type": "forgot",
            "username": username,
            "new_password": new_password,
            "hwid": self._get_hwid(),
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return self.response.success
        return False

    def check_update(self) -> dict:
        """Check server for latest application version & direct update URL."""
        self._check_init()
        res = self._req({
            "type": "checkupdate",
            "ver": self.version,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict) and res.get("success"):
            info = res.get("info") or {}
            return {
                "update_available": str(info.get("update_available", "false")).lower() == "true",
                "latest_version": str(info.get("latest_version") or self.version),
                "download_url": str(info.get("download_url") or ""),
                "file_name": str(info.get("file_name") or ""),
                "file_hash": str(info.get("file_hash") or "").lower(),
            }
        return {"update_available": False, "latest_version": self.version, "download_url": "", "file_name": "", "file_hash": ""}

    def log(self, message: str) -> bool:
        """Send an audit/telemetry log event to your ELITE AUTH dashboard."""
        self._check_init()
        res = self._req({
            "type": "log",
            "message": message,
            "username": self.user_data.username or self._last_username,
            "hwid": self._get_hwid(),
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return self.response.success
        return False

    def download(self, fileid: str) -> bytes:
        """Download an authenticated Ed25519-signed file payload & verify its SHA-256 hash."""
        self._check_init()
        res = self._req({
            "type": "file",
            "fileid": fileid,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
            "format": "json",
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                info = res.get("info") or {}
                hex_data = str(info.get("contents") or "")
                expected_hash = str(info.get("file_hash") or "").lower()
                raw_bytes = bytes.fromhex(hex_data) if hex_data else b""
                if expected_hash and not hmac.compare_digest(hashlib.sha256(raw_bytes).hexdigest(), expected_hash):
                    self._trigger_anti_crack("file_download_sha256_mismatch", "mitm")
                return raw_bytes
        return b""

    def webhook(self, webid: str, params: str = "", body: str = "", conttype: str = "application/json") -> str:
        """Execute a server-side hidden webhook proxy (target URL never touches the client binary)."""
        self._check_init()
        res = self._req({
            "type": "webhook",
            "webid": str(webid),
            "params": params,
            "body": body,
            "conttype": conttype,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                info = res.get("info") or {}
                return str(info.get("response") or "")
        return ""

    def checkblacklist(self) -> bool:
        """Returns True if this client's IP/HWID/username is blacklisted, False if clean."""
        self._check_init()
        res = self._req({
            "type": "checkblacklist",
            "hwid": self._get_hwid(),
            "username": self.user_data.username or self._last_username,
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
        }, verify_sig=True)
        if isinstance(res, dict):
            info = res.get("info") or {}
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            return str(info.get("blacklisted", "false")).lower() == "true" or self.response.success
        return False

    def fetchStats(self) -> bool:
        """Refresh live application statistics (numUsers, numOnlineUsers, numKeys, version)."""
        self._check_init()
        res = self._req({
            "type": "fetchstats",
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }, verify_sig=True)
        if isinstance(res, dict):
            self.response.success = bool(res.get("success", False))
            self.response.message = res.get("message", "")
            if self.response.success:
                ai = res.get("appinfo") or {}
                self.app_data.numUsers = str(ai.get("numUsers", ""))
                self.app_data.numOnlineUsers = str(ai.get("numOnlineUsers", ""))
                self.app_data.numKeys = str(ai.get("numKeys", ""))
                self.app_data.version = str(ai.get("version", ""))
            return self.response.success
        return False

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
// KeyAuth.cs — ELITE Auth SDK (.NET) — ELITE SHIELD v5.1
// Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
// Chain-Aware TLS Cert Pinning + Host Locking + 18s Live Ban Monitor + Zero-Recursion MITM Guard
// NtQueryInformationProcess + Inline API Hook + Injected DLL + Kernel Driver Shield
// Usage: using Elite.Auth; (or using KeyAuth;)
// =====================================================

using System;
using System.Numerics;
using System.Security.Cryptography;
using System.Collections.Specialized;
using System.Text;
using System.Net;
using System.IO;
using System.Reflection;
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
        [DllImport("ntdll.dll", SetLastError = true)]
        private static extern int NtQueryInformationProcess(IntPtr processHandle, int processInformationClass, ref IntPtr processInformation, int processInformationLength, out int returnLength);
        [DllImport("ntdll.dll", SetLastError = true, EntryPoint = "NtQueryInformationProcess")]
        private static extern int NtQueryInformationProcessUint(IntPtr processHandle, int processInformationClass, ref uint processInformation, int processInformationLength, out int returnLength);
        [DllImport("kernel32.dll", CharSet = CharSet.Ansi, SetLastError = true)]
        private static extern IntPtr GetModuleHandle(string lpModuleName);
        [DllImport("kernel32.dll", CharSet = CharSet.Ansi, ExactSpelling = true, SetLastError = true)]
        private static extern IntPtr GetProcAddress(IntPtr hModule, string procName);
        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        private static extern IntPtr CreateFile(string lpFileName, uint dwDesiredAccess, uint dwShareMode, IntPtr lpSecurityAttributes, uint dwCreationDisposition, uint dwFlagsAndAttributes, IntPtr hTemplateFile);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool CloseHandle(IntPtr hObject);

        public const string SDK_VERSION = "6.0.0";
        private static readonly byte[] EMBEDDED_SECRET_MASKED = new byte[] { YOUR_APP_SECRET_XOR_BYTES };
        private static readonly byte[] EMBEDDED_SECRET_KEY = new byte[] { YOUR_APP_SECRET_XOR_KEY };
        private const string SERVER_ED25519_PUBLIC_KEY = "YOUR_ED25519_PUBLIC_KEY_HERE";
        private volatile bool stepKatOk = false;
        private volatile bool stepAcOk = false;
        private volatile bool stepCanonOk = false;
        private static readonly List<string> pinnedCertHashes = new List<string>();
        private readonly List<string> allowedHosts = new List<string>();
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
        private readonly List<string> injectedModules = new List<string>
        {
            "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
            "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
            "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
            "api_log", "dir_watch", "snxhk", "vmcheck"
        };

        private static string DecodeEmbeddedSecret()
        {
            if (EMBEDDED_SECRET_MASKED == null || EMBEDDED_SECRET_MASKED.Length == 0 || EMBEDDED_SECRET_KEY == null || EMBEDDED_SECRET_KEY.Length == 0)
                return "";
            byte[] plain = new byte[EMBEDDED_SECRET_MASKED.Length];
            for (int i = 0; i < plain.Length; i++)
                plain[i] = (byte)(EMBEDDED_SECRET_MASKED[i] ^ EMBEDDED_SECRET_KEY[i % EMBEDDED_SECRET_KEY.Length]);
            return Encoding.UTF8.GetString(plain).Trim();
        }

        private static string GetBinaryHash()
        {
            try
            {
                string path = Assembly.GetEntryAssembly()?.Location ?? Process.GetCurrentProcess().MainModule?.FileName;
                if (!string.IsNullOrEmpty(path) && File.Exists(path))
                {
                    using (var sha = SHA256.Create())
                    using (var fs = File.OpenRead(path))
                    {
                        byte[] h = sha.ComputeHash(fs);
                        var sb = new StringBuilder(64);
                        foreach (byte b in h) sb.Append(b.ToString("x2"));
                        return sb.ToString();
                    }
                }
            }
            catch { }
            return "";
        }

        /// <summary>Initialize ELITE AUTH app credentials (ELITE SHIELD v3.0)</summary>
        public api(string name, string ownerid, string version, string secret = "", string apiUrl = "https://auth.excheatsofficial.xyz/")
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
            this.secret = string.IsNullOrEmpty(cleanedSecret) ? DecodeEmbeddedSecret() : cleanedSecret;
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

        // ── Pure-C# RFC 8032 Ed25519 Asymmetric Signature Verifier (Zero NuGet Deps) ─
        private static readonly BigInteger ED_P = (BigInteger.One << 255) - 19;
        private static readonly BigInteger ED_L = (BigInteger.One << 252) + BigInteger.Parse("27742317777372353535851937790883648493");
        private static readonly BigInteger ED_D = EdMod(new BigInteger(-121665) * BigInteger.ModPow(121666, ED_P - 2, ED_P));
        private static readonly BigInteger ED_I = BigInteger.ModPow(2, (ED_P - 1) / 4, ED_P);
        private static readonly BigInteger[] ED_B = EdInitBase();

        private static BigInteger EdMod(BigInteger x) { var r = x % ED_P; return r.Sign < 0 ? r + ED_P : r; }
        private static BigInteger EdFromLittleEndianUnsigned(byte[] b, int off, int len)
        {
            byte[] buf = new byte[len + 1];
            Buffer.BlockCopy(b, off, buf, 0, len);
            return new BigInteger(buf);
        }
        private static byte[] HexToBytes(string hex)
        {
            if (string.IsNullOrEmpty(hex) || (hex.Length & 1) != 0) return null;
            byte[] b = new byte[hex.Length / 2];
            for (int i = 0; i < b.Length; i++) b[i] = Convert.ToByte(hex.Substring(i * 2, 2), 16);
            return b;
        }
        private static BigInteger[] EdInitBase()
        {
            BigInteger by = EdMod(4 * BigInteger.ModPow(5, ED_P - 2, ED_P));
            BigInteger xx = EdMod((by * by - 1) * BigInteger.ModPow(EdMod(ED_D * by * by + 1), ED_P - 2, ED_P));
            BigInteger bx = BigInteger.ModPow(xx, (ED_P + 3) / 8, ED_P);
            if (EdMod(bx * bx - xx) != 0) bx = EdMod(bx * ED_I);
            if (!bx.IsEven) bx = ED_P - bx;
            return new[] { bx, by, BigInteger.One, EdMod(bx * by) };
        }
        private static BigInteger[] EdAdd(BigInteger[] p1, BigInteger[] p2)
        {
            BigInteger a = EdMod((p1[1] - p1[0]) * (p2[1] - p2[0]));
            BigInteger b = EdMod((p1[1] + p1[0]) * (p2[1] + p2[0]));
            BigInteger c = EdMod(2 * ED_D * p1[3] * p2[3]);
            BigInteger d = EdMod(2 * p1[2] * p2[2]);
            BigInteger e = EdMod(b - a), f = EdMod(d - c), g = EdMod(d + c), h = EdMod(b + a);
            return new[] { EdMod(e * f), EdMod(g * h), EdMod(f * g), EdMod(e * h) };
        }
        private static BigInteger[] EdMul(BigInteger[] pt, BigInteger e)
        {
            BigInteger[] q = new[] { BigInteger.Zero, BigInteger.One, BigInteger.One, BigInteger.Zero };
            BigInteger[] cur = pt;
            while (e > 0)
            {
                if (!e.IsEven) q = EdAdd(q, cur);
                cur = EdAdd(cur, cur);
                e >>= 1;
            }
            return q;
        }
        private static BigInteger[] EdDecodePoint(byte[] b, int off)
        {
            byte[] tmp = new byte[32];
            Buffer.BlockCopy(b, off, tmp, 0, 32);
            int sign = (tmp[31] >> 7) & 1;
            tmp[31] &= 0x7F;
            BigInteger y = EdFromLittleEndianUnsigned(tmp, 0, 32);
            if (y >= ED_P) return null;
            BigInteger xx = EdMod((y * y - 1) * BigInteger.ModPow(EdMod(ED_D * y * y + 1), ED_P - 2, ED_P));
            BigInteger x = BigInteger.ModPow(xx, (ED_P + 3) / 8, ED_P);
            if (EdMod(x * x - xx) != 0) x = EdMod(x * ED_I);
            if (EdMod(x * x - xx) != 0) return null;
            if ((x.IsEven ? 0 : 1) != sign) x = EdMod(ED_P - x);
            return new[] { x, y, BigInteger.One, EdMod(x * y) };
        }
        private static bool VerifyEd25519Hex(string sigHex, string message, string pubHex)
        {
            try
            {
                byte[] sig = HexToBytes(sigHex);
                byte[] pub = HexToBytes(pubHex);
                if (sig == null || pub == null || sig.Length != 64 || pub.Length != 32) return false;
                BigInteger[] aPt = EdDecodePoint(pub, 0);
                BigInteger[] rPt = EdDecodePoint(sig, 0);
                BigInteger sVal = EdFromLittleEndianUnsigned(sig, 32, 32);
                if (aPt == null || rPt == null || sVal >= ED_L) return false;
                byte[] msgBytes = Encoding.UTF8.GetBytes(message);
                byte[] hashIn = new byte[64 + msgBytes.Length];
                Buffer.BlockCopy(sig, 0, hashIn, 0, 32);
                Buffer.BlockCopy(pub, 0, hashIn, 32, 32);
                Buffer.BlockCopy(msgBytes, 0, hashIn, 64, msgBytes.Length);
                byte[] h;
                using (var sha512 = SHA512.Create()) h = sha512.ComputeHash(hashIn);
                BigInteger k = EdFromLittleEndianUnsigned(h, 0, 64) % ED_L;
                BigInteger[] lhs = EdMul(ED_B, sVal);
                BigInteger[] rhs = EdAdd(rPt, EdMul(aPt, k));
                return EdMod(lhs[0] * rhs[2] - rhs[0] * lhs[2]) == 0 && EdMod(lhs[1] * rhs[2] - rhs[1] * lhs[2]) == 0;
            }
            catch { return false; }
        }

        private string lastRawResponse = "";
        private volatile bool antiCrackAutoBlacklist = false;
        private int terminatingFlag = 0;

        // Pure-C# RFC 8259 Canonical JSON Serializer (matches Python sort_keys=True, separators=(',',':'), ensure_ascii=True)
        private static string CanonicalizeJsonExcluding(string raw, params string[] excludeTopKeys)
        {
            if (string.IsNullOrEmpty(raw)) return "";
            var skip = new HashSet<string>(excludeTopKeys ?? new string[0]);
            int pos = 0;
            object root = ParseJsonVal(raw, ref pos);
            var sb = new StringBuilder(raw.Length);
            WriteCanonical(root, sb, skip, true);
            return sb.ToString();
        }
        private static void SkipJsonWs(string s, ref int p)
        {
            while (p < s.Length && (s[p] == ' ' || s[p] == '\t' || s[p] == '\r' || s[p] == '\n')) p++;
        }
        private static string ParseJsonStr(string s, ref int p)
        {
            if (p >= s.Length || s[p] != '"') throw new FormatException("JSON string expected");
            p++;
            var sb = new StringBuilder();
            while (p < s.Length)
            {
                char c = s[p++];
                if (c == '"') return sb.ToString();
                if (c == '\\')
                {
                    if (p >= s.Length) throw new FormatException("EOF in escape");
                    char e = s[p++];
                    switch (e)
                    {
                        case '"': sb.Append('"'); break;
                        case '\\': sb.Append('\\'); break;
                        case '/': sb.Append('/'); break;
                        case 'b': sb.Append('\b'); break;
                        case 'f': sb.Append('\f'); break;
                        case 'n': sb.Append('\n'); break;
                        case 'r': sb.Append('\r'); break;
                        case 't': sb.Append('\t'); break;
                        case 'u':
                            int code = Convert.ToInt32(s.Substring(p, 4), 16);
                            p += 4;
                            sb.Append((char)code);
                            break;
                        default: throw new FormatException("Bad JSON escape");
                    }
                }
                else sb.Append(c);
            }
            throw new FormatException("Unterminated JSON string");
        }
        private sealed class RawJsonNumber { public string Raw; public RawJsonNumber(string r) { Raw = r; } }
        private static object ParseJsonVal(string s, ref int p)
        {
            SkipJsonWs(s, ref p);
            if (p >= s.Length) throw new FormatException("Unexpected EOF");
            char c = s[p];
            if (c == '{')
            {
                p++;
                var map = new SortedDictionary<string, object>(StringComparer.Ordinal);
                SkipJsonWs(s, ref p);
                if (p < s.Length && s[p] == '}') { p++; return map; }
                while (true)
                {
                    SkipJsonWs(s, ref p);
                    string k = ParseJsonStr(s, ref p);
                    SkipJsonWs(s, ref p);
                    if (p >= s.Length || s[p] != ':') throw new FormatException("Expected :");
                    p++;
                    map[k] = ParseJsonVal(s, ref p);
                    SkipJsonWs(s, ref p);
                    if (p < s.Length && s[p] == ',') { p++; continue; }
                    if (p < s.Length && s[p] == '}') { p++; return map; }
                    throw new FormatException("Expected , or }");
                }
            }
            if (c == '[')
            {
                p++;
                var list = new List<object>();
                SkipJsonWs(s, ref p);
                if (p < s.Length && s[p] == ']') { p++; return list; }
                while (true)
                {
                    list.Add(ParseJsonVal(s, ref p));
                    SkipJsonWs(s, ref p);
                    if (p < s.Length && s[p] == ',') { p++; continue; }
                    if (p < s.Length && s[p] == ']') { p++; return list; }
                    throw new FormatException("Expected , or ]");
                }
            }
            if (c == '"') return ParseJsonStr(s, ref p);
            if (c == 't' && p + 4 <= s.Length && s.Substring(p, 4) == "true") { p += 4; return true; }
            if (c == 'f' && p + 5 <= s.Length && s.Substring(p, 5) == "false") { p += 5; return false; }
            if (c == 'n' && p + 4 <= s.Length && s.Substring(p, 4) == "null") { p += 4; return null; }
            int start = p;
            if (s[p] == '-') p++;
            while (p < s.Length && ((s[p] >= '0' && s[p] <= '9') || s[p] == '.' || s[p] == 'e' || s[p] == 'E' || s[p] == '+' || s[p] == '-')) p++;
            if (p == start) throw new FormatException("Invalid JSON token");
            return new RawJsonNumber(s.Substring(start, p - start));
        }
        private static void EscapeCanonicalStr(string s, StringBuilder sb)
        {
            sb.Append('"');
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c == '"') sb.Append("\\\"");
                else if (c == '\\') sb.Append("\\\\");
                else if (c == '\b') sb.Append("\\b");
                else if (c == '\f') sb.Append("\\f");
                else if (c == '\n') sb.Append("\\n");
                else if (c == '\r') sb.Append("\\r");
                else if (c == '\t') sb.Append("\\t");
                else if (c < 0x20 || c > 0x7E) sb.AppendFormat("\\u{0:x4}", (int)c);
                else sb.Append(c);
            }
            sb.Append('"');
        }
        private static void WriteCanonical(object val, StringBuilder sb, HashSet<string> excludeTop, bool isTop)
        {
            if (val == null) { sb.Append("null"); return; }
            if (val is bool) { sb.Append(((bool)val) ? "true" : "false"); return; }
            if (val is RawJsonNumber) { sb.Append(((RawJsonNumber)val).Raw); return; }
            if (val is string) { EscapeCanonicalStr((string)val, sb); return; }
            var list = val as List<object>;
            if (list != null)
            {
                sb.Append('[');
                for (int i = 0; i < list.Count; i++)
                {
                    if (i > 0) sb.Append(',');
                    WriteCanonical(list[i], sb, null, false);
                }
                sb.Append(']');
                return;
            }
            var map = val as SortedDictionary<string, object>;
            if (map != null)
            {
                sb.Append('{');
                bool first = true;
                foreach (var kv in map)
                {
                    if (isTop && excludeTop != null && excludeTop.Contains(kv.Key)) continue;
                    if (!first) sb.Append(',');
                    first = false;
                    EscapeCanonicalStr(kv.Key, sb);
                    sb.Append(':');
                    WriteCanonical(kv.Value, sb, null, false);
                }
                sb.Append('}');
            }
        }

        public void SetAntiCrackAutoBlacklist(bool enabled) { antiCrackAutoBlacklist = enabled; }

        public void SetAllowedHosts(IEnumerable<string> hosts)
        {
            allowedHosts.Clear();
            if (hosts == null) return;
            foreach (var h in hosts)
                if (!string.IsNullOrWhiteSpace(h)) allowedHosts.Add(h.Trim().ToLowerInvariant());
        }

        public static void AddPinnedCert(string sha256Hex)
        {
            if (!string.IsNullOrWhiteSpace(sha256Hex))
                pinnedCertHashes.Add(sha256Hex.Trim().ToLowerInvariant());
        }

        private void VerifyShieldCoreKat()
        {
            const string katPk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
            const string katSig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b";
            if (!VerifyEd25519Hex(katSig, "", katPk))
            {
                error("[ELITE SHIELD CORRUPT] Cryptographic KAT self-test failed.");
                TerminateProcess(GetCurrentProcess(), 1);
                return;
            }
            stepKatOk = true;
        }

        private void PrepareCanonicalSeal()
        {
            try
            {
                string chk = CanonicalizeJsonExcluding("{\"b\":1,\"a\":2}");
                if (chk == "{\"a\":2,\"b\":1}")
                    stepCanonOk = true;
            }
            catch { }
        }

        public string checkSdkUpdate()
        {
            try
            {
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
                ServicePointManager.ServerCertificateValidationCallback = assertSSL;
                using (var wc = new WebClient())
                {
                    wc.Proxy = null;
                    string u = endpointUrl.TrimEnd('/') + "/api/sdk/manifest";
                    return wc.DownloadString(u);
                }
            }
            catch { return ""; }
        }

        private void VerifyResponseSignature(ResponseStruct json, string sentNonce, string expectedMode)
        {
            if (json == null || string.IsNullOrEmpty(sentNonce)) return;
            if (string.IsNullOrEmpty(json.sig) || string.IsNullOrEmpty(json.server_ts) || json.nonce != sentNonce)
            {
                ReportCrackAndTerminate("response_tamper:missing_or_mismatched_sig", "mitm");
            }
            if (json.sig_ver != "5")
            {
                ReportCrackAndTerminate("response_tamper:sig_version_downgrade", "mitm");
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
            // Full-Body Canonical JSON Verification (authenticates 100% of EVERY field!)
            string canonicalPayload = "";
            try { canonicalPayload = CanonicalizeJsonExcluding(lastRawResponse, "sig", "ed25519_sig"); }
            catch { ReportCrackAndTerminate("response_tamper:invalid_json_ast", "mitm"); }

            string expectedSig = ComputeHmacSha256Hex(sigKey, canonicalPayload);
            if (!ConstantTimeEquals(json.sig, expectedSig))
            {
                ReportCrackAndTerminate("response_tamper:invalid_fullbody_hmac_sig", "mitm");
            }
            // Asymmetric Full-Body RFC 8032 Ed25519 Verification (unforgeable even if RAM/secret is dumped!)
            if (!string.IsNullOrEmpty(SERVER_ED25519_PUBLIC_KEY) && SERVER_ED25519_PUBLIC_KEY.Length == 64)
            {
                if (string.IsNullOrEmpty(json.ed25519_sig) || !VerifyEd25519Hex(json.ed25519_sig, canonicalPayload, SERVER_ED25519_PUBLIC_KEY))
                {
                    ReportCrackAndTerminate("response_tamper:invalid_fullbody_ed25519_sig", "mitm");
                }
            }
        }

        // ── Zero-Recursion Anti-Crack Shield ──────────────
        private void ReportCrackAndTerminate(string detectedTool, string detectionType, string username = "", string key = "")
        {
            if (Interlocked.Exchange(ref terminatingFlag, 1) != 0)
            {
                TerminateProcess(GetCurrentProcess(), 1);
                Environment.Exit(1);
            }
            if (detectionType != "mitm" && antiCrackAutoBlacklist)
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
            }
            error("ELITE SHIELD v5.0 violation detected (" + detectionType + ": " + detectedTool + ").");
            TerminateProcess(GetCurrentProcess(), 1);
        }

        public void ScanAntiCrack(string username = "", string key = "")
        {
            if (!antiCrackEnabled) { stepAcOk = true; return; }
            try
            {
                // 1. Managed + Native + Remote + NtQueryInformationProcess debugger checks
                bool remoteDbg = false;
                CheckRemoteDebuggerPresent(GetCurrentProcess(), ref remoteDbg);
                if (Debugger.IsAttached || IsDebuggerPresent() || remoteDbg)
                {
                    ReportCrackAndTerminate("DebuggerAttached", "debugger", username, key);
                }
                IntPtr dbgPort = IntPtr.Zero;
                int retLen;
                if (NtQueryInformationProcess(GetCurrentProcess(), 0x7, ref dbgPort, IntPtr.Size, out retLen) == 0 && dbgPort != IntPtr.Zero)
                {
                    ReportCrackAndTerminate("NtQuery_ProcessDebugPort", "debugger", username, key);
                }
                uint dbgFlags = 1;
                if (NtQueryInformationProcessUint(GetCurrentProcess(), 0x1F, ref dbgFlags, sizeof(uint), out retLen) == 0 && dbgFlags == 0)
                {
                    ReportCrackAndTerminate("NtQuery_ProcessDebugFlags", "debugger", username, key);
                }

                // 1b. Inline API Hook / INT3 Software Breakpoint Scanner (catches ScyllaHide, Frida, x64dbg detours)
                string[,] hookTargets = new string[,] {
                    { "ntdll.dll", "NtSetInformationThread" },
                    { "ntdll.dll", "NtQueryInformationProcess" },
                    { "kernel32.dll", "IsDebuggerPresent" }
                };
                for (int hi = 0; hi < hookTargets.GetLength(0); hi++)
                {
                    IntPtr hMod = GetModuleHandle(hookTargets[hi, 0]);
                    IntPtr fnAddr = (hMod != IntPtr.Zero) ? GetProcAddress(hMod, hookTargets[hi, 1]) : IntPtr.Zero;
                    if (fnAddr != IntPtr.Zero)
                    {
                        byte b0 = Marshal.ReadByte(fnAddr);
                        if (b0 == 0xCC || b0 == 0xE9 || b0 == 0xEB)
                        {
                            ReportCrackAndTerminate("api_hook:" + hookTargets[hi, 1], "hook", username, key);
                        }
                    }
                }

                // 1c. Injected Cracker / Sandboxie DLL Scanner inside current process
                try
                {
                    foreach (ProcessModule pm in Process.GetCurrentProcess().Modules)
                    {
                        string mname = (pm.ModuleName ?? "").ToLowerInvariant();
                        foreach (string badMod in injectedModules)
                        {
                            if (!string.IsNullOrEmpty(badMod) && mname.Contains(badMod.ToLowerInvariant()))
                            {
                                ReportCrackAndTerminate("injected_dll:" + pm.ModuleName, "injection", username, key);
                            }
                        }
                    }
                }
                catch { }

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
            stepAcOk = true;
        }

        private void StartAntiCrackWatchdog()
        {
            if (watchdogStarted || !antiCrackEnabled) return;
            watchdogStarted = true;
            Thread t = new Thread(() =>
            {
                HideCurrentThreadFromDebugger();
                int ticks = 0;
                while (true)
                {
                    Thread.Sleep(3000);
                    ScanAntiCrack();
                    ticks++;
                    if (ticks % 6 == 0 && initialized && !string.IsNullOrEmpty(sessionid))
                    {
                        try
                        {
                            if (!check())
                            {
                                TerminateProcess(GetCurrentProcess(), 1);
                            }
                        }
                        catch { }
                    }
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
            [DataMember(IsRequired = false)] public string sig_ver { get; set; }
            [DataMember(IsRequired = false)] public string ed25519_sig { get; set; }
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
            [DataMember(IsRequired = false)] public string contents    { get; set; }
            [DataMember(IsRequired = false)] public string file_hash   { get; set; }
            [DataMember(IsRequired = false)] public string response    { get; set; }
            [DataMember(IsRequired = false)] public string blacklisted { get; set; }
        }

        [DataContract]
        private class AntiCrackConfigStruct
        {
            [DataMember(IsRequired = false)] public bool enabled { get; set; }
            [DataMember(IsRequired = false)] public bool autoBan { get; set; }
            [DataMember(IsRequired = false)] public List<string> signatures { get; set; }
            [DataMember(IsRequired = false)] public List<string> windowKeywords { get; set; }
            [DataMember(IsRequired = false)] public List<string> kernelDrivers { get; set; }
            [DataMember(IsRequired = false)] public List<string> injectedModules { get; set; }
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
                ["hwid"]    = GetHardenedHwid(),
                ["hash"]    = GetBinaryHash()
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
                        if (json.appinfo.antiCrack.injectedModules != null)
                        {
                            foreach (var mod in json.appinfo.antiCrack.injectedModules)
                                if (!string.IsNullOrWhiteSpace(mod) && !injectedModules.Contains(mod))
                                    injectedModules.Add(mod);
                        }
                    }
                    ScanAntiCrack();
                    StartAntiCrackWatchdog();
                }
                else { error("Init failed: " + response.message); TerminateProcess(GetCurrentProcess(), 1); }
            }
            else { error("Owner ID mismatch. Please verify your ownerid."); TerminateProcess(GetCurrentProcess(), 1); }
        }

        // ── Live Authenticated Heartbeat & Protected Server Variable ─
        public bool check()
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]      = "check",
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid(),
                ["username"]  = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return false;
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success;
        }

        public string var(string varid)
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]      = "var",
                ["varid"]     = varid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return "";
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success ? (json.message ?? "") : "";
        }

        public bool set_user_var(string key, string value)
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]      = "set_user_var",
                ["username"]  = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername,
                ["key"]       = key,
                ["value"]     = value ?? "",
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return false;
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success;
        }

        public string get_user_var(string key)
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]      = "get_user_var",
                ["username"]  = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername,
                ["key"]       = key,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return "";
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success ? (json.message ?? "") : "";
        }

        public bool upgrade(string username, string key)
        {
            CheckInit();
            ScanAntiCrack(username, key);
            var vals = new NameValueCollection
            {
                ["type"]      = "upgrade",
                ["username"]  = username,
                ["key"]       = key,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return false;
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success;
        }

        public bool change_username(string newUsername)
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]         = "changeusername",
                ["username"]     = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername,
                ["new_username"] = newUsername,
                ["sessionid"]    = sessionid,
                ["name"]         = name,
                ["ownerid"]      = ownerid,
                ["hwid"]         = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return false;
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            if (json.success) { user_data.username = newUsername; lastUsername = newUsername; }
            return json.success;
        }

        public bool forgot_hwid(string username, string newPassword)
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]         = "forgot",
                ["username"]     = username,
                ["new_password"] = newPassword,
                ["hwid"]         = GetHardenedHwid(),
                ["sessionid"]    = sessionid,
                ["name"]         = name,
                ["ownerid"]      = ownerid
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return false;
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success;
        }

        public string check_update()
        {
            CheckInit();
            var vals = new NameValueCollection
            {
                ["type"]      = "checkupdate",
                ["ver"]       = version,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            };
            string sentNonce, expectedMode;
            var resp = req(vals, true, out sentNonce, out expectedMode);
            if (string.IsNullOrEmpty(resp)) return "";
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success ? (json.message ?? "") : "";
        }

        public void log(string message)
        {
            CheckInit();
            string _n, _m;
            req(new NameValueCollection
            {
                ["type"]      = "log",
                ["message"]   = message,
                ["username"]  = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername,
                ["hwid"]      = GetHardenedHwid(),
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            }, true, out _n, out _m);
        }

        public byte[] download(string fileid)
        {
            CheckInit();
            string sentNonce, expectedMode;
            var resp = req(new NameValueCollection
            {
                ["type"]      = "file",
                ["fileid"]    = fileid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid(),
                ["format"]    = "json"
            }, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            if (!json.success || json.info == null || string.IsNullOrEmpty(json.info.contents)) return new byte[0];
            byte[] data = HexToBytes(json.info.contents) ?? new byte[0];
            if (!string.IsNullOrEmpty(json.info.file_hash))
            {
                using (var sha = SHA256.Create())
                {
                    string actual = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
                    if (!ConstantTimeEquals(actual, json.info.file_hash.ToLowerInvariant()))
                        ReportCrackAndTerminate("file_download_sha256_mismatch", "mitm");
                }
            }
            return data;
        }

        public string webhook(string webid, string param = "", string body = "", string conttype = "application/json")
        {
            CheckInit();
            string sentNonce, expectedMode;
            var resp = req(new NameValueCollection
            {
                ["type"]      = "webhook",
                ["webid"]     = webid,
                ["params"]    = param,
                ["body"]      = body,
                ["conttype"]  = conttype,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            }, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return (json.success && json.info != null) ? (json.info.response ?? "") : "";
        }

        public bool checkblacklist()
        {
            CheckInit();
            string sentNonce, expectedMode;
            var resp = req(new NameValueCollection
            {
                ["type"]      = "checkblacklist",
                ["hwid"]      = GetHardenedHwid(),
                ["username"]  = !string.IsNullOrEmpty(user_data.username) ? user_data.username : lastUsername,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            }, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            return json.success || (json.info != null && json.info.blacklisted == "true");
        }

        public bool fetchStats()
        {
            CheckInit();
            string sentNonce, expectedMode;
            var resp = req(new NameValueCollection
            {
                ["type"]      = "fetchstats",
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid,
                ["hwid"]      = GetHardenedHwid()
            }, true, out sentNonce, out expectedMode);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            VerifyResponseSignature(json, sentNonce, expectedMode);
            load_response(json);
            if (json.success && json.appinfo != null)
            {
                app_data.numUsers = json.appinfo.numUsers;
                app_data.numOnlineUsers = json.appinfo.numOnlineUsers;
                app_data.numKeys = json.appinfo.numKeys;
                app_data.version = json.appinfo.version;
            }
            return json.success;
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
                if (allowedHosts.Count > 0)
                {
                    string h = new Uri(endpointUrl).Host.ToLowerInvariant();
                    if (!allowedHosts.Contains(h))
                    {
                        ReportCrackAndTerminate("host_lock_violation:" + h, "mitm");
                        return "";
                    }
                }
                if (attachProof)
                {
                    stepKatOk = false;
                    stepAcOk = false;
                    stepCanonOk = false;
                    VerifyShieldCoreKat();
                    ScanAntiCrack();
                    PrepareCanonicalSeal();
                    int maskVal = (stepKatOk ? 0x11A5C3 : 0) ^ (stepAcOk ? 0x22B6D4 : 0) ^ (stepCanonOk ? 0x44D8F6 : 0);
                    string shieldMask = maskVal.ToString("x6");

                    sentNonce = GenerateNonce();
                    string tsStr = DateTimeOffset.UtcNow.ToUnixTimeSeconds().ToString();
                    data["nonce"] = sentNonce;
                    data["ts"] = tsStr;
                    data["sig_ver"] = "5";
                    data["sdk_ver"] = SDK_VERSION;
                    data["shield_mask"] = shieldMask;
                    string shieldKey;
                    if (!string.IsNullOrEmpty(secret))
                    {
                        expectedMode = "v2";
                        data["sig_mode"] = "v2";
                        // Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
                        data["client_proof"] = ComputeHmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name);
                        shieldKey = secret;
                    }
                    else
                    {
                        data["sig_mode"] = "v1";
                        shieldKey = "EA2:" + ownerid + ":" + name;
                    }
                    data["shield_proof"] = ComputeHmacSha256Hex(shieldKey, sentNonce + "|" + tsStr + "|" + SDK_VERSION + "|" + shieldMask + "|" + ownerid + "|" + name);
                }
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
                ServicePointManager.ServerCertificateValidationCallback = assertSSL;
                using (var wc = new WebClient())
                {
                    // Completely bypass Windows/Fiddler/HTTP Debugger/Burp system proxies
                    wc.Proxy = null;
                    wc.Headers[HttpRequestHeader.ContentType] = "application/x-www-form-urlencoded";
                    byte[] resp = wc.UploadValues(endpointUrl, data);
                    string rawText = Encoding.UTF8.GetString(resp);
                    lastRawResponse = rawText;
                    return rawText;
                }
            }
            catch (WebException ex)
            {
                string detail = ex.Message;
                HttpWebResponse hwr = ex.Response as HttpWebResponse;
                if (hwr != null)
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

        // Strict TLS validation + Chain-Aware Cert Pinning + MITM Proxy Certificate Blocker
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
            if (pinnedCertHashes.Count > 0)
            {
                bool matched = false;
                using (var sha = SHA256.Create())
                {
                    var leafHash = BitConverter.ToString(sha.ComputeHash(cert.GetRawCertData())).Replace("-", "").ToLowerInvariant();
                    if (pinnedCertHashes.Contains(leafHash)) matched = true;
                    if (!matched && chain != null)
                    {
                        foreach (var el in chain.ChainElements)
                        {
                            var eh = BitConverter.ToString(sha.ComputeHash(el.Certificate.GetRawCertData())).Replace("-", "").ToLowerInvariant();
                            if (pinnedCertHashes.Contains(eh)) { matched = true; break; }
                        }
                    }
                }
                if (!matched) { TerminateProcess(GetCurrentProcess(), 1); return false; }
            }
            return true;
        }

        public static void error(string msg)
        {
            System.Windows.Forms.MessageBox.Show(msg, "ELITE SHIELD");
        }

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
            : base(name, ownerid, version, secret ?? "", apiUrl) { }
    }
}
"""
    },
    "java": {
        "Elite.java": r"""package elite.auth;

// =====================================================
// Elite.java — ELITE Auth SDK (Java 11+) — ELITE SHIELD v5.1
// Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
// Host Locking + 18s Live Ban Monitor + Zero-Recursion MITM Guard + Loopback-Only web_login
// =====================================================

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.lang.management.ManagementFactory;
import java.math.BigInteger;
import java.net.InetAddress;
import java.net.ProxySelector;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicBoolean;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class api {
    private final String baseUrl;
    private final String secret;
    // Strict Anti-MITM HttpClient: bypasses system/Fiddler/Burp/HTTP Debugger proxies
    private final HttpClient client = HttpClient.newBuilder()
        .proxy(ProxySelector.of(null))
        .connectTimeout(Duration.ofSeconds(10))
        .build();
    private final SecureRandom secureRandom = new SecureRandom();

    public String name;
    public String ownerid;
    public String version;
    public static final String SDK_VERSION = "6.0.0";
    private String sessionid = "";
    private boolean initialized = false;
    private volatile boolean antiCrackEnabled = true;
    private volatile boolean watchdogStarted = false;
    private volatile boolean stepKatOk = false;
    private volatile boolean stepAcOk = false;
    private volatile boolean stepCanonOk = false;
    private volatile String lastUsername = "";
    private volatile String lastKey = "";

    private final List<String> crackerSignatures = new CopyOnWriteArrayList<>(Arrays.asList(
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
        "frida", "frida-server", "ghinjector", "ksdumper", "megadumper",
        "recaf", "jbytemod", "bytecodeviewer", "jadx"
    ));
    private final List<String> kernelDriverDevices = new CopyOnWriteArrayList<>(Arrays.asList(
        "\\\\.\\TitanHide", "\\\\.\\ScyllaHide", "\\\\.\\HyperHide", "\\\\.\\SharpOD",
        "\\\\.\\KProcessHacker2", "\\\\.\\KProcessHacker3", "\\\\.\\DBKProcList64",
        "\\\\.\\CEDRIVER73", "\\\\.\\HttpDebuggerDrv", "\\\\.\\PROCMON24"
    ));

    private static final int[] EMBEDDED_SECRET_MASKED = new int[]{ YOUR_APP_SECRET_XOR_BYTES };
    private static final int[] EMBEDDED_SECRET_KEY = new int[]{ YOUR_APP_SECRET_XOR_KEY };
    private static final String SERVER_ED25519_PUBLIC_KEY = "YOUR_ED25519_PUBLIC_KEY_HERE";
    private final List<String> allowedHosts = new CopyOnWriteArrayList<>();

    // ── Pure-Java RFC 8032 Ed25519 Verifier (Zero External JARs) ──
    private static final BigInteger ED_P = BigInteger.ONE.shiftLeft(255).subtract(BigInteger.valueOf(19));
    private static final BigInteger ED_L = BigInteger.ONE.shiftLeft(252).add(new BigInteger("27742317777372353535851937790883648493"));
    private static final BigInteger ED_D = BigInteger.valueOf(-121665).multiply(BigInteger.valueOf(121666).modInverse(ED_P)).mod(ED_P);
    private static final BigInteger ED_I = BigInteger.TWO.modPow(ED_P.subtract(BigInteger.ONE).divide(BigInteger.valueOf(4)), ED_P);
    private static final BigInteger[] ED_B = edInitBase();

    private static BigInteger edFromLE(byte[] b, int off, int len) {
        byte[] rev = new byte[len];
        for (int i = 0; i < len; i++) rev[len - 1 - i] = b[off + i];
        return new BigInteger(1, rev);
    }
    private static byte[] hexToBytes(String hex) {
        if (hex == null || (hex.length() & 1) != 0) return null;
        byte[] out = new byte[hex.length() / 2];
        for (int i = 0; i < out.length; i++) out[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
        return out;
    }
    private static BigInteger[] edInitBase() {
        BigInteger by = BigInteger.valueOf(4).multiply(BigInteger.valueOf(5).modInverse(ED_P)).mod(ED_P);
        BigInteger xx = by.multiply(by).subtract(BigInteger.ONE).multiply(ED_D.multiply(by).multiply(by).add(BigInteger.ONE).modInverse(ED_P)).mod(ED_P);
        BigInteger bx = xx.modPow(ED_P.add(BigInteger.valueOf(3)).divide(BigInteger.valueOf(8)), ED_P);
        if (!bx.multiply(bx).subtract(xx).mod(ED_P).equals(BigInteger.ZERO)) bx = bx.multiply(ED_I).mod(ED_P);
        if (bx.testBit(0)) bx = ED_P.subtract(bx);
        return new BigInteger[]{ bx, by, BigInteger.ONE, bx.multiply(by).mod(ED_P) };
    }
    private static BigInteger[] edAdd(BigInteger[] p1, BigInteger[] p2) {
        BigInteger a = p1[1].subtract(p1[0]).multiply(p2[1].subtract(p2[0])).mod(ED_P);
        BigInteger b = p1[1].add(p1[0]).multiply(p2[1].add(p2[0])).mod(ED_P);
        BigInteger c = BigInteger.TWO.multiply(ED_D).multiply(p1[3]).multiply(p2[3]).mod(ED_P);
        BigInteger d = BigInteger.TWO.multiply(p1[2]).multiply(p2[2]).mod(ED_P);
        BigInteger e = b.subtract(a).mod(ED_P), f = d.subtract(c).mod(ED_P), g = d.add(c).mod(ED_P), h = b.add(a).mod(ED_P);
        return new BigInteger[]{ e.multiply(f).mod(ED_P), g.multiply(h).mod(ED_P), f.multiply(g).mod(ED_P), e.multiply(h).mod(ED_P) };
    }
    private static BigInteger[] edMul(BigInteger[] pt, BigInteger e) {
        BigInteger[] q = new BigInteger[]{ BigInteger.ZERO, BigInteger.ONE, BigInteger.ONE, BigInteger.ZERO };
        BigInteger[] cur = pt;
        while (e.signum() > 0) {
            if (e.testBit(0)) q = edAdd(q, cur);
            cur = edAdd(cur, cur);
            e = e.shiftRight(1);
        }
        return q;
    }
    private static BigInteger[] edDecodePoint(byte[] b, int off) {
        byte[] tmp = Arrays.copyOfRange(b, off, off + 32);
        int sign = (tmp[31] >>> 7) & 1;
        tmp[31] &= 0x7F;
        BigInteger y = edFromLE(tmp, 0, 32);
        if (y.compareTo(ED_P) >= 0) return null;
        BigInteger xx = y.multiply(y).subtract(BigInteger.ONE).multiply(ED_D.multiply(y).multiply(y).add(BigInteger.ONE).modInverse(ED_P)).mod(ED_P);
        BigInteger x = xx.modPow(ED_P.add(BigInteger.valueOf(3)).divide(BigInteger.valueOf(8)), ED_P);
        if (!x.multiply(x).subtract(xx).mod(ED_P).equals(BigInteger.ZERO)) x = x.multiply(ED_I).mod(ED_P);
        if (!x.multiply(x).subtract(xx).mod(ED_P).equals(BigInteger.ZERO)) return null;
        if ((x.testBit(0) ? 1 : 0) != sign) x = ED_P.subtract(x).mod(ED_P);
        return new BigInteger[]{ x, y, BigInteger.ONE, x.multiply(y).mod(ED_P) };
    }
    public static boolean verifyEd25519Hex(String sigHex, String message, String pubHex) {
        try {
            byte[] sig = hexToBytes(sigHex.trim());
            byte[] pub = hexToBytes(pubHex.trim());
            if (sig == null || pub == null || sig.length != 64 || pub.length != 32) return false;
            BigInteger[] aPt = edDecodePoint(pub, 0);
            BigInteger[] rPt = edDecodePoint(sig, 0);
            BigInteger sVal = edFromLE(sig, 32, 32);
            if (aPt == null || rPt == null || sVal.compareTo(ED_L) >= 0) return false;
            MessageDigest md = MessageDigest.getInstance("SHA-512");
            md.update(sig, 0, 32);
            md.update(pub, 0, 32);
            md.update(message.getBytes(StandardCharsets.UTF_8));
            BigInteger k = edFromLE(md.digest(), 0, 64).mod(ED_L);
            BigInteger[] lhs = edMul(ED_B, sVal);
            BigInteger[] rhs = edAdd(rPt, edMul(aPt, k));
            return lhs[0].multiply(rhs[2]).subtract(rhs[0].multiply(lhs[2])).mod(ED_P).equals(BigInteger.ZERO)
                && lhs[1].multiply(rhs[2]).subtract(rhs[1].multiply(lhs[2])).mod(ED_P).equals(BigInteger.ZERO);
        } catch (Exception e) {
            return false;
        }
    }

    public void setAllowedHosts(List<String> hosts) {
        allowedHosts.clear();
        if (hosts != null) {
            for (String h : hosts) if (h != null && !h.isBlank()) allowedHosts.add(h.trim().toLowerCase(Locale.ROOT));
        }
    }

    private static String decodeEmbeddedSecret() {
        if (EMBEDDED_SECRET_MASKED.length == 0 || EMBEDDED_SECRET_KEY.length == 0) return "";
        byte[] plain = new byte[EMBEDDED_SECRET_MASKED.length];
        for (int i = 0; i < plain.length; i++) {
            plain[i] = (byte) (EMBEDDED_SECRET_MASKED[i] ^ EMBEDDED_SECRET_KEY[i % EMBEDDED_SECRET_KEY.length]);
        }
        return new String(plain, StandardCharsets.UTF_8).trim();
    }

    public api(String name, String ownerid, String version) {
        this(name, ownerid, version, "https://auth.excheatsofficial.xyz", "");
    }

    public api(String name, String ownerid, String version, String baseUrl) {
        this(name, ownerid, version, baseUrl, "");
    }

    public api(String name, String ownerid, String version, String baseUrl, String appSecret) {
        if (ownerid == null || ownerid.length() != 10) {
            throw new IllegalArgumentException("Invalid OwnerID — must be 10 chars");
        }
        this.name = name;
        this.ownerid = ownerid;
        this.version = version;
        this.baseUrl = baseUrl.replaceAll("/$", "");
        String cleaned = (appSecret == null) ? "" : appSecret.trim();
        this.secret = cleaned.isEmpty() ? decodeEmbeddedSecret() : cleaned;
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

    // ── Cryptographic Helpers (HMAC-SHA256 & Anti-Replay) ──
    private String generateNonce() {
        byte[] buf = new byte[16];
        secureRandom.nextBytes(buf);
        return toHex(buf);
    }

    private static String toHex(byte[] bytes) {
        StringBuilder sb = new StringBuilder(bytes.length * 2);
        for (byte b : bytes) {
            sb.append(String.format("%02x", b & 0xff));
        }
        return sb.toString();
    }

    private static String sha256Hex(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("SHA-256");
            return toHex(md.digest(input.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private static String hmacSha256Hex(String key, String message) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return toHex(mac.doFinal(message.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private String getHardenedHwid() {
        StringBuilder sb = new StringBuilder();
        sb.append(System.getProperty("os.name", "")).append("|");
        sb.append(System.getProperty("os.arch", "")).append("|");
        sb.append(System.getProperty("user.name", "")).append("|");
        try {
            sb.append(InetAddress.getLocalHost().getHostName()).append("|");
        } catch (Exception ignored) {}
        if (System.getProperty("os.name", "").toLowerCase(Locale.ROOT).contains("win")) {
            try {
                Process p = new ProcessBuilder("reg", "query",
                    "HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Cryptography", "/v", "MachineGuid")
                    .redirectErrorStream(true).start();
                try (BufferedReader br = new BufferedReader(new InputStreamReader(p.getInputStream()))) {
                    String ln;
                    while ((ln = br.readLine()) != null) {
                        if (ln.contains("MachineGuid")) {
                            sb.append(ln.trim());
                            break;
                        }
                    }
                }
                p.waitFor();
            } catch (Exception ignored) {}
        }
        return sha256Hex(sb.toString()).substring(0, 32).toUpperCase(Locale.ROOT);
    }

    private volatile boolean antiCrackAutoBlacklist = false;
    private final AtomicBoolean terminating = new AtomicBoolean(false);

    public void setAntiCrackAutoBlacklist(boolean enabled) { this.antiCrackAutoBlacklist = enabled; }

    // ── Zero-Recursion Anti-Crack, Anti-JDWP, Anti-Agent Shield ──
    private void reportCrackAndTerminate(String detectedTool, String detectionType, String username, String key) {
        if (!terminating.compareAndSet(false, true)) {
            Runtime.getRuntime().halt(1);
        }
        if (!"mitm".equals(detectionType) && antiCrackAutoBlacklist) {
            try {
                Map<String, String> payload = new LinkedHashMap<>();
                payload.put("type", "anticrack");
                payload.put("name", name);
                payload.put("ownerid", ownerid);
                payload.put("sessionid", sessionid != null ? sessionid : "");
                payload.put("hwid", getHardenedHwid());
                payload.put("username", (username != null && !username.isEmpty()) ? username
                    : (!lastUsername.isEmpty() ? lastUsername : user_data.username));
                payload.put("key", (key != null && !key.isEmpty()) ? key : lastKey);
                payload.put("detected_tool", detectedTool);
                payload.put("detection_type", detectionType);
                reqRaw(payload);
            } catch (Exception ignored) {}
        }
        System.err.println("[ELITE SHIELD v5.0] Security violation detected ("
            + detectionType + ": " + detectedTool + "). Terminating.");
        Runtime.getRuntime().halt(1);
    }

    public void scanAntiCrack() {
        scanAntiCrack("", "");
    }

    public void scanAntiCrack(String username, String key) {
        if (!antiCrackEnabled) { stepAcOk = true; return; }
        try {
            // 1. JVM Debugger / JavaAgent / Bytecode Instrumentation Detection
            for (String arg : ManagementFactory.getRuntimeMXBean().getInputArguments()) {
                String low = arg.toLowerCase(Locale.ROOT);
                if (low.contains("jdwp") || low.contains("-xdebug") || low.contains("-javaagent:") || low.contains("xrunjdwp")) {
                    reportCrackAndTerminate("jvm_debugger_or_agent:" + arg, "debugger", username, key);
                }
            }

            // 2. MITM Proxy System Properties & Env Check
            for (String prop : new String[]{"http.proxyHost", "https.proxyHost"}) {
                String pv = System.getProperty(prop, "").toLowerCase(Locale.ROOT);
                if (!pv.isEmpty() && (pv.contains("127.0.0.1") || pv.contains("localhost") || pv.contains("fiddler") || pv.contains("burp"))) {
                    reportCrackAndTerminate("mitm_prop:" + prop, "mitm", username, key);
                }
            }
            for (String envK : new String[]{"HTTP_PROXY", "HTTPS_PROXY"}) {
                String ev = System.getenv(envK);
                if (ev != null) {
                    String lv = ev.toLowerCase(Locale.ROOT);
                    if (lv.contains("127.0.0.1") || lv.contains("localhost") || lv.contains("fiddler") || lv.contains("charles") || lv.contains("burp") || lv.contains("mitm")) {
                        reportCrackAndTerminate("mitm_env:" + envK, "mitm", username, key);
                    }
                }
            }

            // 3. Hosts File Tampering Check
            boolean isWin = System.getProperty("os.name", "").toLowerCase(Locale.ROOT).contains("win");
            String hostsPath = isWin ? "C:\\Windows\\System32\\drivers\\etc\\hosts" : "/etc/hosts";
            try {
                String authHost = URI.create(baseUrl).getHost();
                if (authHost != null && Files.exists(Paths.get(hostsPath))) {
                    String target = authHost.toLowerCase(Locale.ROOT);
                    for (String rawLine : Files.readAllLines(Paths.get(hostsPath), StandardCharsets.UTF_8)) {
                        String clean = rawLine.split("#", 2)[0].trim().toLowerCase(Locale.ROOT);
                        if (clean.contains(target)) {
                            reportCrackAndTerminate("hosts_tamper:" + target, "hosts", username, key);
                        }
                    }
                }
            } catch (Exception ignored) {}

            // 4. Kernel Anti-Debug / Cheat / HTTP Debugger Drivers (Windows)
            if (isWin) {
                for (String drv : kernelDriverDevices) {
                    try {
                        if (new File(drv).exists()) {
                            reportCrackAndTerminate("kernel_driver:" + drv, "driver", username, key);
                        }
                    } catch (Exception ignored) {}
                }
            }

            // 5. Native Process Scan via Java ProcessHandle API
            ProcessHandle.allProcesses().forEach(ph -> {
                ph.info().command().ifPresent(cmd -> {
                    String base = Paths.get(cmd).getFileName().toString().toLowerCase(Locale.ROOT);
                    if (base.endsWith(".exe")) base = base.substring(0, base.length() - 4);
                    for (String sigRaw : crackerSignatures) {
                        String sig = sigRaw.trim().toLowerCase(Locale.ROOT).replace(".exe", "");
                        if (sig.isEmpty()) continue;
                        if ((sig.length() < 3 && base.equals(sig))
                                || (sig.length() >= 3 && (base.equals(sig) || base.contains(sig)))) {
                            reportCrackAndTerminate(base, "process", username, key);
                        }
                    }
                });
            });
        } catch (Exception ignored) {}
        stepAcOk = true;
    }

    private void startAntiCrackWatchdog() {
        if (watchdogStarted || !antiCrackEnabled) return;
        watchdogStarted = true;
        Thread t = new Thread(() -> {
            int ticks = 0;
            while (true) {
                try {
                    Thread.sleep(3000);
                    scanAntiCrack();
                    ticks++;
                    if (ticks % 6 == 0 && initialized && sessionid != null && !sessionid.isEmpty()) {
                        if (!check()) {
                            Runtime.getRuntime().halt(1);
                        }
                    }
                } catch (InterruptedException e) {
                    break;
                } catch (Exception ignored) {}
            }
        }, "elite-shield-watchdog");
        t.setDaemon(true);
        t.start();
    }

    public boolean check() {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "check");
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success;
    }

    public String var(String varid) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "var");
        data.put("varid", varid);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return "";
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success ? response.message : "";
    }

    public boolean set_user_var(String key, String value) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "set_user_var");
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        data.put("key", key);
        data.put("value", value == null ? "" : value);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success;
    }

    public String get_user_var(String key) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "get_user_var");
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        data.put("key", key);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return "";
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success ? response.message : "";
    }

    public boolean upgrade(String username, String key) {
        checkInit();
        scanAntiCrack(username, key);
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "upgrade");
        data.put("username", username);
        data.put("key", key);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success;
    }

    public boolean change_username(String newUsername) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "changeusername");
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        data.put("new_username", newUsername);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        if (response.success) { user_data.username = newUsername; lastUsername = newUsername; }
        return response.success;
    }

    public boolean forgot_hwid(String username, String newPassword) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "forgot");
        data.put("username", username);
        data.put("new_password", newPassword);
        data.put("hwid", getHardenedHwid());
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success;
    }

    public String check_update() {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "checkupdate");
        data.put("ver", version);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return "";
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success ? response.message : "";
    }

    public void log(String message) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "log");
        data.put("message", message);
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        data.put("hwid", getHardenedHwid());
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        reqAuth(data);
    }

    public byte[] download(String fileid) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "file");
        data.put("fileid", fileid);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        data.put("format", "json");
        String raw = reqAuth(data);
        if (raw.isEmpty()) return new byte[0];
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        if (!response.success) return new byte[0];
        String hex = jsonVal(raw, "contents");
        if (hex.isEmpty() || (hex.length() & 1) != 0) return new byte[0];
        byte[] out = new byte[hex.length() / 2];
        for (int i = 0; i < out.length; i++) {
            out[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
        }
        String expectedHash = jsonVal(raw, "file_hash").toLowerCase(Locale.ROOT);
        if (!expectedHash.isEmpty()) {
            try {
                String actual = toHex(MessageDigest.getInstance("SHA-256").digest(out));
                if (!MessageDigest.isEqual(actual.getBytes(StandardCharsets.UTF_8), expectedHash.getBytes(StandardCharsets.UTF_8))) {
                    reportCrackAndTerminate("file_download_sha256_mismatch", "mitm", "", "");
                }
            } catch (Exception ignored) {}
        }
        return out;
    }

    public String webhook(String webid, String params, String body, String conttype) {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "webhook");
        data.put("webid", webid);
        data.put("params", params == null ? "" : params);
        data.put("body", body == null ? "" : body);
        data.put("conttype", (conttype == null || conttype.isEmpty()) ? "application/json" : conttype);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return "";
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success ? jsonVal(raw, "response") : "";
    }

    public boolean checkblacklist() {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "checkblacklist");
        data.put("hwid", getHardenedHwid());
        data.put("username", (user_data.username != null && !user_data.username.isEmpty()) ? user_data.username : lastUsername);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        return response.success || "true".equals(jsonVal(raw, "blacklisted"));
    }

    public boolean fetchStats() {
        checkInit();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "fetchstats");
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());
        String raw = reqAuth(data);
        if (raw.isEmpty()) return false;
        response.success = "true".equals(jsonVal(raw, "success"));
        response.message = jsonVal(raw, "message");
        if (response.success) {
            app_data.numUsers = jsonVal(raw, "numUsers");
            app_data.numOnlineUsers = jsonVal(raw, "numOnlineUsers");
            app_data.numKeys = jsonVal(raw, "numKeys");
            app_data.version = jsonVal(raw, "version");
        }
        return response.success;
    }

    private void parseJsonStringArray(String raw, String fieldName, List<String> dest, boolean lower) {
        String needle = "\"" + fieldName + "\":[";
        int pos = raw.indexOf(needle);
        if (pos == -1) return;
        int start = pos + needle.length();
        int end = raw.indexOf(']', start);
        if (end == -1) return;
        String arr = raw.substring(start, end);
        int q1 = 0;
        while ((q1 = arr.indexOf('"', q1)) != -1) {
            int q2 = arr.indexOf('"', q1 + 1);
            if (q2 == -1) break;
            String val = arr.substring(q1 + 1, q2);
            if (lower) val = val.toLowerCase(Locale.ROOT);
            if (!val.isEmpty() && !dest.contains(val)) dest.add(val);
            q1 = q2 + 1;
        }
    }

    // ── Pure-Java RFC 8259 Canonical JSON Serializer (Zero External JARs) ──
    private static final class RawNum {
        final String raw;
        RawNum(String r) { this.raw = r; }
    }
    private static final class JsonCursor {
        final String s;
        int p = 0;
        JsonCursor(String s) { this.s = s; }
        void ws() { while (p < s.length() && " \t\r\n".indexOf(s.charAt(p)) >= 0) p++; }
        String str() {
            if (p >= s.length() || s.charAt(p) != '"') throw new IllegalArgumentException("Expected string");
            p++;
            StringBuilder sb = new StringBuilder();
            while (p < s.length()) {
                char c = s.charAt(p++);
                if (c == '"') return sb.toString();
                if (c == '\\') {
                    if (p >= s.length()) throw new IllegalArgumentException("EOF escape");
                    char e = s.charAt(p++);
                    switch (e) {
                        case '"': sb.append('"'); break;
                        case '\\': sb.append('\\'); break;
                        case '/': sb.append('/'); break;
                        case 'b': sb.append('\b'); break;
                        case 'f': sb.append('\f'); break;
                        case 'n': sb.append('\n'); break;
                        case 'r': sb.append('\r'); break;
                        case 't': sb.append('\t'); break;
                        case 'u':
                            int code = Integer.parseInt(s.substring(p, p + 4), 16);
                            p += 4;
                            sb.append((char) code);
                            break;
                        default: throw new IllegalArgumentException("Bad escape");
                    }
                } else sb.append(c);
            }
            throw new IllegalArgumentException("Unterminated string");
        }
        Object val() {
            ws();
            if (p >= s.length()) throw new IllegalArgumentException("EOF");
            char c = s.charAt(p);
            if (c == '{') {
                p++;
                TreeMap<String, Object> m = new TreeMap<>();
                ws();
                if (p < s.length() && s.charAt(p) == '}') { p++; return m; }
                while (true) {
                    ws();
                    String k = str();
                    ws();
                    if (p >= s.length() || s.charAt(p) != ':') throw new IllegalArgumentException("Expected :");
                    p++;
                    m.put(k, val());
                    ws();
                    if (p < s.length() && s.charAt(p) == ',') { p++; continue; }
                    if (p < s.length() && s.charAt(p) == '}') { p++; return m; }
                    throw new IllegalArgumentException("Expected , or }");
                }
            }
            if (c == '[') {
                p++;
                List<Object> arr = new ArrayList<>();
                ws();
                if (p < s.length() && s.charAt(p) == ']') { p++; return arr; }
                while (true) {
                    arr.add(val());
                    ws();
                    if (p < s.length() && s.charAt(p) == ',') { p++; continue; }
                    if (p < s.length() && s.charAt(p) == ']') { p++; return arr; }
                    throw new IllegalArgumentException("Expected , or ]");
                }
            }
            if (c == '"') return str();
            if (s.startsWith("true", p)) { p += 4; return Boolean.TRUE; }
            if (s.startsWith("false", p)) { p += 5; return Boolean.FALSE; }
            if (s.startsWith("null", p)) { p += 4; return null; }
            int start = p;
            if (s.charAt(p) == '-') p++;
            while (p < s.length() && "0123456789.eE+-".indexOf(s.charAt(p)) >= 0) p++;
            if (p == start) throw new IllegalArgumentException("Bad token");
            return new RawNum(s.substring(start, p));
        }
    }
    private static void escapeCanonicalJava(String s, StringBuilder sb) {
        sb.append('"');
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '"') sb.append("\\\"");
            else if (c == '\\') sb.append("\\\\");
            else if (c == '\b') sb.append("\\b");
            else if (c == '\f') sb.append("\\f");
            else if (c == '\n') sb.append("\\n");
            else if (c == '\r') sb.append("\\r");
            else if (c == '\t') sb.append("\\t");
            else if (c < 0x20 || c > 0x7E) sb.append(String.format("\\u%04x", (int) c));
            else sb.append(c);
        }
        sb.append('"');
    }
    @SuppressWarnings("unchecked")
    private static void writeCanonicalJava(Object v, StringBuilder sb, Set<String> skipTop, boolean isTop) {
        if (v == null) { sb.append("null"); return; }
        if (v instanceof Boolean) { sb.append(((Boolean) v) ? "true" : "false"); return; }
        if (v instanceof RawNum) { sb.append(((RawNum) v).raw); return; }
        if (v instanceof String) { escapeCanonicalJava((String) v, sb); return; }
        if (v instanceof List<?>) {
            List<?> l = (List<?>) v;
            sb.append('[');
            for (int i = 0; i < l.size(); i++) {
                if (i > 0) sb.append(',');
                writeCanonicalJava(l.get(i), sb, null, false);
            }
            sb.append(']');
            return;
        }
        if (v instanceof Map<?, ?>) {
            Map<String, Object> m = (Map<String, Object>) v;
            sb.append('{');
            boolean first = true;
            for (Map.Entry<String, Object> e : m.entrySet()) {
                if (isTop && skipTop != null && skipTop.contains(e.getKey())) continue;
                if (!first) sb.append(',');
                first = false;
                escapeCanonicalJava(e.getKey(), sb);
                sb.append(':');
                writeCanonicalJava(e.getValue(), sb, null, false);
            }
            sb.append('}');
        }
    }
    private static String canonicalizeJsonExcluding(String raw, String... excludeKeys) {
        Set<String> skip = new HashSet<>(Arrays.asList(excludeKeys));
        JsonCursor cur = new JsonCursor(raw);
        Object root = cur.val();
        StringBuilder sb = new StringBuilder(raw.length());
        writeCanonicalJava(root, sb, skip, true);
        return sb.toString();
    }

    private void verifyResponseSignature(String raw, String sentNonce, String expectedMode) {
        if (raw == null || raw.isEmpty() || raw.equals("Syndex_Invalid") || raw.equals("KeyAuth_Invalid")) return;
        String respNonce = jsonVal(raw, "nonce");
        String serverTs = jsonVal(raw, "server_ts");
        String sig = jsonVal(raw, "sig");
        String sigMode = jsonVal(raw, "sig_mode");
        String sigVer = jsonVal(raw, "sig_ver");
        String edSig = jsonVal(raw, "ed25519_sig");

        if (sig.isEmpty() || serverTs.isEmpty() || !respNonce.equals(sentNonce)) {
            reportCrackAndTerminate("response_tamper:missing_or_mismatched_sig", "mitm", "", "");
        }
        if (!"5".equals(sigVer)) {
            reportCrackAndTerminate("response_tamper:sig_version_downgrade", "mitm", "", "");
        }
        try {
            long srvTs = Long.parseLong(serverTs);
            long nowTs = Instant.now().getEpochSecond();
            if (Math.abs(nowTs - srvTs) > 300) {
                reportCrackAndTerminate("response_tamper:expired_server_ts", "mitm", "", "");
            }
        } catch (Exception e) {
            reportCrackAndTerminate("response_tamper:bad_server_ts", "mitm", "", "");
        }

        String sigKey;
        if ("v2".equals(expectedMode)) {
            if (!"v2".equals(sigMode)) {
                reportCrackAndTerminate("response_tamper:sig_downgrade", "mitm", "", "");
            }
            sigKey = secret + ":" + sentNonce;
        } else {
            sigKey = "EA2:" + ownerid + ":" + name + ":" + sentNonce;
        }

        String canonicalPayload = "";
        try {
            canonicalPayload = canonicalizeJsonExcluding(raw, "sig", "ed25519_sig");
        } catch (Exception e) {
            reportCrackAndTerminate("response_tamper:invalid_json_ast", "mitm", "", "");
        }

        String expectedSig = hmacSha256Hex(sigKey, canonicalPayload);
        if (!MessageDigest.isEqual(sig.getBytes(StandardCharsets.UTF_8), expectedSig.getBytes(StandardCharsets.UTF_8))) {
            reportCrackAndTerminate("response_tamper:invalid_fullbody_hmac_sig", "mitm", "", "");
        }
        // Full-Body Asymmetric RFC 8032 Ed25519 Verification (unforgeable even if RAM/secret is dumped!)
        if (SERVER_ED25519_PUBLIC_KEY != null && SERVER_ED25519_PUBLIC_KEY.length() == 64) {
            if (edSig.isEmpty() || !verifyEd25519Hex(edSig, canonicalPayload, SERVER_ED25519_PUBLIC_KEY)) {
                reportCrackAndTerminate("response_tamper:invalid_fullbody_ed25519_sig", "mitm", "", "");
            }
        }
    }

    private void verifyShieldCoreKat() {
        String katPk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
        String katSig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b";
        if (!verifyEd25519Hex(katSig, "", katPk)) {
            System.err.println("[ELITE SHIELD CORRUPT] Cryptographic KAT self-test failed.");
            System.exit(1);
        }
        stepKatOk = true;
    }

    private void prepareCanonicalSeal() {
        try {
            String chk = canonicalizeJsonExcluding("{\"b\":1,\"a\":2}");
            if ("{\"a\":2,\"b\":1}".equals(chk)) stepCanonOk = true;
        } catch (Exception ignored) {}
    }

    public String checkSdkUpdate() {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(baseUrl.replaceAll("/+$", "") + "/api/sdk/manifest"))
                .timeout(Duration.ofSeconds(8))
                .GET()
                .build();
            return client.send(request, HttpResponse.BodyHandlers.ofString()).body();
        } catch (Exception e) {
            return "";
        }
    }

    private String reqRaw(Map<String, String> params) {
        try {
            if (!allowedHosts.isEmpty()) {
                String h = URI.create(baseUrl).getHost();
                if (h != null && !allowedHosts.contains(h.toLowerCase(Locale.ROOT))) {
                    reportCrackAndTerminate("host_lock_violation:" + h, "mitm", "", "");
                    return "";
                }
            }
            StringBuilder sb = new StringBuilder();
            for (Map.Entry<String, String> e : params.entrySet()) {
                if (sb.length() > 0) sb.append("&");
                sb.append(URLEncoder.encode(e.getKey(), StandardCharsets.UTF_8)).append("=")
                  .append(URLEncoder.encode(e.getValue() == null ? "" : e.getValue(), StandardCharsets.UTF_8));
            }
            HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(baseUrl + "/"))
                .timeout(Duration.ofSeconds(10))
                .header("Content-Type", "application/x-www-form-urlencoded")
                .POST(HttpRequest.BodyPublishers.ofString(sb.toString()))
                .build();
            return client.send(request, HttpResponse.BodyHandlers.ofString()).body();
        } catch (Exception e) {
            response.success = false;
            response.message = "Connection failed: " + e.getMessage();
            return "";
        }
    }

    private String reqAuth(Map<String, String> params) {
        stepKatOk = false;
        stepAcOk = false;
        stepCanonOk = false;
        verifyShieldCoreKat();
        scanAntiCrack();
        prepareCanonicalSeal();
        int maskVal = (stepKatOk ? 0x11A5C3 : 0) ^ (stepAcOk ? 0x22B6D4 : 0) ^ (stepCanonOk ? 0x44D8F6 : 0);
        String shieldMask = String.format("%06x", maskVal);

        Map<String, String> body = new LinkedHashMap<>(params);
        String sentNonce = generateNonce();
        String tsStr = String.valueOf(Instant.now().getEpochSecond());
        String expectedMode = "v1";
        body.put("nonce", sentNonce);
        body.put("ts", tsStr);
        body.put("sig_ver", "5");
        body.put("sdk_ver", SDK_VERSION);
        body.put("shield_mask", shieldMask);
        String shieldKey;
        if (!secret.isEmpty()) {
            expectedMode = "v2";
            body.put("sig_mode", "v2");
            // Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
            body.put("client_proof", hmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name));
            shieldKey = secret;
        } else {
            body.put("sig_mode", "v1");
            shieldKey = "EA2:" + ownerid + ":" + name;
        }
        body.put("shield_proof", hmacSha256Hex(shieldKey, sentNonce + "|" + tsStr + "|" + SDK_VERSION + "|" + shieldMask + "|" + ownerid + "|" + name));
        String raw = reqRaw(body);
        if (!raw.isEmpty()) {
            verifyResponseSignature(raw, sentNonce, expectedMode);
            if ("true".equals(jsonVal(raw, "update_required"))) {
                System.err.println("[ELITE SHIELD v" + SDK_VERSION + "] SDK Update Required: " + jsonVal(raw, "message"));
            }
        }
        return raw;
    }

    private void checkInit() {
        if (!initialized) {
            throw new IllegalStateException("Call init() first");
        }
    }

    private String jsonVal(String json, String key) {
        int idx = json.indexOf("\"" + key + "\"");
        if (idx == -1) return "";
        int colon = json.indexOf(":", idx);
        if (colon == -1) return "";
        int start = colon + 1;
        while (start < json.length() && (json.charAt(start) == ' ' || json.charAt(start) == '\t')) start++;
        if (start >= json.length()) return "";
        int end;
        if (json.charAt(start) == '"') {
            start++;
            end = json.indexOf('"', start);
        } else {
            end = json.indexOf(',', start);
            int brace = json.indexOf('}', start);
            if (end == -1 || (brace != -1 && brace < end)) end = brace;
        }
        if (end == -1) return "";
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
        scanAntiCrack();
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "init");
        data.put("ver", version);
        data.put("name", name);
        data.put("ownerid", ownerid);
        data.put("hwid", getHardenedHwid());

        String raw = reqAuth(data);
        if (raw.equals("Syndex_Invalid") || raw.equals("KeyAuth_Invalid")) {
            response.success = false;
            response.message = "Application not found";
            throw new SecurityException("Application not found");
        }
        if (raw.isEmpty()) return;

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
                if ("false".equals(jsonVal(raw, "enabled"))) antiCrackEnabled = false;
                parseJsonStringArray(raw, "signatures", crackerSignatures, true);
                parseJsonStringArray(raw, "kernelDrivers", kernelDriverDevices, false);
                scanAntiCrack();
                startAntiCrackWatchdog();
            }
        } else {
            throw new SecurityException("OwnerID mismatch or security error");
        }
    }

    public void login(String username, String pass) {
        checkInit();
        lastUsername = username;
        scanAntiCrack(username, "");
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "login");
        data.put("username", username);
        data.put("pass", pass);
        data.put("hwid", getHardenedHwid());
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);

        String raw = reqAuth(data);
        if (raw.isEmpty()) return;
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

    public void license(String key) {
        checkInit();
        lastKey = key;
        scanAntiCrack("", key);
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "license");
        data.put("key", key);
        data.put("hwid", getHardenedHwid());
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);

        String raw = reqAuth(data);
        if (raw.isEmpty()) return;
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
        lastUsername = username;
        lastKey = key;
        scanAntiCrack(username, key);
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "register");
        data.put("username", username);
        data.put("pass", pass);
        data.put("key", key);
        data.put("email", email);
        data.put("hwid", getHardenedHwid());
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);

        String raw = reqAuth(data);
        if (raw.isEmpty()) return;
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
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "logout");
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);
        reqRaw(data);
    }

    public void web_login() {
        checkInit();
        scanAntiCrack();
        String hwid = getHardenedHwid();
        try {
            if (java.awt.Desktop.isDesktopSupported()) {
                java.awt.Desktop.getDesktop().browse(new URI(baseUrl + "/weblogin?session=" + sessionid));
            }
            try (ServerSocket server = new ServerSocket(1337, 1, InetAddress.getByName("127.0.0.1"))) {
                Socket socket = server.accept();
                BufferedReader reader = new BufferedReader(new InputStreamReader(socket.getInputStream()));
                String line = reader.readLine();
                if (line != null && line.contains("GET /handshake")) {
                    String path = line.split(" ")[1];
                    String query = path.substring(path.indexOf("?") + 1);
                    Map<String, String> queryParams = new HashMap<>();
                    for (String param : query.split("&")) {
                        String[] pair = param.split("=");
                        if (pair.length > 1) queryParams.put(pair[0], pair[1]);
                    }
                    String user = queryParams.getOrDefault("user", "");
                    String token = queryParams.getOrDefault("token", "");

                    OutputStream out = socket.getOutputStream();
                    String html = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>";
                    out.write(html.getBytes(StandardCharsets.UTF_8));
                    out.flush();

                    Map<String, String> data = new LinkedHashMap<>();
                    data.put("type", "login");
                    data.put("username", user);
                    data.put("token", token);
                    data.put("hwid", hwid);
                    data.put("sessionid", sessionid);
                    data.put("name", name);
                    data.put("ownerid", ownerid);

                    String raw = reqAuth(data);
                    if (raw.isEmpty()) return;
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
        Map<String, String> data = new LinkedHashMap<>();
        data.put("type", "forgot");
        data.put("username", username);
        data.put("email", email);
        data.put("sessionid", sessionid);
        data.put("name", name);
        data.put("ownerid", ownerid);

        String raw = reqAuth(data);
        if (raw.isEmpty()) return;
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

            String t = type.toLowerCase(Locale.ROOT);
            if (t.equals("months")) {
                return String.valueOf(diff / (30L * 24 * 3600));
            } else if (t.equals("days")) {
                return String.valueOf(diff / (24L * 3600));
            } else if (t.equals("hours")) {
                return String.valueOf(diff / 3600L);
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
// KeyAuth.hpp — ELITE C++ Client SDK (Single Header) — ELITE SHIELD v5.1
// ZERO External Dependencies on Windows (Native RAII WinHTTP + RFC 8259 JSON + Ed25519 + ELITE_CRYPT)
// Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
// Pre-Init Chain-Aware TLS Cert Pinning + Host Locking + Verified SHA-256 Auto-Updater (.old Cleanup)
// Joinable RAII Watchdog (Zero UAF) + Loopback-Only web_login (127.0.0.1) + Configurable Anti-Crack
// Server URL: https://auth.excheatsofficial.xyz/
// =====================================================

#include <string>
#include <vector>
#include <map>
#include <set>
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
#include <atomic>
#include <mutex>
#include <condition_variable>
#include <functional>
#include <chrono>
#include <ctime>
#include <cmath>
#include <array>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <winhttp.h>
#include <wincrypt.h>
#include <tlhelp32.h>
#include <shellapi.h>
#pragma comment(lib, "winhttp.lib")
#pragma comment(lib, "crypt32.lib")
#pragma comment(lib, "ws2_32.lib")
#pragma comment(lib, "advapi32.lib")
#else
#include <curl/curl.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#endif

// Built-in Compile-Time XOR String Encryption (use ELITE_CRYPT("secret_text") anywhere in your loader!)
namespace KeyAuth {
namespace detail {
    template <size_t N, uint8_t K1, uint8_t K2>
    class EliteCryptStr {
        char buf[N];
    public:
        constexpr EliteCryptStr(const char (&str)[N]) : buf{} {
            for (size_t i = 0; i < N; ++i) buf[i] = static_cast<char>(str[i] ^ (K1 + static_cast<uint8_t>(i * K2)));
        }
        std::string decrypt() const {
            std::string out;
            out.resize(N > 0 ? N - 1 : 0);
            for (size_t i = 0; i + 1 < N; ++i) out[i] = static_cast<char>(buf[i] ^ (K1 + static_cast<uint8_t>(i * K2)));
            return out;
        }
    };
}
}
#define ELITE_CRYPT(s) (::KeyAuth::detail::EliteCryptStr<sizeof(s), static_cast<uint8_t>((__TIME__[7] ^ 0x5A) | 1), static_cast<uint8_t>((__LINE__ & 0x7F) | 1)>(s).decrypt())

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

    // Pure single-header RFC 8032 Ed25519 Asymmetric Verifier (TweetNaCl Curve25519 + SHA-512, zero external deps)
    namespace Ed25519 {
        typedef int64_t gf[16];
        static inline uint64_t rotr64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
        static inline uint64_t dl64(const uint8_t* x) {
            uint64_t u = 0;
            for (int i = 0; i < 8; ++i) u = (u << 8) | x[i];
            return u;
        }
        static inline void ts64(uint8_t* x, uint64_t u) {
            for (int i = 7; i >= 0; --i) { x[i] = (uint8_t)(u & 0xff); u >>= 8; }
        }
        static inline void sha512blocks(uint8_t* h, const uint8_t* m, size_t n) {
            static const uint64_t K[80] = {
                0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
                0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
                0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
                0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
                0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
                0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
                0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
                0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL,
                0x27b70a8546d22ffcULL,0x2e1b21385c26c926ULL,0x4d2c6dfc5ac42aedULL,0x53380d139d95b3dfULL,
                0x650a73548baf63deULL,0x766a0abb3c77b2a8ULL,0x81c2c92e47edaee6ULL,0x92722c851482353bULL,
                0xa2bfe8a14cf10364ULL,0xa81a664bbc423001ULL,0xc24b8b70d0f89791ULL,0xc76c51a30654be30ULL,
                0xd192e819d6ef5218ULL,0xd69906245565a910ULL,0xf40e35855771202aULL,0x106aa07032bbd1b8ULL,
                0x19a4c116b8d2d0c8ULL,0x1e376c085141ab53ULL,0x2748774cdf8eeb99ULL,0x34b0bcb5e19b48a8ULL,
                0x391c0cb3c5c95a63ULL,0x4ed8aa4ae3418acbULL,0x5b9cca4f7763e373ULL,0x682e6ff3d6b2b8a3ULL,
                0x748f82ee5defb2fcULL,0x78a5636f43172f60ULL,0x84c87814a1f0ab72ULL,0x8cc702081a6439ecULL,
                0x90befffa23631e28ULL,0xa4506cebde82bde9ULL,0xbef9a3f7b2c67915ULL,0xc67178f2e372532bULL,
                0xca273eceea26619cULL,0xd186b8c721c0c207ULL,0xeada7dd6cde0eb1eULL,0xf57d4f7fee6ed178ULL,
                0x06f067aa72176fbaULL,0x0a637dc5a2c898a6ULL,0x113f9804bef90daeULL,0x1b710b35131c471bULL,
                0x28db77f523047d84ULL,0x32caab7b40c72493ULL,0x3c9ebe0a15c9bebcULL,0x431d67c49c100d4cULL,
                0x4cc5d4becb3e42b6ULL,0x597f299cfc657e2aULL,0x5fcb6fab3ad6faecULL,0x6c44198c4a475817ULL
            };
            uint64_t z[8], a[8], w[16];
            for (int i = 0; i < 8; ++i) z[i] = a[i] = dl64(h + 8 * i);
            while (n >= 128) {
                for (int i = 0; i < 16; ++i) w[i] = dl64(m + 8 * i);
                for (int i = 0; i < 80; ++i) {
                    uint64_t b[8];
                    for (int j = 0; j < 8; ++j) b[j] = a[j];
                    uint64_t t = a[7] + (rotr64(a[4], 14) ^ rotr64(a[4], 18) ^ rotr64(a[4], 41))
                        + ((a[4] & a[5]) ^ ((~a[4]) & a[6])) + K[i] + w[i % 16];
                    b[7] = t + (rotr64(a[0], 28) ^ rotr64(a[0], 34) ^ rotr64(a[0], 39))
                        + ((a[0] & a[1]) ^ (a[0] & a[2]) ^ (a[1] & a[2]));
                    b[3] += t;
                    for (int j = 0; j < 8; ++j) a[(j + 1) % 8] = b[j];
                    if (i % 16 == 15) {
                        for (int j = 0; j < 16; ++j) {
                            uint64_t s0 = rotr64(w[(j + 1) % 16], 1) ^ rotr64(w[(j + 1) % 16], 8) ^ (w[(j + 1) % 16] >> 7);
                            uint64_t s1 = rotr64(w[(j + 14) % 16], 19) ^ rotr64(w[(j + 14) % 16], 61) ^ (w[(j + 14) % 16] >> 6);
                            w[j] += w[(j + 9) % 16] + s0 + s1;
                        }
                    }
                }
                for (int i = 0; i < 8; ++i) { a[i] += z[i]; z[i] = a[i]; }
                m += 128; n -= 128;
            }
            for (int i = 0; i < 8; ++i) ts64(h + 8 * i, z[i]);
        }
        static inline void sha512(uint8_t out[64], const uint8_t* m, size_t n) {
            static const uint8_t iv[64] = {
                0x6a,0x09,0xe6,0x67,0xf3,0xbc,0xc9,0x08, 0xbb,0x67,0xae,0x85,0x84,0xca,0xa7,0x3b,
                0x3c,0x6e,0xf3,0x72,0xfe,0x94,0xf8,0x2b, 0xa5,0x4f,0xf5,0x3a,0x5f,0x1d,0x36,0xf1,
                0x51,0x0e,0x52,0x7f,0xad,0xe6,0x82,0xd1, 0x9b,0x05,0x68,0x8c,0x2b,0x3e,0x6c,0x1f,
                0x1f,0x83,0xd9,0xab,0xfb,0x41,0xbd,0x6b, 0x5b,0xe0,0xcd,0x19,0x13,0x7e,0x21,0x79
            };
            std::memcpy(out, iv, 64);
            size_t full = n & ~(size_t)127;
            if (full) sha512blocks(out, m, full);
            uint8_t pad[256] = {0};
            size_t rem = n - full;
            if (rem) std::memcpy(pad, m + full, rem);
            pad[rem] = 0x80;
            size_t total = (rem < 112) ? 128 : 256;
            ts64(pad + total - 8, (uint64_t)n * 8ULL);
            sha512blocks(out, pad, total);
        }
        static inline void set25519(gf r, const gf a) { for (int i = 0; i < 16; ++i) r[i] = a[i]; }
        static inline void car25519(gf o) {
            for (int i = 0; i < 16; ++i) {
                o[i] += (1LL << 16);
                int64_t c = o[i] >> 16;
                o[(i + 1) * (i < 15)] += c - 1 + 37 * (c - 1) * (i == 15);
                o[i] -= c << 16;
            }
        }
        static inline void sel25519(gf p, gf q, int b) {
            int64_t c = ~(b - 1);
            for (int i = 0; i < 16; ++i) { int64_t t = c & (p[i] ^ q[i]); p[i] ^= t; q[i] ^= t; }
        }
        static inline void pack25519(uint8_t* o, const gf n) {
            gf m, t;
            for (int i = 0; i < 16; ++i) t[i] = n[i];
            car25519(t); car25519(t); car25519(t);
            for (int j = 0; j < 2; ++j) {
                m[0] = t[0] - 0xffed;
                for (int i = 1; i < 15; ++i) { m[i] = t[i] - 0xffff - ((m[i - 1] >> 16) & 1); m[i - 1] &= 0xffff; }
                m[15] = t[15] - 0x7fff - ((m[14] >> 16) & 1);
                int b = (int)((m[15] >> 16) & 1);
                m[14] &= 0xffff;
                sel25519(t, m, 1 - b);
            }
            for (int i = 0; i < 16; ++i) { o[2 * i] = (uint8_t)(t[i] & 0xff); o[2 * i + 1] = (uint8_t)(t[i] >> 8); }
        }
        static inline void unpack25519(gf o, const uint8_t* n) {
            for (int i = 0; i < 16; ++i) o[i] = n[2 * i] + ((int64_t)n[2 * i + 1] << 8);
            o[15] &= 0x7fff;
        }
        static inline void A(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] + b[i]; }
        static inline void Z(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] - b[i]; }
        static inline void M(gf o, const gf a, const gf b) {
            int64_t t[31] = {0};
            for (int i = 0; i < 16; ++i) for (int j = 0; j < 16; ++j) t[i + j] += a[i] * b[j];
            for (int i = 0; i < 15; ++i) t[i] += 38 * t[i + 16];
            for (int i = 0; i < 16; ++i) o[i] = t[i];
            car25519(o); car25519(o);
        }
        static inline void S(gf o, const gf a) { M(o, a, a); }
        static inline void inv25519(gf o, const gf i) {
            gf c; set25519(c, i);
            for (int a = 253; a >= 0; --a) { S(c, c); if (a != 2 && a != 4) M(c, c, i); }
            set25519(o, c);
        }
        static inline void pow2523(gf o, const gf i) {
            gf c; set25519(c, i);
            for (int a = 250; a >= 0; --a) { S(c, c); if (a != 1) M(c, c, i); }
            set25519(o, c);
        }
        static inline int neq25519(const gf a, const gf b) {
            uint8_t c[32], d[32]; pack25519(c, a); pack25519(d, b);
            uint32_t diff = 0;
            for (int i = 0; i < 32; ++i) diff |= c[i] ^ d[i];
            return diff != 0;
        }
        static inline uint8_t par25519(const gf a) { uint8_t d[32]; pack25519(d, a); return d[0] & 1; }
        static inline void ptAdd(gf p[4], gf q[4]) {
            static const gf D2 = {0xf159,0x26b2,0x9b94,0xebd6,0xb156,0x8283,0x149a,0x00e0,0xd130,0xeef3,0x80f2,0x198e,0xfce7,0x56df,0xd9dc,0x2406};
            gf a, b, c, d, t, e, f, g, h;
            Z(a, p[1], p[0]); Z(t, q[1], q[0]); M(a, a, t);
            A(b, p[0], p[1]); A(t, q[0], q[1]); M(b, b, t);
            M(c, p[3], q[3]); M(c, c, D2);
            M(d, p[2], q[2]); A(d, d, d);
            Z(e, b, a); Z(f, d, c); A(g, d, c); A(h, b, a);
            M(p[0], e, f); M(p[1], h, g); M(p[2], g, f); M(p[3], e, h);
        }
        static inline void cswap(gf p[4], gf q[4], uint8_t b) {
            for (int i = 0; i < 4; ++i) sel25519(p[i], q[i], b);
        }
        static inline void packPt(uint8_t r[32], gf p[4]) {
            gf tx, ty, zi;
            inv25519(zi, p[2]); M(tx, p[0], zi); M(ty, p[1], zi);
            pack25519(r, ty);
            r[31] ^= par25519(tx) << 7;
        }
        static inline void scalarmult(gf p[4], gf q[4], const uint8_t* s) {
            static const gf gf0 = {0}, gf1 = {1};
            set25519(p[0], gf0); set25519(p[1], gf1); set25519(p[2], gf1); set25519(p[3], gf0);
            for (int i = 255; i >= 0; --i) {
                uint8_t b = (s[i / 8] >> (i & 7)) & 1;
                cswap(p, q, b); ptAdd(q, p); ptAdd(p, p); cswap(p, q, b);
            }
        }
        static inline void scalarbase(gf p[4], const uint8_t* s) {
            static const gf gf1 = {1};
            static const gf BX = {0xd51a,0x8f25,0x2d60,0xc956,0xa7b2,0x9525,0xc760,0x692c,0xdc5c,0xfdd6,0xe231,0xc0a4,0x53fe,0xcd6e,0x36d3,0x2169};
            static const gf BY = {0x6658,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666};
            gf q[4]; set25519(q[0], BX); set25519(q[1], BY); set25519(q[2], gf1); M(q[3], BX, BY);
            scalarmult(p, q, s);
        }
        static inline int unpackneg(gf r[4], const uint8_t p[32]) {
            static const gf gf0 = {0}, gf1 = {1};
            static const gf D = {0x78a3,0x1359,0x4dca,0x75eb,0xd8ab,0x4141,0x0a4d,0x0070,0xe898,0x7779,0x4079,0x8cc7,0xfe73,0x2b6f,0x6cee,0x5203};
            static const gf I = {0xa0b0,0x4a0e,0x1b27,0xc4ee,0xe478,0xad2f,0x1806,0x2f43,0xd7a7,0x3dfb,0x0099,0x2b4d,0xdf0b,0x4fc1,0x2480,0x2b83};
            gf t, chk, num, den, den2, den4, den6;
            set25519(r[2], gf1); unpack25519(r[1], p);
            S(num, r[1]); M(den, num, D); Z(num, num, r[2]); A(den, r[2], den);
            S(den2, den); S(den4, den2); M(den6, den4, den2); M(t, den6, num); M(t, t, den);
            pow2523(t, t); M(t, t, num); M(t, t, den); M(t, t, den); M(r[0], t, den);
            S(chk, r[0]); M(chk, chk, den);
            if (neq25519(chk, num)) M(r[0], r[0], I);
            S(chk, r[0]); M(chk, chk, den);
            if (neq25519(chk, num)) return -1;
            if (par25519(r[0]) == (p[31] >> 7)) Z(r[0], gf0, r[0]);
            M(r[3], r[0], r[1]);
            return 0;
        }
        static inline void reduceL(uint8_t* r) {
            static const uint64_t L[32] = {
                0xed,0xd3,0xf5,0x5c,0x1a,0x63,0x12,0x58,0xd6,0x9c,0xf7,0xa2,0xde,0xf9,0xde,0x14,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0x10
            };
            int64_t x[64];
            for (int i = 0; i < 64; ++i) x[i] = r[i];
            for (int i = 63; i >= 32; --i) {
                int64_t carry = 0;
                for (int j = i - 32, k = i - 12; j < k; ++j) {
                    x[j] += carry - 16 * x[i] * (int64_t)L[j - (i - 32)];
                    carry = (x[j] + 128) >> 8;
                    x[j] -= carry << 8;
                }
                x[i - 12] += carry;
                x[i] = 0;
            }
            int64_t carry = 0;
            for (int j = 0; j < 32; ++j) {
                x[j] += carry - (x[31] >> 4) * (int64_t)L[j];
                carry = x[j] >> 8;
                x[j] &= 255;
            }
            for (int j = 0; j < 32; ++j) x[j] -= carry * (int64_t)L[j];
            for (int i = 0; i < 32; ++i) { x[i + 1] += x[i] >> 8; r[i] = (uint8_t)(x[i] & 255); }
        }
        static inline bool hexToBuf(const std::string& hex, uint8_t* out, size_t expectedBytes) {
            if (hex.size() != expectedBytes * 2) return false;
            auto hv = [](char c) -> int {
                if (c >= '0' && c <= '9') return c - '0';
                if (c >= 'a' && c <= 'f') return c - 'a' + 10;
                if (c >= 'A' && c <= 'F') return c - 'A' + 10;
                return -1;
            };
            for (size_t i = 0; i < expectedBytes; ++i) {
                int hi = hv(hex[i * 2]), lo = hv(hex[i * 2 + 1]);
                if (hi < 0 || lo < 0) return false;
                out[i] = (uint8_t)((hi << 4) | lo);
            }
            return true;
        }
        inline bool verifyHex(const std::string& sigHex, const std::string& msg, const std::string& pubHex) {
            uint8_t sig[64], pk[32];
            if (!hexToBuf(sigHex, sig, 64) || !hexToBuf(pubHex, pk, 32)) return false;
            gf p[4], q[4];
            if (unpackneg(q, pk) != 0) return false;
            std::vector<uint8_t> buf(64 + msg.size());
            std::memcpy(buf.data(), sig, 32);
            std::memcpy(buf.data() + 32, pk, 32);
            if (!msg.empty()) std::memcpy(buf.data() + 64, msg.data(), msg.size());
            uint8_t h[64];
            sha512(h, buf.data(), buf.size());
            reduceL(h);
            scalarmult(p, q, h);
            scalarbase(q, sig + 32);
            ptAdd(p, q);
            uint8_t t[32];
            packPt(t, p);
            uint32_t diff = 0;
            for (int i = 0; i < 32; ++i) diff |= t[i] ^ sig[i];
            return diff == 0;
        }
    } // namespace Ed25519

    // ── Standards-Compliant RFC 8259 Recursive-Descent JSON Parser & Canonical Serializer ──
    // Eliminates fragile string-search parsing & enables byte-exact Full-Body Ed25519 signing.
    class JsonValue {
    public:
        enum class Type { Null, Bool, Number, String, Array, Object };

    private:
        Type type_ = Type::Null;
        bool boolVal_ = false;
        std::string strVal_; // holds String content or exact raw Number literal
        std::vector<JsonValue> arrVal_;
        std::map<std::string, JsonValue> objVal_;

        static void appendUtf8(std::string& out, uint32_t cp) {
            if (cp <= 0x7F) {
                out.push_back(static_cast<char>(cp));
            } else if (cp <= 0x7FF) {
                out.push_back(static_cast<char>(0xC0 | ((cp >> 6) & 0x1F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            } else if (cp <= 0xFFFF) {
                out.push_back(static_cast<char>(0xE0 | ((cp >> 12) & 0x0F)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            } else if (cp <= 0x10FFFF) {
                out.push_back(static_cast<char>(0xF0 | ((cp >> 18) & 0x07)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 12) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            }
        }

        static void appendHex4(std::string& out, uint16_t v) {
            static const char* hx = "0123456789abcdef";
            out.append("\\u");
            out.push_back(hx[(v >> 12) & 0xF]);
            out.push_back(hx[(v >> 8) & 0xF]);
            out.push_back(hx[(v >> 4) & 0xF]);
            out.push_back(hx[v & 0xF]);
        }

        static void escapeCanonicalString(const std::string& s, std::string& out) {
            out.push_back('"');
            size_t i = 0, n = s.size();
            while (i < n) {
                unsigned char c = static_cast<unsigned char>(s[i]);
                if (c == '"') { out.append("\\\""); ++i; }
                else if (c == '\\') { out.append("\\\\"); ++i; }
                else if (c == '\b') { out.append("\\b"); ++i; }
                else if (c == '\f') { out.append("\\f"); ++i; }
                else if (c == '\n') { out.append("\\n"); ++i; }
                else if (c == '\r') { out.append("\\r"); ++i; }
                else if (c == '\t') { out.append("\\t"); ++i; }
                else if (c < 0x20) { appendHex4(out, c); ++i; }
                else if (c < 0x80) { out.push_back(static_cast<char>(c)); ++i; }
                else {
                    // Decode UTF-8 multi-byte codepoint -> \uXXXX (matches Python ensure_ascii=True)
                    uint32_t cp = 0;
                    size_t adv = 1;
                    if ((c & 0xE0) == 0xC0 && i + 1 < n) {
                        cp = ((c & 0x1F) << 6) | (static_cast<unsigned char>(s[i + 1]) & 0x3F);
                        adv = 2;
                    } else if ((c & 0xF0) == 0xE0 && i + 2 < n) {
                        cp = ((c & 0x0F) << 12) | ((static_cast<unsigned char>(s[i + 1]) & 0x3F) << 6) |
                             (static_cast<unsigned char>(s[i + 2]) & 0x3F);
                        adv = 3;
                    } else if ((c & 0xF8) == 0xF0 && i + 3 < n) {
                        cp = ((c & 0x07) << 18) | ((static_cast<unsigned char>(s[i + 1]) & 0x3F) << 12) |
                             ((static_cast<unsigned char>(s[i + 2]) & 0x3F) << 6) |
                             (static_cast<unsigned char>(s[i + 3]) & 0x3F);
                        adv = 4;
                    } else {
                        cp = c;
                    }
                    i += adv;
                    if (cp <= 0xFFFF) {
                        appendHex4(out, static_cast<uint16_t>(cp));
                    } else {
                        cp -= 0x10000;
                        appendHex4(out, static_cast<uint16_t>(0xD800 + (cp >> 10)));
                        appendHex4(out, static_cast<uint16_t>(0xDC00 + (cp & 0x3FF)));
                    }
                }
            }
            out.push_back('"');
        }

        struct Parser {
            const std::string& s;
            size_t pos = 0;
            int depth = 0;

            void skipWs() {
                while (pos < s.size() && (s[pos] == ' ' || s[pos] == '\t' || s[pos] == '\r' || s[pos] == '\n')) ++pos;
            }

            static int hexDigit(char c) {
                if (c >= '0' && c <= '9') return c - '0';
                if (c >= 'a' && c <= 'f') return c - 'a' + 10;
                if (c >= 'A' && c <= 'F') return c - 'A' + 10;
                return -1;
            }

            bool parseHex4(uint16_t& out) {
                if (pos + 4 > s.size()) return false;
                uint16_t v = 0;
                for (int i = 0; i < 4; ++i) {
                    int d = hexDigit(s[pos++]);
                    if (d < 0) return false;
                    v = static_cast<uint16_t>((v << 4) | d);
                }
                out = v;
                return true;
            }

            bool parseString(std::string& out) {
                if (pos >= s.size() || s[pos] != '"') return false;
                ++pos;
                out.clear();
                while (pos < s.size()) {
                    char c = s[pos++];
                    if (c == '"') return true;
                    if (static_cast<unsigned char>(c) < 0x20) return false;
                    if (c == '\\') {
                        if (pos >= s.size()) return false;
                        char e = s[pos++];
                        switch (e) {
                            case '"': out.push_back('"'); break;
                            case '\\': out.push_back('\\'); break;
                            case '/': out.push_back('/'); break;
                            case 'b': out.push_back('\b'); break;
                            case 'f': out.push_back('\f'); break;
                            case 'n': out.push_back('\n'); break;
                            case 'r': out.push_back('\r'); break;
                            case 't': out.push_back('\t'); break;
                            case 'u': {
                                uint16_t u1 = 0;
                                if (!parseHex4(u1)) return false;
                                uint32_t cp = u1;
                                if (u1 >= 0xD800 && u1 <= 0xDBFF && pos + 6 <= s.size() && s[pos] == '\\' && s[pos + 1] == 'u') {
                                    pos += 2;
                                    uint16_t u2 = 0;
                                    if (!parseHex4(u2)) return false;
                                    if (u2 >= 0xDC00 && u2 <= 0xDFFF) {
                                        cp = 0x10000 + (((u1 - 0xD800) << 10) | (u2 - 0xDC00));
                                    }
                                }
                                appendUtf8(out, cp);
                                break;
                            }
                            default: return false;
                        }
                    } else {
                        out.push_back(c);
                    }
                }
                return false;
            }

            bool parseValue(JsonValue& out) {
                if (++depth > 64) return false;
                skipWs();
                if (pos >= s.size()) { --depth; return false; }
                char c = s[pos];
                bool ok = false;
                if (c == '{') {
                    out = JsonValue();
                    out.type_ = Type::Object;
                    ++pos;
                    skipWs();
                    if (pos < s.size() && s[pos] == '}') { ++pos; ok = true; }
                    else {
                        while (pos < s.size()) {
                            skipWs();
                            std::string key;
                            if (!parseString(key)) break;
                            skipWs();
                            if (pos >= s.size() || s[pos] != ':') break;
                            ++pos;
                            JsonValue val;
                            if (!parseValue(val)) break;
                            out.objVal_[key] = std::move(val);
                            skipWs();
                            if (pos < s.size() && s[pos] == ',') { ++pos; continue; }
                            if (pos < s.size() && s[pos] == '}') { ++pos; ok = true; break; }
                            break;
                        }
                    }
                } else if (c == '[') {
                    out = JsonValue();
                    out.type_ = Type::Array;
                    ++pos;
                    skipWs();
                    if (pos < s.size() && s[pos] == ']') { ++pos; ok = true; }
                    else {
                        while (pos < s.size()) {
                            JsonValue item;
                            if (!parseValue(item)) break;
                            out.arrVal_.push_back(std::move(item));
                            skipWs();
                            if (pos < s.size() && s[pos] == ',') { ++pos; continue; }
                            if (pos < s.size() && s[pos] == ']') { ++pos; ok = true; break; }
                            break;
                        }
                    }
                } else if (c == '"') {
                    out = JsonValue();
                    out.type_ = Type::String;
                    ok = parseString(out.strVal_);
                } else if (c == 't' && s.compare(pos, 4, "true") == 0) {
                    out = JsonValue(); out.type_ = Type::Bool; out.boolVal_ = true; pos += 4; ok = true;
                } else if (c == 'f' && s.compare(pos, 5, "false") == 0) {
                    out = JsonValue(); out.type_ = Type::Bool; out.boolVal_ = false; pos += 5; ok = true;
                } else if (c == 'n' && s.compare(pos, 4, "null") == 0) {
                    out = JsonValue(); out.type_ = Type::Null; pos += 4; ok = true;
                } else if (c == '-' || (c >= '0' && c <= '9')) {
                    size_t start = pos;
                    if (s[pos] == '-') ++pos;
                    if (pos < s.size() && s[pos] == '0') ++pos;
                    else if (pos < s.size() && s[pos] >= '1' && s[pos] <= '9') {
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    } else { --depth; return false; }
                    if (pos < s.size() && s[pos] == '.') {
                        ++pos;
                        if (pos >= s.size() || s[pos] < '0' || s[pos] > '9') { --depth; return false; }
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    }
                    if (pos < s.size() && (s[pos] == 'e' || s[pos] == 'E')) {
                        ++pos;
                        if (pos < s.size() && (s[pos] == '+' || s[pos] == '-')) ++pos;
                        if (pos >= s.size() || s[pos] < '0' || s[pos] > '9') { --depth; return false; }
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    }
                    out = JsonValue();
                    out.type_ = Type::Number;
                    out.strVal_ = s.substr(start, pos - start);
                    ok = true;
                }
                --depth;
                return ok;
            }
        };

        void serializeCanonical(std::string& out, const std::set<std::string>* excludeTopKeys, bool isTop) const {
            switch (type_) {
                case Type::Null: out.append("null"); break;
                case Type::Bool: out.append(boolVal_ ? "true" : "false"); break;
                case Type::Number: out.append(strVal_); break;
                case Type::String: escapeCanonicalString(strVal_, out); break;
                case Type::Array: {
                    out.push_back('[');
                    for (size_t i = 0; i < arrVal_.size(); ++i) {
                        if (i > 0) out.push_back(',');
                        arrVal_[i].serializeCanonical(out, nullptr, false);
                    }
                    out.push_back(']');
                    break;
                }
                case Type::Object: {
                    out.push_back('{');
                    bool first = true;
                    for (const auto& kv : objVal_) {
                        if (isTop && excludeTopKeys && excludeTopKeys->count(kv.first)) continue;
                        if (!first) out.push_back(',');
                        first = false;
                        escapeCanonicalString(kv.first, out);
                        out.push_back(':');
                        kv.second.serializeCanonical(out, nullptr, false);
                    }
                    out.push_back('}');
                    break;
                }
            }
        }

    public:
        static bool parse(const std::string& raw, JsonValue& out) {
            Parser p{ raw, 0, 0 };
            if (!p.parseValue(out)) return false;
            p.skipWs();
            return p.pos == raw.size();
        }

        Type type() const { return type_; }
        bool isObject() const { return type_ == Type::Object; }
        bool isArray() const { return type_ == Type::Array; }
        bool isString() const { return type_ == Type::String; }
        bool isBool() const { return type_ == Type::Bool; }
        bool isNull() const { return type_ == Type::Null; }

        bool has(const std::string& key) const {
            return type_ == Type::Object && objVal_.find(key) != objVal_.end();
        }

        const JsonValue* get(const std::string& key) const {
            if (type_ != Type::Object) return nullptr;
            auto it = objVal_.find(key);
            return (it != objVal_.end()) ? &it->second : nullptr;
        }

        std::string asString(const std::string& def = "") const {
            if (type_ == Type::String || type_ == Type::Number) return strVal_;
            if (type_ == Type::Bool) return boolVal_ ? "true" : "false";
            return def;
        }

        bool asBool(bool def = false) const {
            if (type_ == Type::Bool) return boolVal_;
            if (type_ == Type::String) return strVal_ == "true" || strVal_ == "1";
            return def;
        }

        std::string getString(const std::string& key, const std::string& def = "") const {
            const JsonValue* v = get(key);
            return v ? v->asString(def) : def;
        }

        bool getBool(const std::string& key, bool def = false) const {
            const JsonValue* v = get(key);
            return v ? v->asBool(def) : def;
        }

        const std::vector<JsonValue>& asArray() const { return arrVal_; }

        std::string toCanonicalJson(const std::set<std::string>& excludeTopKeys = {}) const {
            std::string out;
            serializeCanonical(out, excludeTopKeys.empty() ? nullptr : &excludeTopKeys, true);
            return out;
        }
    };
} // namespace detail

enum class AntiCrackAction {
    ExitOnly,       // Safe default: cleanly exits on confirmed violation without false-positive permanent bans
    CallbackOnly,   // Invokes security callback without exiting (for custom telemetry/handling)
    AutoBlacklist   // Strict mode: reports violation to server (auto-bans HWID/key) and exits
};

struct SecurityConfig {
    std::vector<std::string> allowedHosts;
    std::vector<std::string> pinnedCertHashes;
    bool antiCrackEnabled = true;
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;
    bool enableWindowScan = false; // Off by default to avoid browser/IDE tab false positives
};

struct SecurityStatus {
    std::string protectionVersion = "ELITE-SHIELD-V5.1";
    bool ed25519FullBodyActive = false;
    bool zeroSecretMode = false;
    bool hmacDualLayerActive = false;
    size_t pinnedCertCount = 0;
    size_t allowedHostCount = 0;
    bool antiCrackEnabled = true;
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;
};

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

struct UpdateInfo {
    bool updateAvailable = false;
    std::string currentVersion;
    std::string latestVersion;
    std::string downloadUrl;
    std::string fileHash;
};

class api {
private:
    static constexpr const char* SDK_VERSION = "6.0.0";
    std::string baseUrl;
    std::string secret;
    std::string ed25519PublicKey = "YOUR_ED25519_PUBLIC_KEY_HERE";
    std::string sessionid;
    std::atomic<bool> initialized{false};
    std::atomic<bool> antiCrackEnabled{true};
    std::atomic<bool> enableWindowScan{false};
    std::atomic<bool> watchdogStarted{false};
    std::atomic<bool> stopWatchdog{false};
    std::atomic<bool> terminating{false};
    std::atomic<bool> stepKatOk{false};
    std::atomic<bool> stepAcOk{false};
    std::atomic<bool> stepCanonOk{false};
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;

    std::string lastUsername;
    std::string lastKey;
    std::vector<std::string> allowedHosts;
    std::vector<std::string> pinnedCertHashes;

    std::thread watchdogThread;
    std::mutex watchdogMutex;
    std::condition_variable watchdogCv;
    std::mutex stateMutex;

    std::function<void(const std::string&, const std::string&)> logCallback;
    std::function<void(const std::string&, const std::string&)> securityCallback;

#ifdef _WIN32
    HINTERNET hWinHttpSession = NULL;
    std::mutex httpMutex;
#endif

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
    std::vector<std::string> injectedModules = {
        "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
        "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
        "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
        "api_log", "dir_watch", "snxhk", "vmcheck"
    };

    void emitLog(const std::string& level, const std::string& msg) const {
        if (logCallback) {
            try { logCallback(level, msg); } catch (...) {}
        }
    }

    static std::string decodeEmbeddedSecret() {
        const std::vector<uint8_t> masked = { YOUR_APP_SECRET_XOR_BYTES };
        const std::vector<uint8_t> key = { YOUR_APP_SECRET_XOR_KEY };
        if (masked.empty() || key.empty()) return "";
        std::string out;
        out.resize(masked.size());
        for (size_t i = 0; i < masked.size(); ++i) {
            out[i] = static_cast<char>(masked[i] ^ key[i % key.size()]);
        }
        return out;
    }

    static std::string computeFileSha256A(const std::string& path) {
        std::ifstream f(path, std::ios::binary);
        if (!f.is_open()) return "";
        detail::Sha256 sha;
        uint8_t buf[8192];
        while (f.read(reinterpret_cast<char*>(buf), sizeof(buf)) || f.gcount() > 0) {
            sha.update(buf, static_cast<size_t>(f.gcount()));
        }
        uint8_t digest[32];
        sha.final(digest);
        return detail::toHex(digest, 32);
    }

#ifdef _WIN32
    static std::string computeFileSha256W(const std::wstring& path) {
        HANDLE hFile = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (hFile == INVALID_HANDLE_VALUE) return "";
        detail::Sha256 sha;
        uint8_t buf[8192];
        DWORD bytesRead = 0;
        while (ReadFile(hFile, buf, sizeof(buf), &bytesRead, NULL) && bytesRead > 0) {
            sha.update(buf, static_cast<size_t>(bytesRead));
        }
        CloseHandle(hFile);
        uint8_t digest[32];
        sha.final(digest);
        return detail::toHex(digest, 32);
    }

    static void cleanupOldUpdateBackup() {
        wchar_t selfPath[MAX_PATH] = {0};
        if (GetModuleFileNameW(NULL, selfPath, MAX_PATH) > 0) {
            std::wstring oldExe = std::wstring(selfPath) + L".old";
            DeleteFileW(oldExe.c_str());
        }
    }
#endif

    static std::string getBinaryHash() {
#ifdef _WIN32
        char path[MAX_PATH] = {0};
        if (GetModuleFileNameA(NULL, path, MAX_PATH) > 0) {
            return computeFileSha256A(path);
        }
#endif
        return "";
    }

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

    void mergeJsonStringArray(const detail::JsonValue* arrNode, std::vector<std::string>& dest, bool lowerCase = true) {
        if (!arrNode || !arrNode->isArray()) return;
        for (const auto& item : arrNode->asArray()) {
            if (!item.isString()) continue;
            std::string val = lowerCase ? toLower(item.asString()) : item.asString();
            if (!val.empty() && std::find(dest.begin(), dest.end(), val) == dest.end()) {
                dest.push_back(val);
            }
        }
    }

    // Zero-recursion violation handler: never calls reqRaw() on MITM/host/pin/crypto failures!
    void handleSecurityViolation(
        const std::string& detectedTool,
        const std::string& detectionType,
        const std::string& username = "",
        const std::string& key = "",
        bool allowServerReport = true
    ) {
        emitLog("SECURITY", "Violation (" + detectionType + "): " + detectedTool);
        if (securityCallback) {
            try { securityCallback(detectionType, detectedTool); } catch (...) {}
        }
        bool isHardCryptoOrMitm = (detectionType == "mitm");
        if (!isHardCryptoOrMitm && antiCrackAction == AntiCrackAction::CallbackOnly) {
            return;
        }
        // Re-entrancy guard prevents any stack overflow / infinite recursion
        if (terminating.exchange(true)) {
#ifdef _WIN32
            ExitProcess(1);
#else
            _exit(1);
#endif
        }
        // Only report to server when AutoBlacklist is opted-in AND channel is NOT compromised
        if (allowServerReport && !isHardCryptoOrMitm && antiCrackAction == AntiCrackAction::AutoBlacklist) {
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
            }, /*allowViolationTrigger=*/false);
        }
        std::cerr << "[ELITE SHIELD v5.0] Security violation detected (" << detectionType << ": " << detectedTool << "). Terminating." << std::endl;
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
        // Skip browsers, editors, and UWP containers to eliminate false positives on tab titles
        char clsBuf[128] = {0};
        if (GetClassNameA(hwnd, clsBuf, sizeof(clsBuf) - 1) > 0) {
            std::string cls = toLower(std::string(clsBuf));
            if (cls.find("chrome_widgetwin") != std::string::npos ||
                cls.find("mozillawindowclass") != std::string::npos ||
                cls.find("applicationframewindow") != std::string::npos ||
                cls == "notepad" || cls == "cabinetwclass") {
                return TRUE;
            }
        }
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
        if (!antiCrackEnabled.load()) { stepAcOk.store(true); return; }
#ifdef _WIN32
        // 1. Native + Remote + NtQueryInformationProcess Debugger Checks
        BOOL remoteDbg = FALSE;
        CheckRemoteDebuggerPresent(GetCurrentProcess(), &remoteDbg);
        if (IsDebuggerPresent() || remoteDbg) {
            handleSecurityViolation("IsDebuggerPresent", "debugger", username, key);
        }
        {
            typedef long (NTAPI *pNtQueryInformationProcess)(HANDLE, ULONG, PVOID, ULONG, PULONG);
            HMODULE hNtdll = GetModuleHandleA("ntdll.dll");
            if (hNtdll) {
                auto fnQuery = reinterpret_cast<pNtQueryInformationProcess>(GetProcAddress(hNtdll, "NtQueryInformationProcess"));
                if (fnQuery) {
                    uintptr_t dbgPort = 0;
                    if (fnQuery(GetCurrentProcess(), 0x7, &dbgPort, sizeof(dbgPort), NULL) == 0 && dbgPort != 0) {
                        handleSecurityViolation("NtQuery_ProcessDebugPort", "debugger", username, key);
                    }
                    HANDLE dbgObj = NULL;
                    if (fnQuery(GetCurrentProcess(), 0x1E, &dbgObj, sizeof(dbgObj), NULL) == 0 && dbgObj != NULL) {
                        handleSecurityViolation("NtQuery_ProcessDebugObject", "debugger", username, key);
                    }
                    DWORD dbgFlags = 1;
                    if (fnQuery(GetCurrentProcess(), 0x1F, &dbgFlags, sizeof(dbgFlags), NULL) == 0 && dbgFlags == 0) {
                        handleSecurityViolation("NtQuery_ProcessDebugFlags", "debugger", username, key);
                    }
                }
            }
        }

        // 1b. Inline API Hook / INT3 Software Breakpoint Scanner
        {
            const char* hookTargets[3][2] = {
                {"ntdll.dll", "NtSetInformationThread"},
                {"ntdll.dll", "NtQueryInformationProcess"},
                {"kernel32.dll", "IsDebuggerPresent"}
            };
            for (int hi = 0; hi < 3; ++hi) {
                HMODULE hm = GetModuleHandleA(hookTargets[hi][0]);
                FARPROC fp = hm ? GetProcAddress(hm, hookTargets[hi][1]) : NULL;
                if (fp) {
                    uint8_t b0 = *reinterpret_cast<const uint8_t*>(fp);
                    if (b0 == 0xCC || b0 == 0xE9 || b0 == 0xEB) {
                        handleSecurityViolation(std::string("api_hook:") + hookTargets[hi][1], "hook", username, key);
                    }
                }
            }
        }

        // 1c. Injected Cracker / Sandboxie DLL Scanner inside current process
        {
            HANDLE msnap = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, GetCurrentProcessId());
            if (msnap != INVALID_HANDLE_VALUE) {
                MODULEENTRY32 me;
                me.dwSize = sizeof(MODULEENTRY32);
                if (Module32First(msnap, &me)) {
                    do {
                        std::string mname = toLower(std::string(me.szModule));
                        for (const auto& badMod : injectedModules) {
                            if (!badMod.empty() && mname.find(toLower(badMod)) != std::string::npos) {
                                CloseHandle(msnap);
                                handleSecurityViolation(std::string("injected_dll:") + me.szModule, "injection", username, key);
                            }
                        }
                    } while (Module32Next(msnap, &me));
                }
                CloseHandle(msnap);
            }
        }

        // 2. Hardware Breakpoint Check (Debug Registers DR0-DR3)
        CONTEXT ctx;
        std::memset(&ctx, 0, sizeof(ctx));
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS;
        if (GetThreadContext(GetCurrentThread(), &ctx)) {
            if (ctx.Dr0 != 0 || ctx.Dr1 != 0 || ctx.Dr2 != 0 || ctx.Dr3 != 0) {
                handleSecurityViolation("HardwareBreakpoint_DRx", "debugger", username, key);
            }
        }

        // 3. Anti-Single-Step Timing Trap
        ULONGLONG t0 = GetTickCount64();
        volatile uint32_t acc = 0;
        for (uint32_t i = 0; i < 100000; ++i) acc ^= (i * 2654435761u);
        ULONGLONG dt = GetTickCount64() - t0;
        if (dt > 800 && acc != 0xFFFFFFFFu) {
            handleSecurityViolation("TimingAnomaly_SingleStep", "debugger", username, key);
        }

        // 4. Kernel Anti-Debug / Cheat / HTTP Debugger Driver Device Scan
        for (const auto& drv : kernelDriverDevices) {
            HANDLE hDrv = CreateFileA(drv.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
            if (hDrv != INVALID_HANDLE_VALUE) {
                CloseHandle(hDrv);
                handleSecurityViolation("kernel_driver:" + drv, "driver", username, key);
            }
        }

        // 5. Optional Window Title Scan (off by default; skips browsers/editors when enabled)
        if (enableWindowScan.load()) {
            EnumWinCtx wctx{ &crackerWindowKeywords, "" };
            EnumWindows(enumWinProc, reinterpret_cast<LPARAM>(&wctx));
            if (!wctx.matched.empty()) {
                handleSecurityViolation(wctx.matched, "window", username, key);
            }
        }

        // 6. Hosts File Tampering Check (catches loopback, LAN, AND VPS IP redirects!)
        {
            std::string hostTarget = extractHostFromUrl(baseUrl);
            std::ifstream hf("C:\\Windows\\System32\\drivers\\etc\\hosts");
            if (hf.is_open() && !hostTarget.empty()) {
                std::string line;
                while (std::getline(hf, line)) {
                    size_t hashPos = line.find('#');
                    if (hashPos != std::string::npos) line = line.substr(0, hashPos);
                    std::istringstream iss(toLower(line));
                    std::string ipTok, hostTok;
                    if (iss >> ipTok) {
                        while (iss >> hostTok) {
                            if (hostTok == hostTarget) {
                                handleSecurityViolation("hosts_tamper:" + hostTarget + "->" + ipTok, "mitm", username, key, /*allowServerReport=*/false);
                            }
                        }
                    }
                }
            }
        }

        // 7. Exact Process Scan (eliminates false-positive substring matches!)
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
                        if (!sig.empty() && pname == sig) {
                            CloseHandle(snap);
                            handleSecurityViolation(std::string(pe.szExeFile), "process", username, key);
                        }
                    }
                } while (Process32Next(snap, &pe));
            }
            CloseHandle(snap);
        }
#endif
        stepAcOk.store(true);
    }

    void startAntiCrackWatchdog() {
        bool expected = false;
        if (!watchdogStarted.compare_exchange_strong(expected, true)) return;
        stopWatchdog.store(false);
        watchdogThread = std::thread([this]() {
            hideThreadFromDebugger();
            int ticks = 0;
            std::unique_lock<std::mutex> lk(watchdogMutex);
            while (!stopWatchdog.load()) {
                if (watchdogCv.wait_for(lk, std::chrono::seconds(3), [this]() { return stopWatchdog.load(); })) {
                    break;
                }
                lk.unlock();
                if (antiCrackEnabled.load()) {
                    this->scanAntiCrack();
                }
                ticks++;
                // Live Ban / Revocation Heartbeat every ~18 seconds
                if (ticks % 6 == 0 && this->initialized.load() && !this->sessionid.empty() && !stopWatchdog.load()) {
                    try {
                        if (!this->check()) {
                            handleSecurityViolation("session_revoked_or_banned", "session", "", "", /*allowServerReport=*/false);
                        }
                    } catch (...) {}
                }
                lk.lock();
            }
        });
    }

    void stopWatchdogThread() {
        if (!watchdogStarted.exchange(false)) return;
        {
            std::lock_guard<std::mutex> lk(watchdogMutex);
            stopWatchdog.store(true);
        }
        watchdogCv.notify_all();
        if (watchdogThread.joinable()) {
            watchdogThread.join();
        }
    }

    static std::string urlEncode(const std::string& val) {
        std::ostringstream out;
        out << std::hex << std::uppercase;
        for (unsigned char c : val) {
            if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                c == '-' || c == '_' || c == '.' || c == '~') {
                out << static_cast<char>(c);
            } else {
                out << '%' << std::setw(2) << std::setfill('0') << static_cast<int>(c);
            }
        }
        return out.str();
    }

    static std::string extractHostFromUrl(const std::string& url) {
        std::string h = url;
        size_t sp = h.find("://");
        if (sp != std::string::npos) h = h.substr(sp + 3);
        size_t sl = h.find('/');
        if (sl != std::string::npos) h = h.substr(0, sl);
        size_t cl = h.find(':');
        if (cl != std::string::npos) h = h.substr(0, cl);
        return toLower(h);
    }

    bool isHostAllowed(const std::string& url) const {
        if (allowedHosts.empty()) return true;
        std::string target = extractHostFromUrl(url);
        for (const auto& ah : allowedHosts) {
            if (toLower(ah) == target) return true;
        }
        return false;
    }

#ifdef _WIN32
    static std::wstring utf8ToWide(const std::string& s) {
        if (s.empty()) return L"";
        int sz = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
        std::wstring ws(sz, 0);
        MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &ws[0], sz);
        return ws;
    }

    // RAII Reusable WinHTTP Session (opened once, closed cleanly in ~api())
    HINTERNET ensureWinHttpSession() {
        std::lock_guard<std::mutex> lk(httpMutex);
        if (!hWinHttpSession) {
            hWinHttpSession = WinHttpOpen(
                L"ELITE-SHIELD-V5/5.0",
                WINHTTP_ACCESS_TYPE_NO_PROXY,
                WINHTTP_NO_PROXY_NAME,
                WINHTTP_NO_PROXY_BYPASS,
                0
            );
            if (hWinHttpSession) {
                WinHttpSetTimeouts(hWinHttpSession, 10000, 10000, 10000, 15000);
            }
        }
        return hWinHttpSession;
    }

    static std::string certSha256Hex(PCCERT_CONTEXT pCert) {
        if (!pCert) return "";
        BYTE hash[32] = {0};
        DWORD hashLen = sizeof(hash);
        if (!CertGetCertificateContextProperty(pCert, CERT_SHA256_HASH_PROP_ID, hash, &hashLen) || hashLen != 32) {
            return "";
        }
        static const char* hex = "0123456789abcdef";
        std::string out(64, '0');
        for (int i = 0; i < 32; ++i) {
            out[i * 2] = hex[(hash[i] >> 4) & 0xF];
            out[i * 2 + 1] = hex[hash[i] & 0xF];
        }
        return out;
    }

    bool verifyWinHttpCertPinning(HINTERNET hRequest) {
        if (pinnedCertHashes.empty()) return true;
        PCCERT_CONTEXT pCert = NULL;
        DWORD cbCert = sizeof(pCert);
        if (!WinHttpQueryOption(hRequest, WINHTTP_OPTION_SERVER_CERT_CONTEXT, &pCert, &cbCert) || !pCert) {
            return false;
        }
        bool matched = false;
        std::string leafHash = certSha256Hex(pCert);
        for (const auto& pin : pinnedCertHashes) {
            if (leafHash == pin) { matched = true; break; }
        }
        if (!matched) {
            CERT_CHAIN_PARA chainPara;
            std::memset(&chainPara, 0, sizeof(chainPara));
            chainPara.cbSize = sizeof(chainPara);
            PCCERT_CHAIN_CONTEXT pChain = NULL;
            if (CertGetCertificateChain(NULL, pCert, NULL, pCert->hCertStore, &chainPara, 0, NULL, &pChain) && pChain) {
                for (DWORD ci = 0; ci < pChain->cChain && !matched; ++ci) {
                    PCERT_SIMPLE_CHAIN sc = pChain->rgpChain[ci];
                    for (DWORD ei = 0; ei < sc->cElement && !matched; ++ei) {
                        std::string h = certSha256Hex(sc->rgpElement[ei]->pCertContext);
                        for (const auto& pin : pinnedCertHashes) {
                            if (h == pin) { matched = true; break; }
                        }
                    }
                }
                CertFreeCertificateChain(pChain);
            }
        }
        CertFreeCertificateContext(pCert);
        return matched;
    }

    std::string reqRaw(const std::map<std::string, std::string>& params, bool allowViolationTrigger = true) {
        std::string url = baseUrl + "/";
        if (!isHostAllowed(url)) {
            if (allowViolationTrigger) {
                handleSecurityViolation("host_lock_violation:" + extractHostFromUrl(url), "mitm", "", "", /*allowServerReport=*/false);
            }
            return "{}";
        }
        std::string body;
        for (const auto& kv : params) {
            if (!body.empty()) body += "&";
            body += urlEncode(kv.first) + "=" + urlEncode(kv.second);
        }

        std::wstring wUrl = utf8ToWide(url);
        URL_COMPONENTS uc;
        std::memset(&uc, 0, sizeof(uc));
        uc.dwStructSize = sizeof(uc);
        wchar_t hostBuf[256] = {0};
        wchar_t pathBuf[2048] = {0};
        uc.lpszHostName = hostBuf;
        uc.dwHostNameLength = 255;
        uc.lpszUrlPath = pathBuf;
        uc.dwUrlPathLength = 2047;
        if (!WinHttpCrackUrl(wUrl.c_str(), (DWORD)wUrl.size(), 0, &uc)) return "{}";

        HINTERNET hSession = ensureWinHttpSession();
        if (!hSession) return "{}";

        HINTERNET hConnect = WinHttpConnect(hSession, hostBuf, uc.nPort, 0);
        if (!hConnect) return "{}";

        DWORD reqFlags = (uc.nScheme == INTERNET_SCHEME_HTTPS) ? WINHTTP_FLAG_SECURE : 0;
        HINTERNET hRequest = WinHttpOpenRequest(hConnect, L"POST", pathBuf[0] ? pathBuf : L"/", NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, reqFlags);
        if (!hRequest) { WinHttpCloseHandle(hConnect); return "{}"; }

        // Prevent silent downgrade or cross-host redirect spoofing
        DWORD redirPolicy = WINHTTP_OPTION_REDIRECT_POLICY_DISALLOW_HTTPS_TO_HTTP;
        WinHttpSetOption(hRequest, WINHTTP_OPTION_REDIRECT_POLICY, &redirPolicy, sizeof(redirPolicy));

        std::wstring headers = L"Content-Type: application/x-www-form-urlencoded\r\n";
        BOOL ok = WinHttpSendRequest(
            hRequest, headers.c_str(), (DWORD)headers.size(),
            body.empty() ? WINHTTP_NO_REQUEST_DATA : (LPVOID)body.data(),
            (DWORD)body.size(), (DWORD)body.size(), 0
        );
        std::string resp;
        if (ok && WinHttpReceiveResponse(hRequest, NULL)) {
            if ((reqFlags & WINHTTP_FLAG_SECURE) && !verifyWinHttpCertPinning(hRequest)) {
                WinHttpCloseHandle(hRequest);
                WinHttpCloseHandle(hConnect);
                if (allowViolationTrigger) {
                    handleSecurityViolation("tls_cert_pin_mismatch", "mitm", "", "", /*allowServerReport=*/false);
                }
                return "{}";
            }
            DWORD avail = 0;
            while (WinHttpQueryDataAvailable(hRequest, &avail) && avail > 0) {
                if (resp.size() + avail > 8 * 1024 * 1024) break;
                std::vector<char> chunk(avail);
                DWORD readBytes = 0;
                if (!WinHttpReadData(hRequest, chunk.data(), avail, &readBytes) || readBytes == 0) break;
                resp.append(chunk.data(), readBytes);
            }
        }
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        return resp.empty() ? "{}" : resp;
    }

    // Hardened Auto-Updater Downloader: HTTPS-only + Host Lock + Cert Pinning + No Redirects!
    bool winHttpDownloadToFile(const std::string& downloadUrl, const std::wstring& destPath) {
        if (!isHostAllowed(downloadUrl)) {
            emitLog("ERROR", "Update blocked by Host Locking: " + downloadUrl);
            return false;
        }
        std::wstring wUrl = utf8ToWide(downloadUrl);
        URL_COMPONENTS uc;
        std::memset(&uc, 0, sizeof(uc));
        uc.dwStructSize = sizeof(uc);
        wchar_t hostBuf[256] = {0};
        wchar_t pathBuf[2048] = {0};
        uc.lpszHostName = hostBuf;
        uc.dwHostNameLength = 255;
        uc.lpszUrlPath = pathBuf;
        uc.dwUrlPathLength = 2047;
        if (!WinHttpCrackUrl(wUrl.c_str(), (DWORD)wUrl.size(), 0, &uc)) return false;

        // Strictly refuse non-HTTPS update URLs (eliminates AuthLX HTTP downgrade flaw)
        if (uc.nScheme != INTERNET_SCHEME_HTTPS) {
            emitLog("ERROR", "Update rejected: non-HTTPS download URL is forbidden");
            return false;
        }

        HINTERNET hSession = ensureWinHttpSession();
        if (!hSession) return false;
        HINTERNET hConnect = WinHttpConnect(hSession, hostBuf, uc.nPort, 0);
        if (!hConnect) return false;
        HINTERNET hRequest = WinHttpOpenRequest(hConnect, L"GET", pathBuf[0] ? pathBuf : L"/", NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
        if (!hRequest) { WinHttpCloseHandle(hConnect); return false; }

        // Block arbitrary redirects to unpinned hosts
        DWORD redirNever = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
        WinHttpSetOption(hRequest, WINHTTP_OPTION_REDIRECT_POLICY, &redirNever, sizeof(redirNever));

        bool success = false;
        if (WinHttpSendRequest(hRequest, WINHTTP_NO_ADDITIONAL_HEADERS, 0, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) &&
            WinHttpReceiveResponse(hRequest, NULL)) {
            if (!verifyWinHttpCertPinning(hRequest)) {
                emitLog("ERROR", "Update rejected: TLS certificate pin mismatch");
                WinHttpCloseHandle(hRequest);
                WinHttpCloseHandle(hConnect);
                return false;
            }
            DWORD statusCode = 0, statusSize = sizeof(statusCode);
            WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, NULL, &statusCode, &statusSize, NULL);
            if (statusCode >= 200 && statusCode < 300) {
                HANDLE hFile = CreateFileW(destPath.c_str(), GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
                if (hFile != INVALID_HANDLE_VALUE) {
                    DWORD avail = 0;
                    success = true;
                    while (WinHttpQueryDataAvailable(hRequest, &avail) && avail > 0) {
                        std::vector<char> buf(avail);
                        DWORD r = 0, w = 0;
                        if (!WinHttpReadData(hRequest, buf.data(), avail, &r) || r == 0) break;
                        if (!WriteFile(hFile, buf.data(), r, &w, NULL)) { success = false; break; }
                    }
                    CloseHandle(hFile);
                }
            }
        }
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        return success;
    }
#else
    static size_t write_cb(char* ptr, size_t s, size_t n, std::string* out) {
        out->append(ptr, s * n);
        return s * n;
    }

    std::string reqRaw(const std::map<std::string, std::string>& params, bool allowViolationTrigger = true) {
        std::string url = baseUrl + "/";
        if (!isHostAllowed(url)) {
            if (allowViolationTrigger) {
                handleSecurityViolation("host_lock_violation:" + extractHostFromUrl(url), "mitm", "", "", /*allowServerReport=*/false);
            }
            return "{}";
        }
        CURL* c = curl_easy_init();
        if (!c) return "{}";
        std::string resp, body;
        for (const auto& kv : params) {
            if (!body.empty()) body += "&";
            body += urlEncode(kv.first) + "=" + urlEncode(kv.second);
        }
        curl_easy_setopt(c, CURLOPT_URL, url.c_str());
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, body.c_str());
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, write_cb);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &resp);
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 10L);
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYPEER, 1L);
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYHOST, 2L);
        curl_easy_setopt(c, CURLOPT_PROXY, "");
        curl_easy_setopt(c, CURLOPT_NOPROXY, "*");
        curl_easy_perform(c);
        curl_easy_cleanup(c);
        return resp;
    }
#endif

    // Full-Body Canonical JSON Dual Cryptographic Verifier (ELITE SHIELD v5.0)
    // Authenticates 100% of EVERY field in the parsed RFC 8259 JSON AST!
    detail::JsonValue verifyAndParseResponse(const std::string& raw, const std::string& sentNonce, const std::string& expectedMode) {
        detail::JsonValue root;
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid" || raw.empty()) {
            return root;
        }
        if (!detail::JsonValue::parse(raw, root) || !root.isObject()) {
            handleSecurityViolation("response_tamper:invalid_json_ast", "mitm", "", "", /*allowServerReport=*/false);
        }

        std::string respNonce = root.getString("nonce");
        std::string serverTs = root.getString("server_ts");
        std::string sig = root.getString("sig");
        std::string edSig = root.getString("ed25519_sig");
        std::string sigMode = root.getString("sig_mode");
        std::string sigVer = root.getString("sig_ver");

        if (sig.empty() || serverTs.empty() || respNonce != sentNonce) {
            handleSecurityViolation("response_tamper:missing_or_mismatched_sig", "mitm", "", "", /*allowServerReport=*/false);
        }
        if (sigVer != "5") {
            handleSecurityViolation("response_tamper:sig_version_downgrade", "mitm", "", "", /*allowServerReport=*/false);
        }
        try {
            long long srvTs = std::stoll(serverTs);
            long long nowTs = static_cast<long long>(std::time(nullptr));
            if (std::llabs(nowTs - srvTs) > 300) {
                handleSecurityViolation("response_tamper:expired_server_ts", "mitm", "", "", /*allowServerReport=*/false);
            }
        } catch (...) {
            handleSecurityViolation("response_tamper:bad_server_ts", "mitm", "", "", /*allowServerReport=*/false);
        }

        std::string sigKey;
        if (expectedMode == "v2") {
            if (sigMode != "v2") {
                handleSecurityViolation("response_tamper:sig_downgrade", "mitm", "", "", /*allowServerReport=*/false);
            }
            sigKey = secret + ":" + sentNonce;
        } else {
            sigKey = "EA2:" + ownerid + ":" + name + ":" + sentNonce;
        }

        // Canonicalize the ENTIRE JSON payload (every single nested object/array/field except sig & ed25519_sig)
        std::string canonicalPayload = root.toCanonicalJson({ "sig", "ed25519_sig" });

        // Layer 1: Full-Body Symmetric HMAC-SHA256
        std::string expectedSig = detail::hmacSha256Hex(sigKey, canonicalPayload);
        if (!detail::constantTimeEquals(sig, expectedSig)) {
            handleSecurityViolation("response_tamper:invalid_fullbody_hmac_sig", "mitm", "", "", /*allowServerReport=*/false);
        }
        // Layer 2: Full-Body Asymmetric RFC 8032 Ed25519 (unforgeable even in zero-secret mode or RAM dump!)
        if (ed25519PublicKey.size() == 64) {
            if (edSig.size() != 128 || !detail::Ed25519::verifyHex(edSig, canonicalPayload, ed25519PublicKey)) {
                handleSecurityViolation("response_tamper:invalid_fullbody_ed25519_sig", "mitm", "", "", /*allowServerReport=*/false);
            }
        }
        return root;
    }

    static std::string maskToHex6(unsigned int v) {
        static const char* hx = "0123456789abcdef";
        std::string s(6, '0');
        for (int i = 5; i >= 0; --i) { s[i] = hx[v & 0xFU]; v >>= 4; }
        return s;
    }

    void verifyShieldCoreKat() {
        const std::string katPk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
        const std::string katSig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b";
        if (!detail::Ed25519::verifyHex(katSig, "", katPk)) {
            handleSecurityViolation("shield_kat_failed", "tamper", "", "", /*allowServerReport=*/false);
        }
        stepKatOk.store(true);
    }

    void prepareCanonicalSeal() {
        detail::JsonValue chk;
        if (detail::JsonValue::parse("{\"b\":1,\"a\":2}", chk) && chk.toCanonicalJson({}) == "{\"a\":2,\"b\":1}") {
            stepCanonOk.store(true);
        }
    }

    detail::JsonValue reqAuthJson(std::map<std::string, std::string> params, std::string* rawOut = nullptr) {
        stepKatOk.store(false);
        stepAcOk.store(false);
        stepCanonOk.store(false);
        verifyShieldCoreKat();
        scanAntiCrack();
        prepareCanonicalSeal();
        unsigned int maskVal = (stepKatOk.load() ? 0x11A5C3U : 0U)
                             ^ (stepAcOk.load() ? 0x22B6D4U : 0U)
                             ^ (stepCanonOk.load() ? 0x44D8F6U : 0U);
        std::string shieldMask = maskToHex6(maskVal);

        std::string sentNonce = generateNonce();
        std::string tsStr = std::to_string(static_cast<long long>(std::time(nullptr)));
        std::string expectedMode = "v1";
        params["nonce"] = sentNonce;
        params["ts"] = tsStr;
        params["sig_ver"] = "5";
        params["sdk_ver"] = SDK_VERSION;
        params["shield_mask"] = shieldMask;
        std::string shieldKey;
        if (!secret.empty()) {
            expectedMode = "v2";
            params["sig_mode"] = "v2";
            params["client_proof"] = detail::hmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name);
            shieldKey = secret;
        } else {
            params["sig_mode"] = "v1";
            shieldKey = "EA2:" + ownerid + ":" + name;
        }
        params["shield_proof"] = detail::hmacSha256Hex(shieldKey, sentNonce + "|" + tsStr + "|" + std::string(SDK_VERSION) + "|" + shieldMask + "|" + ownerid + "|" + name);
        std::string raw = reqRaw(params, /*allowViolationTrigger=*/true);
        if (rawOut) *rawOut = raw;
        return verifyAndParseResponse(raw, sentNonce, expectedMode);
    }

    void checkInit() {
        if (!initialized.load()) {
            throw std::runtime_error("Call init() first before authenticating");
        }
    }

    void populateUserData(const detail::JsonValue& root) {
        const detail::JsonValue* info = root.get("info");
        if (!info || !info->isObject()) return;
        user_data.username = info->getString("username");
        user_data.ip = info->getString("ip");
        user_data.hwid = info->getString("hwid");
        user_data.createdate = info->getString("createdate");
        user_data.lastlogin = info->getString("lastlogin");
        parseSubscriptions(info);
    }

    void parseSubscriptions(const detail::JsonValue* infoNode) {
        user_data.subscriptions.clear();
        if (!infoNode || !infoNode->isObject()) return;
        const detail::JsonValue* subs = infoNode->get("subscriptions");
        if (!subs || !subs->isArray()) return;
        for (const auto& item : subs->asArray()) {
            if (!item.isObject()) continue;
            SubscriptionData sub_data;
            sub_data.subscription = item.getString("subscription");
            sub_data.expiry = item.getString("expiry");
            sub_data.timeleft = item.getString("timeleft");
            user_data.subscriptions.push_back(std::move(sub_data));
        }
    }

public:
    std::string name;
    std::string ownerid;
    std::string version;

    UserDataClass user_data;
    ResponseClass response;
    AppDataClass app_data;

    // Non-copyable RAII object (prevents dangling watchdog threads or double-closed WinHTTP handles)
    api(const api&) = delete;
    api& operator=(const api&) = delete;

    api(
        const std::string& name,
        const std::string& ownerid,
        const std::string& version,
        const std::string& baseUrl = "https://auth.excheatsofficial.xyz",
        const std::string& appSecret = "",
        const SecurityConfig& secCfg = SecurityConfig{}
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
        this->secret = appSecret.empty() ? decodeEmbeddedSecret() : appSecret;
        this->antiCrackEnabled.store(secCfg.antiCrackEnabled);
        this->antiCrackAction = secCfg.antiCrackAction;
        this->enableWindowScan.store(secCfg.enableWindowScan);
        setAllowedHosts(secCfg.allowedHosts);
        for (const auto& p : secCfg.pinnedCertHashes) addPinnedCert(p);
#ifdef _WIN32
        cleanupOldUpdateBackup();
#endif
    }

    ~api() {
        stopWatchdogThread();
#ifdef _WIN32
        std::lock_guard<std::mutex> lk(httpMutex);
        if (hWinHttpSession) {
            WinHttpCloseHandle(hWinHttpSession);
            hWinHttpSession = NULL;
        }
#endif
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

    // Structured Telemetry & Security Configuration
    void setLogCallback(std::function<void(const std::string&, const std::string&)> cb) { logCallback = std::move(cb); }
    void setSecurityCallback(std::function<void(const std::string&, const std::string&)> cb) { securityCallback = std::move(cb); }
    void setAntiCrackEnabled(bool enabled) { antiCrackEnabled.store(enabled); }
    void setAntiCrackAction(AntiCrackAction action) { antiCrackAction = action; }
    void setWindowScanEnabled(bool enabled) { enableWindowScan.store(enabled); }
    void enableZeroSecretMode() { secret.clear(); } // Uses pure Full-Body Ed25519 with zero client secret!

    SecurityStatus getSecurityStatus() const {
        SecurityStatus st;
        st.ed25519FullBodyActive = (ed25519PublicKey.size() == 64);
        st.zeroSecretMode = secret.empty();
        st.hmacDualLayerActive = !secret.empty();
        st.pinnedCertCount = pinnedCertHashes.size();
        st.allowedHostCount = allowedHosts.size();
        st.antiCrackEnabled = antiCrackEnabled.load();
        st.antiCrackAction = antiCrackAction;
        return st;
    }

    void init() {
        hideThreadFromDebugger();
        scanAntiCrack();
        std::map<std::string, std::string> data = {
            {"type", "init"},
            {"ver", version},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"hash", getBinaryHash()}
        };
        std::string raw;
        detail::JsonValue root = reqAuthJson(data, &raw);
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid") {
            response.success = false;
            response.message = "Application not found";
            throw std::runtime_error("Application not found");
        }
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) {
                sessionid = root.getString("sessionid");
                initialized.store(true);
                if (const detail::JsonValue* ai = root.get("appinfo"); ai && ai->isObject()) {
                    app_data.numUsers = ai->getString("numUsers");
                    app_data.numOnlineUsers = ai->getString("numOnlineUsers");
                    app_data.numKeys = ai->getString("numKeys");
                    app_data.version = ai->getString("version");
                    if (const detail::JsonValue* ac = ai->get("antiCrack"); ac && ac->isObject()) {
                        if (ac->has("enabled") && !ac->getBool("enabled", true)) {
                            antiCrackEnabled.store(false);
                        }
                        mergeJsonStringArray(ac->get("signatures"), crackerSignatures, true);
                        mergeJsonStringArray(ac->get("windowKeywords"), crackerWindowKeywords, true);
                        mergeJsonStringArray(ac->get("kernelDrivers"), kernelDriverDevices, false);
                        mergeJsonStringArray(ac->get("injectedModules"), injectedModules, true);
                    }
                }
                scanAntiCrack();
                startAntiCrackWatchdog();
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    bool check() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "check"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    std::string var(const std::string& varid) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "var"},
            {"varid", varid},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success ? response.message : "";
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
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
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
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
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
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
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
        }, /*allowViolationTrigger=*/false);
    }

    // Loopback-Only OAuth Handshake (strictly binds to 127.0.0.1 — NEVER exposes 0.0.0.0 to LAN!)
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

        int server_fd = static_cast<int>(socket(AF_INET, SOCK_STREAM, 0));
        if (server_fd < 0) return;

        int opt = 1;
        setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, reinterpret_cast<const char*>(&opt), sizeof(opt));

        struct sockaddr_in address;
        std::memset(&address, 0, sizeof(address));
        address.sin_family = AF_INET;
        address.sin_addr.s_addr = htonl(INADDR_LOOPBACK); // 127.0.0.1 ONLY
        address.sin_port = htons(1337);

        if (bind(server_fd, reinterpret_cast<struct sockaddr*>(&address), sizeof(address)) < 0 ||
            listen(server_fd, 1) < 0) {
#ifdef _WIN32
            closesocket(server_fd);
            WSACleanup();
#else
            close(server_fd);
#endif
            return;
        }

        int client_fd = static_cast<int>(accept(server_fd, NULL, NULL));
        if (client_fd >= 0) {
#ifdef _WIN32
            DWORD timeoutMs = 15000;
            setsockopt(client_fd, SOL_SOCKET, SO_RCVTIMEO, reinterpret_cast<const char*>(&timeoutMs), sizeof(timeoutMs));
#else
            struct timeval tv{15, 0};
            setsockopt(client_fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
#endif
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
                    send(client_fd, html.c_str(), static_cast<int>(html.length()), 0);

                    std::map<std::string, std::string> data = {
                        {"type", "login"},
                        {"username", user},
                        {"token", token},
                        {"hwid", getHwid()},
                        {"sessionid", sessionid},
                        {"name", name},
                        {"ownerid", ownerid}
                    };
                    detail::JsonValue root = reqAuthJson(data);
                    std::string resOwner = root.getString("ownerid");
                    bool resSuccess = root.getBool("success");

                    if (resOwner == ownerid || !resSuccess) {
                        response.success = resSuccess;
                        response.message = root.getString("message");
                        if (response.success) populateUserData(root);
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
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");
        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    std::string expirydaysleft(const std::string& type, int sub) {
        checkInit();
        if (sub < 0 || sub >= (int)user_data.subscriptions.size()) return "0";
        try {
            long long expiry_sec = std::stoll(user_data.subscriptions[sub].expiry);
            time_t now = time(nullptr);
            time_t diff = expiry_sec - now;
            if (diff < 0) return "0";
            std::string t = toLower(type);
            if (t == "months") return std::to_string(diff / (30 * 24 * 3600));
            if (t == "days") return std::to_string(diff / (24 * 3600));
            if (t == "hours") return std::to_string(diff / 3600);
            return "0";
        } catch (...) {
            return "0";
        }
    }

    // ---------------------------------------------------------
    // ELITE SHIELD v5.0 — Security Pinning & Developer Features
    // ---------------------------------------------------------
    void setAllowedHosts(const std::vector<std::string>& hosts) {
        allowedHosts.clear();
        for (const auto& h : hosts) {
            if (!h.empty()) allowedHosts.push_back(toLower(h));
        }
    }

    void addAllowedHost(const std::string& host) {
        if (!host.empty()) allowedHosts.push_back(toLower(host));
    }

    void addPinnedCert(const std::string& sha256Hex) {
        std::string clean;
        for (char c : sha256Hex) {
            if (c != ':' && c != ' ' && c != '-') clean.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
        }
        if (clean.size() == 64 && std::find(pinnedCertHashes.begin(), pinnedCertHashes.end(), clean) == pinnedCertHashes.end()) {
            pinnedCertHashes.push_back(clean);
        }
    }

    bool set_user_var(const std::string& varKey, const std::string& varValue) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "setvar"},
            {"var", varKey},
            {"data", varValue},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    std::string get_user_var(const std::string& varKey) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "getuservar"},
            {"var", varKey},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return "";
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            std::string val = info->getString("response");
            if (!val.empty()) return val;
        }
        return response.message;
    }

    bool upgrade(const std::string& username, const std::string& key) {
        checkInit();
        scanAntiCrack(username, key);
        std::map<std::string, std::string> data = {
            {"type", "upgrade"},
            {"username", username},
            {"key", key},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) parseSubscriptions(root.get("info"));
        return response.success;
    }

    bool change_username(const std::string& newUsername) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "changeusername"},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"new_username", newUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) {
            user_data.username = newUsername;
            lastUsername = newUsername;
        }
        return response.success;
    }

    bool forgot_hwid(const std::string& username, const std::string& newPassword) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "forgot"},
            {"username", username},
            {"new_password", newPassword},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    UpdateInfo check_update() {
        checkInit();
        UpdateInfo info;
        info.currentVersion = version;
        std::map<std::string, std::string> data = {
            {"type", "checkupdate"},
            {"ver", version},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (const detail::JsonValue* inf = root.get("info"); inf && inf->isObject()) {
            info.updateAvailable = inf->getBool("update_available");
            info.latestVersion = inf->getString("latest_version");
            info.downloadUrl = inf->getString("download_url");
            info.fileHash = toLower(inf->getString("file_hash"));
        }
        return info;
    }

    // Verified SHA-256 + HTTPS-Only + Cert-Pinned + No-Redirect Auto-Updater
    bool perform_update(const std::string& downloadUrl, const std::string& expectedSha256Hex) {
#ifdef _WIN32
        if (downloadUrl.empty()) return false;
        std::string expectedHash = toLower(expectedSha256Hex);
        if (expectedHash.size() != 64) {
            emitLog("ERROR", "Update refused: valid 64-char SHA-256 expectedSha256Hex is mandatory");
            return false;
        }
        wchar_t selfPath[MAX_PATH] = {0};
        if (!GetModuleFileNameW(NULL, selfPath, MAX_PATH)) return false;
        std::wstring currentExe(selfPath);
        std::wstring tempNew = currentExe + L".new";
        std::wstring tempOld = currentExe + L".old";
        DeleteFileW(tempOld.c_str());
        DeleteFileW(tempNew.c_str());

        if (!winHttpDownloadToFile(downloadUrl, tempNew)) {
            DeleteFileW(tempNew.c_str());
            return false;
        }
        // Mandatory cryptographic SHA-256 integrity check BEFORE replacing or executing!
        std::string actualHash = computeFileSha256W(tempNew);
        if (!detail::constantTimeEquals(actualHash, expectedHash)) {
            DeleteFileW(tempNew.c_str());
            emitLog("ERROR", "Update rejected: SHA-256 mismatch (expected " + expectedHash + ", got " + actualHash + ")");
            return false;
        }
        if (!MoveFileExW(currentExe.c_str(), tempOld.c_str(), MOVEFILE_REPLACE_EXISTING)) {
            DeleteFileW(tempNew.c_str());
            return false;
        }
        if (!MoveFileExW(tempNew.c_str(), currentExe.c_str(), MOVEFILE_REPLACE_EXISTING)) {
            MoveFileExW(tempOld.c_str(), currentExe.c_str(), MOVEFILE_REPLACE_EXISTING);
            return false;
        }
        stopWatchdogThread();
        STARTUPINFOW si;
        PROCESS_INFORMATION pi;
        std::memset(&si, 0, sizeof(si));
        std::memset(&pi, 0, sizeof(pi));
        si.cb = sizeof(si);
        if (CreateProcessW(currentExe.c_str(), NULL, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
            CloseHandle(pi.hProcess);
            CloseHandle(pi.hThread);
            ExitProcess(0);
        }
        return true;
#else
        (void)downloadUrl;
        (void)expectedSha256Hex;
        return false;
#endif
    }

    bool perform_update(const UpdateInfo& update) {
        return perform_update(update.downloadUrl, update.fileHash);
    }

    bool log(const std::string& message) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "log"},
            {"pcuser", !user_data.username.empty() ? user_data.username : lastUsername},
            {"message", message},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    // Authenticated Ed25519-Signed File/Payload Download with Mandatory SHA-256 Verification
    std::vector<uint8_t> download(const std::string& fileid) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "file"},
            {"fileid", fileid},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"format", "json"}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return {};
        const detail::JsonValue* info = root.get("info");
        if (!info || !info->isObject()) return {};
        std::string hexStr = info->getString("contents");
        if (hexStr.empty() || (hexStr.size() % 2) != 0) return {};
        std::vector<uint8_t> out(hexStr.size() / 2);
        auto hexNib = [](char c) -> int {
            if (c >= '0' && c <= '9') return c - '0';
            if (c >= 'a' && c <= 'f') return c - 'a' + 10;
            if (c >= 'A' && c <= 'F') return c - 'A' + 10;
            return -1;
        };
        for (size_t i = 0; i < out.size(); ++i) {
            int hi = hexNib(hexStr[i * 2]), lo = hexNib(hexStr[i * 2 + 1]);
            if (hi < 0 || lo < 0) return {};
            out[i] = static_cast<uint8_t>((hi << 4) | lo);
        }
        std::string expectedHash = toLower(info->getString("file_hash"));
        if (!expectedHash.empty()) {
            detail::Sha256 sha;
            if (!out.empty()) sha.update(out.data(), out.size());
            uint8_t dig[32];
            sha.final(dig);
            std::string actualHash = detail::toHex(dig, 32);
            if (!detail::constantTimeEquals(actualHash, expectedHash)) {
                handleSecurityViolation("file_download_sha256_mismatch", "mitm", "", "", /*allowServerReport=*/false);
            }
        }
        return out;
    }

    // Server-Side Hidden Webhook Proxy (target Discord/API URL NEVER appears in client binary!)
    std::string webhook(const std::string& webid, const std::string& params = "", const std::string& body = "", const std::string& conttype = "application/json") {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "webhook"},
            {"webid", webid},
            {"params", params},
            {"body", body},
            {"conttype", conttype},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return "";
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            return info->getString("response");
        }
        return "";
    }

    bool checkblacklist() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "checkblacklist"},
            {"hwid", getHwid()},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            if (info->getBool("blacklisted")) return true;
        }
        return response.success;
    }

    bool fetchStats() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "fetchstats"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) {
            if (const detail::JsonValue* ai = root.get("appinfo"); ai && ai->isObject()) {
                app_data.numUsers = ai->getString("numUsers");
                app_data.numOnlineUsers = ai->getString("numOnlineUsers");
                app_data.numKeys = ai->getString("numKeys");
                app_data.version = ai->getString("version");
            }
        }
        return response.success;
    }

    bool has_active_subscription() const {
        if (user_data.subscriptions.empty()) return false;
        long long now = static_cast<long long>(std::time(nullptr));
        for (const auto& s : user_data.subscriptions) {
            try {
                if (std::stoll(s.expiry) > now) return true;
            } catch (...) {}
        }
        return false;
    }
};

} // namespace KeyAuth

namespace elite {
    namespace auth = KeyAuth;
}
"""
    },
    "lua": {
        "elite.lua": r"""-- =====================================================
-- elite.lua — ELITE Auth SDK (Lua 5.1–5.4 / LuaJIT) — ELITE SHIELD v5.1
-- Full-Body Canonical JSON HMAC-SHA256 + Server-Side Download/Webhook Proxy (Zero Deps)
-- Zero-Plaintext-Secret Challenge-Response + Host Locking + Zero-Recursion MITM Guard
-- =====================================================

local Elite = {}
Elite.__index = Elite

-- ── Pure-Lua 32-bit Bitwise & SHA-256 / HMAC-SHA256 ──
local MOD32 = 4294967296
local function u32(x) return x % MOD32 end

local function band(a, b)
    local r, bit = 0, 1
    a, b = u32(a), u32(b)
    while a > 0 and b > 0 do
        if (a % 2 == 1) and (b % 2 == 1) then r = r + bit end
        a = math.floor(a / 2)
        b = math.floor(b / 2)
        bit = bit * 2
    end
    return r
end

local function bxor(a, b)
    local r, bit = 0, 1
    a, b = u32(a), u32(b)
    while a > 0 or b > 0 do
        if (a % 2) ~= (b % 2) then r = r + bit end
        a = math.floor(a / 2)
        b = math.floor(b / 2)
        bit = bit * 2
    end
    return r
end

local function bnot(a) return (MOD32 - 1) - u32(a) end
local function rshift(a, n) return math.floor(u32(a) / (2 ^ n)) end
local function rrotate(a, n)
    a = u32(a)
    local d = 2 ^ n
    return u32(math.floor(a / d) + (a % d) * (MOD32 / d))
end

local SHA256_K = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
}

local function sha256_raw(msg)
    local len = #msg
    local bitlen_hi = math.floor(len / 536870912)
    local bitlen_lo = (len * 8) % MOD32
    local pad_len = (55 - len) % 64
    msg = msg .. "\128" .. string.rep("\0", pad_len)
        .. string.char(
            math.floor(bitlen_hi / 16777216) % 256,
            math.floor(bitlen_hi / 65536) % 256,
            math.floor(bitlen_hi / 256) % 256,
            bitlen_hi % 256,
            math.floor(bitlen_lo / 16777216) % 256,
            math.floor(bitlen_lo / 65536) % 256,
            math.floor(bitlen_lo / 256) % 256,
            bitlen_lo % 256
        )

    local H = {
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    }
    local w = {}
    for chunk = 1, #msg, 64 do
        for i = 0, 15 do
            local p = chunk + i * 4
            local b1, b2, b3, b4 = msg:byte(p, p + 3)
            w[i + 1] = b1 * 16777216 + b2 * 65536 + b3 * 256 + b4
        end
        for i = 17, 64 do
            local v15, v2 = w[i - 15], w[i - 2]
            local s0 = bxor(bxor(rrotate(v15, 7), rrotate(v15, 18)), rshift(v15, 3))
            local s1 = bxor(bxor(rrotate(v2, 17), rrotate(v2, 19)), rshift(v2, 10))
            w[i] = u32(w[i - 16] + s0 + w[i - 7] + s1)
        end
        local a, b, c, d, e, f, g, h = H[1], H[2], H[3], H[4], H[5], H[6], H[7], H[8]
        for i = 1, 64 do
            local S1 = bxor(bxor(rrotate(e, 6), rrotate(e, 11)), rrotate(e, 25))
            local ch = bxor(band(e, f), band(bnot(e), g))
            local t1 = u32(h + S1 + ch + SHA256_K[i] + w[i])
            local S0 = bxor(bxor(rrotate(a, 2), rrotate(a, 13)), rrotate(a, 22))
            local maj = bxor(bxor(band(a, b), band(a, c)), band(b, c))
            local t2 = u32(S0 + maj)
            h, g, f, e = g, f, e, u32(d + t1)
            d, c, b, a = c, b, a, u32(t1 + t2)
        end
        H[1] = u32(H[1] + a); H[2] = u32(H[2] + b); H[3] = u32(H[3] + c); H[4] = u32(H[4] + d)
        H[5] = u32(H[5] + e); H[6] = u32(H[6] + f); H[7] = u32(H[7] + g); H[8] = u32(H[8] + h)
    end
    local out = {}
    for i = 1, 8 do
        local v = H[i]
        out[#out + 1] = string.char(
            math.floor(v / 16777216) % 256,
            math.floor(v / 65536) % 256,
            math.floor(v / 256) % 256,
            v % 256
        )
    end
    return table.concat(out)
end

local function to_hex(raw)
    return (raw:gsub(".", function(c) return string.format("%02x", c:byte()) end))
end

local function sha256_hex(msg) return to_hex(sha256_raw(msg)) end

local function hmac_sha256_hex(key, msg)
    if #key > 64 then key = sha256_raw(key) end
    if #key < 64 then key = key .. string.rep("\0", 64 - #key) end
    local ipad, opad = {}, {}
    for i = 1, 64 do
        local kb = key:byte(i)
        ipad[i] = string.char(bxor(kb, 0x36))
        opad[i] = string.char(bxor(kb, 0x5c))
    end
    local inner = sha256_raw(table.concat(ipad) .. msg)
    return to_hex(sha256_raw(table.concat(opad) .. inner))
end

local function const_eq(a, b)
    if type(a) ~= "string" or type(b) ~= "string" or #a ~= #b then return false end
    local diff = 0
    for i = 1, #a do
        diff = bxor(diff, bxor(a:byte(i), b:byte(i)))
    end
    return diff == 0
end

local function url_encode(s)
    s = tostring(s or "")
    s = s:gsub("\n", "\r\n")
    return (s:gsub("([^%w%-_%.~])", function(c) return string.format("%%%02X", c:byte()) end))
end

local _nonce_seq = 0
local function generate_nonce()
    _nonce_seq = _nonce_seq + 1
    local seed = tostring(os.time()) .. "|" .. tostring(os.clock()) .. "|" .. tostring(_nonce_seq) .. "|" .. tostring(math.random(1, 2147483647)) .. "|" .. tostring({})
    return sha256_hex(seed):sub(1, 32)
end

local DEFAULT_CRACKER_PROCS = {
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
}

local SDK_VERSION = "6.0.0"
local EMBEDDED_SECRET_MASKED = { YOUR_APP_SECRET_XOR_BYTES }
local EMBEDDED_SECRET_KEY = { YOUR_APP_SECRET_XOR_KEY }
local EMBEDDED_CORE_MASKED = { YOUR_CORE_SHA256_XOR_BYTES }
local EMBEDDED_CORE_KEY = { YOUR_CORE_SHA256_XOR_KEY }

local function decode_embedded_secret()
    if #EMBEDDED_SECRET_MASKED == 0 or #EMBEDDED_SECRET_KEY == 0 then return "" end
    local out = {}
    local klen = #EMBEDDED_SECRET_KEY
    for i = 1, #EMBEDDED_SECRET_MASKED do
        local k = EMBEDDED_SECRET_KEY[((i - 1) % klen) + 1]
        out[i] = string.char(bxor(EMBEDDED_SECRET_MASKED[i], k))
    end
    return table.concat(out):gsub("^%s*(.-)%s*$", "%1")
end

function Elite.new(base_url, secret)
    math.randomseed(os.time() + math.floor(os.clock() * 100000))
    local raw_secret = tostring(secret or ""):gsub("^%s*(.-)%s*$", "%1")
    if raw_secret == "" then raw_secret = decode_embedded_secret() end

    local sigs = {}
    for _, v in ipairs(DEFAULT_CRACKER_PROCS) do sigs[#sigs + 1] = v end

    local self = setmetatable({
        base_url = (base_url or "https://auth.excheatsofficial.xyz"):gsub("/$", ""),
        secret = raw_secret,
        user_data = { username = "", ip = "", hwid = "", createdate = "", lastlogin = "", subscriptions = {} },
        response = { success = false, message = "" },
        app_data = { numUsers = "", numOnlineUsers = "", numKeys = "", version = "" },
        sessionid = "",
        initialized = false,
        anti_crack_enabled = true,
        cracker_signatures = sigs,
        allowed_hosts = {},
        last_username = "",
        last_key = "",
        step_kat = false,
        step_ac = false,
        step_canon = false
    }, Elite)
    return self
end

function Elite:set_allowed_hosts(hosts)
    self.allowed_hosts = {}
    if type(hosts) == "table" then
        for _, h in ipairs(hosts) do
            if type(h) == "string" and h ~= "" then
                self.allowed_hosts[#self.allowed_hosts + 1] = h:lower()
            end
        end
    end
end

function Elite:get_hwid()
    local is_win = package.config:sub(1, 1) == "\\"
    local parts = {}
    if is_win then
        parts[#parts + 1] = os.getenv("COMPUTERNAME") or ""
        parts[#parts + 1] = os.getenv("USERNAME") or ""
        parts[#parts + 1] = os.getenv("PROCESSOR_IDENTIFIER") or ""
        local p = io.popen('reg query "HKLM\\SOFTWARE\\Microsoft\\Cryptography" /v MachineGuid 2>nul')
        if p then
            local out = p:read("*a") or ""
            p:close()
            local mg = out:match("MachineGuid%s+REG_SZ%s+(%S+)")
            if mg then parts[#parts + 1] = mg end
        end
    else
        parts[#parts + 1] = os.getenv("HOSTNAME") or os.getenv("USER") or "unix"
    end
    local raw = table.concat(parts, "|")
    if raw == "" then raw = "lua_hwid" end
    return sha256_hex(raw):sub(1, 32):upper()
end

function Elite:jsonVal(json, key)
    if type(json) ~= "string" then return "" end
    local s_val = json:match('"' .. key .. '"%s*:%s*"([^"]*)"')
    if s_val ~= nil then return s_val end
    local p_val = json:match('"' .. key .. '"%s*:%s*([^,%}%]%s]+)')
    if p_val ~= nil then return p_val end
    return ""
end

function Elite:parseSignatures(raw)
    local arr = raw:match('"signatures"%s*:%s*%[(.-)%]')
    if not arr then return end
    local seen = {}
    for _, v in ipairs(self.cracker_signatures) do seen[v:lower()] = true end
    for item in arr:gmatch('"([^"]+)"') do
        local low = item:lower()
        if low ~= "" and not seen[low] then
            seen[low] = true
            self.cracker_signatures[#self.cracker_signatures + 1] = low
        end
    end
end

function Elite:postRaw(params)
    if self.allowed_hosts and #self.allowed_hosts > 0 then
        local host = (self.base_url:match("^https?://([^/:]+)") or ""):lower()
        local allowed = false
        for _, ah in ipairs(self.allowed_hosts) do
            if ah == host then allowed = true; break end
        end
        if not allowed then
            self:triggerAntiCrack("host_lock_violation:" .. host, "mitm")
        end
    end
    local parts = {}
    for k, v in pairs(params) do
        parts[#parts + 1] = url_encode(k) .. "=" .. url_encode(v)
    end
    local body = table.concat(parts, "&")
    local ltn12 = require("ltn12")
    local resp = {}
    local is_https = self.base_url:lower():sub(1, 8) == "https://"
    local ok_ssl, https = pcall(require, "ssl.https")
    local http = require("socket.http")
    local req_fn = (is_https and ok_ssl and https) and https.request or http.request

    local req_tbl = {
        url = self.base_url .. "/",
        method = "POST",
        headers = {
            ["content-type"] = "application/x-www-form-urlencoded",
            ["content-length"] = tostring(#body)
        },
        source = ltn12.source.string(body),
        sink = ltn12.sink.table(resp)
    }
    if is_https and ok_ssl and https then
        req_tbl.protocol = "tlsv1_2"
        req_tbl.verify = "peer"
    end

    local ok = req_fn(req_tbl)
    if not ok then
        self.response.success = false
        self.response.message = "Connection failed"
        return ""
    end
    return table.concat(resp)
end

function Elite:triggerAntiCrack(detected_tool, detection_type, username, key)
    if self._terminating then os.exit(1) end
    self._terminating = true
    if detection_type ~= "mitm" and self.anti_crack_auto_blacklist then
        pcall(function()
            self:postRaw({
                type = "anticrack",
                name = self.name or "",
                ownerid = self.ownerid or "",
                sessionid = self.sessionid or "",
                hwid = self:get_hwid(),
                username = (username and username ~= "") and username or ((self.last_username ~= "") and self.last_username or self.user_data.username),
                key = (key and key ~= "") and key or self.last_key,
                detected_tool = detected_tool,
                detection_type = detection_type or "process"
            })
        end)
    end
    io.stderr:write("[ELITE SHIELD v5.0] Security violation detected (" .. tostring(detection_type) .. ": " .. tostring(detected_tool) .. "). Terminating.\n")
    os.exit(1)
end

-- Pure-Lua RFC 8259 JSON Canonicalizer (byte-exact match to server full-body signing)
local function lua_json_canonicalize(raw, skip_keys)
    local p = 1
    local n = #raw
    local function ws()
        while p <= n do
            local b = raw:byte(p)
            if b == 32 or b == 9 or b == 10 or b == 13 then p = p + 1 else break end
        end
    end
    local function parse_str()
        if raw:byte(p) ~= 34 then error("expected quote") end
        local start = p
        p = p + 1
        while p <= n do
            local c = raw:byte(p)
            if c == 34 then p = p + 1; return raw:sub(start, p - 1) end
            if c == 92 then p = p + 2 else p = p + 1 end
        end
        error("unterminated string")
    end
    local parse_val
    parse_val = function(is_top)
        ws()
        local b = raw:byte(p)
        if b == 123 then -- {
            p = p + 1
            ws()
            local entries = {}
            if raw:byte(p) == 125 then p = p + 1; return "{}" end
            while true do
                ws()
                local kraw = parse_str()
                local kplain = kraw:sub(2, -2)
                ws()
                if raw:byte(p) ~= 58 then error("expected :") end
                p = p + 1
                local vraw = parse_val(false)
                if not (is_top and skip_keys and skip_keys[kplain]) then
                    entries[#entries + 1] = { k = kplain, kraw = kraw, v = vraw }
                end
                ws()
                local sep = raw:byte(p)
                if sep == 44 then p = p + 1
                elseif sep == 125 then p = p + 1; break
                else error("expected , or }") end
            end
            table.sort(entries, function(a, b2) return a.k < b2.k end)
            local out = {}
            for i = 1, #entries do out[i] = entries[i].kraw .. ":" .. entries[i].v end
            return "{" .. table.concat(out, ",") .. "}"
        elseif b == 91 then -- [
            p = p + 1
            ws()
            local items = {}
            if raw:byte(p) == 93 then p = p + 1; return "[]" end
            while true do
                items[#items + 1] = parse_val(false)
                ws()
                local sep = raw:byte(p)
                if sep == 44 then p = p + 1
                elseif sep == 93 then p = p + 1; break
                else error("expected , or ]") end
            end
            return "[" .. table.concat(items, ",") .. "]"
        elseif b == 34 then
            return parse_str()
        elseif raw:sub(p, p + 3) == "true" then p = p + 4; return "true"
        elseif raw:sub(p, p + 4) == "false" then p = p + 5; return "false"
        elseif raw:sub(p, p + 3) == "null" then p = p + 4; return "null"
        else
            local num = raw:match("^%-?%d+%.?%d*[eE]?[%+%-]?%d*", p)
            if not num or #num == 0 then error("bad token") end
            p = p + #num
            return num
        end
    end
    return parse_val(true)
end

-- <ELITE_SHIELD_CORE>
function Elite:scanAntiCrack(username, key)
    if not self.anti_crack_enabled then self.step_ac = true; return end
    -- 1. Active Lua debugger / hook detection
    if debug and debug.gethook and debug.gethook() ~= nil then
        self:triggerAntiCrack("LuaDebugHook", "debugger", username, key)
    end

    -- 2. MITM proxy environment variables
    for _, env_k in ipairs({ "HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "SSL_CERT_FILE" }) do
        local v = os.getenv(env_k)
        if v and v ~= "" then
            local lv = v:lower()
            if lv:find("127.0.0.1", 1, true) or lv:find("localhost", 1, true) or lv:find("fiddler", 1, true)
                or lv:find("charles", 1, true) or lv:find("burp", 1, true) or lv:find("mitm", 1, true) then
                self:triggerAntiCrack("mitm_env:" .. env_k, "mitm", username, key)
            end
        end
    end

    -- 3. Hosts file tampering check
    local is_win = package.config:sub(1, 1) == "\\"
    local auth_host = self.base_url:match("^https?://([^/:]+)")
    if auth_host then
        auth_host = auth_host:lower()
        local hosts_path = is_win and "C:\\Windows\\System32\\drivers\\etc\\hosts" or "/etc/hosts"
        local hf = io.open(hosts_path, "r")
        if hf then
            for line in hf:lines() do
                local clean = line:gsub("#.*$", ""):lower()
                if clean:find(auth_host, 1, true) then
                    hf:close()
                    self:triggerAntiCrack("hosts_tamper:" .. auth_host, "mitm", username, key)
                end
            end
            hf:close()
        end
    end

    -- 4. Exact running process scan (eliminates false-positive substring matches)
    local cmd = is_win and "tasklist /FO CSV /NH 2>nul" or "ps -eo comm= 2>/dev/null"
    local p = io.popen(cmd)
    if p then
        local out = p:read("*a") or ""
        p:close()
        for line in out:gmatch("[^\r\n]+") do
            local pname = is_win and (line:match('^"([^"]+)"') or "") or line:gsub("^%s*(.-)%s*$", "%1")
            pname = pname:lower():gsub("%.exe$", "")
            if pname ~= "" then
                for _, sig_raw in ipairs(self.cracker_signatures) do
                    local sig = sig_raw:lower():gsub("%.exe$", "")
                    if sig ~= "" and pname == sig then
                        self:triggerAntiCrack(pname, "process", username, key)
                    end
                end
            end
        end
    end
    self.step_ac = true
end

local function verify_shield_source_seal()
    if #EMBEDDED_CORE_MASKED ~= 64 or #EMBEDDED_CORE_KEY == 0 then return true end
    local exp_t = {}
    local klen = #EMBEDDED_CORE_KEY
    for i = 1, #EMBEDDED_CORE_MASKED do
        exp_t[i] = string.char(bxor(EMBEDDED_CORE_MASKED[i], EMBEDDED_CORE_KEY[((i - 1) % klen) + 1]))
    end
    local expected_digest = table.concat(exp_t)
    local info = debug and debug.getinfo and debug.getinfo(1, "S")
    if not info or not info.source or info.source:sub(1, 1) ~= "@" then return true end
    local fh = io.open(info.source:sub(2), "rb")
    if not fh then return true end
    local src = fh:read("*a")
    fh:close()
    local s_tag, e_tag = "-- <ELITE_SHIELD_CORE>", "-- </ELITE_SHIELD_CORE>"
    local s_i = src:find(s_tag, 1, true)
    local e_i = src:find(e_tag, 1, true)
    if not s_i or not e_i or e_i <= s_i then
        print("[ELITE SHIELD CORRUPT] Security core markers stripped. Aborting.")
        os.exit(1)
    end
    local inner = src:sub(s_i + #s_tag, e_i - 1)
    local lines = {}
    for ln in inner:gmatch("[^\r\n]+") do
        local st = ln:gsub("^%s*(.-)%s*$", "%1")
        if st ~= "" then lines[#lines + 1] = st end
    end
    local actual = sha256_hex(table.concat(lines, "\n"))
    if not const_eq(actual, expected_digest) then
        print("[ELITE SHIELD CORRUPT] Security core code was modified or tampered. Aborting.")
        os.exit(1)
    end
    return true
end

function Elite:verifyShieldCoreKat()
    local kat_hmac = hmac_sha256_hex("key", "The quick brown fox jumps over the lazy dog")
    if kat_hmac ~= "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8" or not verify_shield_source_seal() then
        print("[ELITE SHIELD CORRUPT] Cryptographic KAT verification failed.")
        os.exit(1)
    end
    self.step_kat = true
end

function Elite:prepareCanonicalSeal()
    local ok_c, c = pcall(lua_json_canonicalize, '{"b":1,"a":2}', {})
    if ok_c and c == '{"a":2,"b":1}' then
        self.step_canon = true
    end
end

function Elite:verifyResponseSignature(raw, sent_nonce, expected_mode)
    if raw == "" or raw == "Syndex_Invalid" or raw == "KeyAuth_Invalid" then return end
    local resp_nonce = self:jsonVal(raw, "nonce")
    local server_ts = self:jsonVal(raw, "server_ts")
    local sig = self:jsonVal(raw, "sig")
    local sig_mode = self:jsonVal(raw, "sig_mode")
    local sig_ver = self:jsonVal(raw, "sig_ver")

    if sig == "" or server_ts == "" or resp_nonce ~= sent_nonce then
        self:triggerAntiCrack("response_tamper:missing_or_mismatched_sig", "mitm")
    end
    if sig_ver ~= "5" then
        self:triggerAntiCrack("response_tamper:sig_version_downgrade", "mitm")
    end
    local srv_ts_num = tonumber(server_ts)
    if not srv_ts_num or math.abs(os.time() - srv_ts_num) > 300 then
        self:triggerAntiCrack("response_tamper:expired_server_ts", "mitm")
    end

    local sig_key
    if expected_mode == "v2" then
        if sig_mode ~= "v2" then
            self:triggerAntiCrack("response_tamper:sig_downgrade", "mitm")
        end
        sig_key = self.secret .. ":" .. sent_nonce
    else
        sig_key = "EA2:" .. self.ownerid .. ":" .. self.name .. ":" .. sent_nonce
    end

    local ok_canon, canonical_payload = pcall(lua_json_canonicalize, raw, { sig = true, ed25519_sig = true })
    if not ok_canon or not canonical_payload then
        self:triggerAntiCrack("response_tamper:invalid_json_ast", "mitm")
    end
    local expected_sig = hmac_sha256_hex(sig_key, canonical_payload)
    if not const_eq(sig, expected_sig) then
        self:triggerAntiCrack("response_tamper:invalid_fullbody_hmac_sig", "mitm")
    end
end

function Elite:postAuth(params)
    self.step_kat = false
    self.step_ac = false
    self.step_canon = false
    self:verifyShieldCoreKat()
    self:scanAntiCrack()
    self:prepareCanonicalSeal()
    local acc = 0
    if self.step_kat then acc = bxor(acc, 0x11A5C3) end
    if self.step_ac then acc = bxor(acc, 0x22B6D4) end
    if self.step_canon then acc = bxor(acc, 0x44D8F6) end
    local shield_mask = string.format("%06x", acc)

    local sent_nonce = generate_nonce()
    local ts_str = tostring(os.time())
    local expected_mode = "v1"
    params.nonce = sent_nonce
    params.ts = ts_str
    params.sig_ver = "5"
    params.sdk_ver = SDK_VERSION
    params.shield_mask = shield_mask
    local shield_key
    if self.secret ~= "" then
        expected_mode = "v2"
        params.sig_mode = "v2"
        -- Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
        params.client_proof = hmac_sha256_hex(self.secret, sent_nonce .. "|" .. ts_str .. "|" .. self.ownerid .. "|" .. self.name)
        shield_key = self.secret
    else
        params.sig_mode = "v1"
        shield_key = "EA2:" .. self.ownerid .. ":" .. self.name
    end
    params.shield_proof = hmac_sha256_hex(shield_key, sent_nonce .. "|" .. ts_str .. "|" .. SDK_VERSION .. "|" .. shield_mask .. "|" .. self.ownerid .. "|" .. self.name)
    local raw = self:postRaw(params)
    if raw ~= "" then
        self:verifyResponseSignature(raw, sent_nonce, expected_mode)
    end
    return raw
end
-- </ELITE_SHIELD_CORE>

function Elite:check_sdk_update()
    local ok, out = pcall(function()
        local cmd = string.format('curl -s -k "%s/api/sdk/manifest"', self.base_url:gsub("/$", ""))
        local p = io.popen(cmd)
        if not p then return "" end
        local res = p:read("*a") or ""
        p:close()
        return res
    end)
    return ok and out or ""
end

function Elite:checkInit()
    if not self.initialized then
        error("Call init() first")
    end
end

function Elite:parseSubscriptions(raw)
    self.user_data.subscriptions = {}
    local sub_arr = raw:match('"subscriptions"%s*:%s*%[(.-)%]')
    if sub_arr then
        for obj_str in sub_arr:gmatch("{(.-)}") do
            table.insert(self.user_data.subscriptions, {
                subscription = self:jsonVal(obj_str, "subscription"),
                expiry = self:jsonVal(obj_str, "expiry"),
                timeleft = self:jsonVal(obj_str, "timeleft")
            })
        end
    end
end

function Elite:init(name, ownerid, ver)
    if #tostring(ownerid or "") ~= 10 then
        error("Invalid OwnerID - must be 10 characters")
    end
    self.name = name
    self.ownerid = ownerid
    self.version = ver or "1.0"
    self:scanAntiCrack()

    local raw = self:postAuth({ type = "init", name = name, ownerid = ownerid, ver = self.version, hwid = self:get_hwid() })
    if raw == "Syndex_Invalid" or raw == "KeyAuth_Invalid" then
        self.response.success = false
        self.response.message = "Application not found"
        error("Application not found")
    end
    if raw == "" then return end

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
            if self:jsonVal(raw, "enabled") == "false" then self.anti_crack_enabled = false end
            self:parseSignatures(raw)
            self:scanAntiCrack()
        end
    else
        error("OwnerID mismatch or security error")
    end
end

function Elite:login(username, password)
    self:checkInit()
    self.last_username = username
    self:scanAntiCrack(username)
    local raw = self:postAuth({
        type = "login",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        pass = password,
        hwid = self:get_hwid(),
        sessionid = self.sessionid
    })
    if raw == "" then return end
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
            self:parseSubscriptions(raw)
        end
    else
        error("OwnerID mismatch or security error")
    end
end

function Elite:license(key)
    self:checkInit()
    self.last_key = key
    self:scanAntiCrack("", key)
    local raw = self:postAuth({
        type = "license",
        name = self.name,
        ownerid = self.ownerid,
        key = key,
        hwid = self:get_hwid(),
        sessionid = self.sessionid
    })
    if raw == "" then return end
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
            self:parseSubscriptions(raw)
        end
    else
        error("OwnerID mismatch or security error")
    end
end

function Elite:register(username, password, key)
    self:checkInit()
    self.last_username = username
    self.last_key = key
    self:scanAntiCrack(username, key)
    local raw = self:postAuth({
        type = "register",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        pass = password,
        key = key,
        hwid = self:get_hwid(),
        sessionid = self.sessionid
    })
    if raw == "" then return end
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
            self:parseSubscriptions(raw)
        end
    else
        error("OwnerID mismatch or security error")
    end
end

function Elite:logout()
    self:checkInit()
    self:postRaw({ type = "logout", name = self.name, ownerid = self.ownerid, sessionid = self.sessionid })
end

function Elite:check()
    self:checkInit()
    local raw = self:postAuth({
        type = "check",
        name = self.name,
        ownerid = self.ownerid,
        sessionid = self.sessionid,
        hwid = self:get_hwid(),
        username = (self.user_data.username ~= "" and self.user_data.username) or self.last_username
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success
end

function Elite:var(varid)
    self:checkInit()
    local raw = self:postAuth({
        type = "var",
        varid = varid,
        name = self.name,
        ownerid = self.ownerid,
        sessionid = self.sessionid,
        hwid = self:get_hwid()
    })
    if raw == "" then return "" end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if self.response.success then return self.response.message end
    return ""
end

function Elite:web_login()
    self:checkInit()
    self:scanAntiCrack()
    local url = self.base_url .. "/weblogin?session=" .. self.sessionid
    local is_win = package.config:sub(1, 1) == "\\"
    if is_win then
        os.execute('start "" "' .. url .. '"')
    else
        os.execute('open "' .. url .. '" || xdg-open "' .. url .. '"')
    end

    local socket = require("socket")
    local server = socket.bind("127.0.0.1", 1337)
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

            local raw = self:postAuth({
                type = "login",
                name = self.name,
                ownerid = self.ownerid,
                username = user,
                token = token,
                hwid = self:get_hwid(),
                sessionid = self.sessionid
            })
            if raw ~= "" then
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
                        self:parseSubscriptions(raw)
                    end
                else
                    error("OwnerID mismatch or security error")
                end
            end
        else
            client:close()
        end
    end
    server:close()
end

function Elite:forgot(username, email)
    self:checkInit()
    local raw = self:postAuth({
        type = "forgot",
        name = self.name,
        ownerid = self.ownerid,
        username = username,
        email = email,
        sessionid = self.sessionid
    })
    if raw == "" then return end
    local resOwner = self:jsonVal(raw, "ownerid")
    local resSuccess = self:jsonVal(raw, "success")
    if resOwner == self.ownerid or resSuccess == "false" then
        self.response.success = (resSuccess == "true")
        self.response.message = self:jsonVal(raw, "message")
    else
        error("OwnerID mismatch or security error")
    end
end

function Elite:expirydaysleft(unit, sub)
    self:checkInit()
    local sub_idx = tonumber(sub) or 1
    local subscription = self.user_data.subscriptions[sub_idx]
    if not subscription then return "0" end
    local expiry_sec = tonumber(subscription.expiry) or 0
    local diff = expiry_sec - os.time()
    if diff < 0 then return "0" end
    local t = tostring(unit or "days"):lower()
    if t == "months" then
        return tostring(math.floor(diff / (30 * 24 * 3600)))
    elseif t == "days" then
        return tostring(math.floor(diff / (24 * 3600)))
    elseif t == "hours" then
        return tostring(math.floor(diff / 3600))
    end
    return "0"
end

-- ELITE SHIELD v4.0 Developer Features
function Elite:set_user_var(var_key, var_val)
    self:checkInit()
    local raw = self:postAuth({
        type = "setvar",
        var = var_key,
        data = tostring(var_val or ""),
        username = (self.user_data.username ~= "" and self.user_data.username) or self.last_username,
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success
end

function Elite:get_user_var(var_key)
    self:checkInit()
    local raw = self:postAuth({
        type = "getuservar",
        var = var_key,
        username = (self.user_data.username ~= "" and self.user_data.username) or self.last_username,
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return "" end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if self.response.success then
        local v = self:jsonVal(raw, "response")
        return (v ~= "" and v) or self.response.message
    end
    return ""
end

function Elite:upgrade(username, key)
    self:checkInit()
    self:scanAntiCrack(username, key)
    local raw = self:postAuth({
        type = "upgrade",
        username = username,
        key = key,
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if self.response.success then self:parseSubscriptions(raw) end
    return self.response.success
end

function Elite:change_username(new_username)
    self:checkInit()
    local raw = self:postAuth({
        type = "changeusername",
        username = (self.user_data.username ~= "" and self.user_data.username) or self.last_username,
        new_username = new_username,
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if self.response.success then
        self.user_data.username = new_username
        self.last_username = new_username
    end
    return self.response.success
end

function Elite:forgot_hwid(username, new_password)
    self:checkInit()
    local raw = self:postAuth({
        type = "forgot",
        username = username,
        new_password = new_password,
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success
end

function Elite:check_update()
    self:checkInit()
    local raw = self:postAuth({
        type = "checkupdate",
        ver = self.version,
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return { update_available = false, current_version = self.version, latest_version = "", download_url = "", file_hash = "" } end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return {
        update_available = (self:jsonVal(raw, "update_available") == "true"),
        current_version = self.version,
        latest_version = self:jsonVal(raw, "latest_version"),
        download_url = self:jsonVal(raw, "download_url"),
        file_hash = self:jsonVal(raw, "file_hash")
    }
end

function Elite:log(message)
    self:checkInit()
    local raw = self:postAuth({
        type = "log",
        pcuser = (self.user_data.username ~= "" and self.user_data.username) or self.last_username,
        message = tostring(message or ""),
        hwid = self:get_hwid(),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success
end

function Elite:has_active_subscription()
    local now = os.time()
    for _, s in ipairs(self.user_data.subscriptions or {}) do
        if (tonumber(s.expiry) or 0) > now then return true end
    end
    return false
end

function Elite:download(fileid)
    self:checkInit()
    local raw = self:postAuth({
        type = "file",
        fileid = tostring(fileid or ""),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid,
        hwid = self:get_hwid(),
        format = "json"
    })
    if raw == "" then return "" end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if not self.response.success then return "" end
    local hex = self:jsonVal(raw, "contents")
    local bytes = (hex:gsub("..", function(cc) return string.char(tonumber(cc, 16) or 0) end))
    local expected_hash = self:jsonVal(raw, "file_hash"):lower()
    if expected_hash ~= "" and not const_eq(sha256_hex(bytes), expected_hash) then
        self:triggerAntiCrack("file_download_sha256_mismatch", "mitm")
    end
    return bytes
end

function Elite:webhook(webid, params, body, conttype)
    self:checkInit()
    local raw = self:postAuth({
        type = "webhook",
        webid = tostring(webid or ""),
        params = tostring(params or ""),
        body = tostring(body or ""),
        conttype = tostring(conttype or "application/json"),
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid,
        hwid = self:get_hwid()
    })
    if raw == "" then return "" end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success and self:jsonVal(raw, "response") or ""
end

function Elite:checkblacklist()
    self:checkInit()
    local raw = self:postAuth({
        type = "checkblacklist",
        hwid = self:get_hwid(),
        username = (self.user_data.username ~= "" and self.user_data.username) or self.last_username,
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    return self.response.success or (self:jsonVal(raw, "blacklisted") == "true")
end

function Elite:fetchStats()
    self:checkInit()
    local raw = self:postAuth({
        type = "fetchstats",
        sessionid = self.sessionid,
        name = self.name,
        ownerid = self.ownerid,
        hwid = self:get_hwid()
    })
    if raw == "" then return false end
    self.response.success = (self:jsonVal(raw, "success") == "true")
    self.response.message = self:jsonVal(raw, "message")
    if self.response.success then
        self.app_data.numUsers = self:jsonVal(raw, "numUsers")
        self.app_data.numOnlineUsers = self:jsonVal(raw, "numOnlineUsers")
        self.app_data.numKeys = self:jsonVal(raw, "numKeys")
        self.app_data.version = self:jsonVal(raw, "version")
    end
    return self.response.success
end

return Elite
"""
    },
    "powershell": {
        "Elite.psm1": r"""<#
.SYNOPSIS
    ELITE Auth SDK for PowerShell - ELITE SHIELD v6.0.
.DESCRIPTION
    Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
    + Anti-Modification Core Self-Attestation + Outdated SDK Gate
    + Chain-Aware TLS Cert Pinning + Host Locking + Zero-Recursion MITM Guard
    + NtQuery/Injected-DLL/Kernel-Driver/Cloud-Vars/Auto-Update/Live-Heartbeat Shield.
#>

$script:SdkVersion             = "6.0.0"
$script:ApiBase                = "https://auth.excheatsofficial.xyz"
$script:OwnerID                = "YOUR_OWNER_ID_HERE"
$script:AppName                = "YOUR_APP_NAME_HERE"
$script:AppVersion             = "1.0"
$script:ServerEd25519Pub       = "YOUR_ED25519_PUBLIC_KEY_HERE"
$script:AntiCrackAutoBlacklist = $false
$script:Terminating            = $false
$script:StepKatOk              = $false
$script:StepAcOk               = $false
$script:StepCanonOk            = $false
$script:AllowedHosts     = [System.Collections.Generic.List[string]]::new()
$script:PinnedCertHashes = [System.Collections.Generic.List[string]]::new()
$script:SecretMasked     = [byte[]]@(YOUR_APP_SECRET_XOR_BYTES)
$script:SecretKey        = [byte[]]@(YOUR_APP_SECRET_XOR_KEY)
$script:CoreMasked       = [byte[]]@(YOUR_CORE_SHA256_XOR_BYTES)
$script:CoreKey          = [byte[]]@(YOUR_CORE_SHA256_XOR_KEY)
$script:AppSecret    = ""
if ($script:SecretMasked.Length -gt 0 -and $script:SecretKey.Length -gt 0) {
    $plainBytes = New-Object byte[] $script:SecretMasked.Length
    for ($i = 0; $i -lt $plainBytes.Length; $i++) {
        $plainBytes[$i] = $script:SecretMasked[$i] -bxor $script:SecretKey[$i % $script:SecretKey.Length]
    }
    $script:AppSecret = [System.Text.Encoding]::UTF8.GetString($plainBytes).Trim()
}
$script:SessionID   = ""
$script:Initialized = $false
$script:AntiCrackEnabled = $true
$script:LastUsername = ""
$script:LastKey      = ""

$script:CrackerSignatures = [System.Collections.Generic.List[string]]@(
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
)
$script:WindowKeywords = [System.Collections.Generic.List[string]]@(
    "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
    "http debugger", "fiddler", "wireshark", "process hacker",
    "system informer", "dnspy", "ghidra", "burp suite", "scylla",
    "charles proxy", "mitmproxy", "reqable", "proxyman"
)
$script:KernelDrivers = [System.Collections.Generic.List[string]]@(
    "\\.\TitanHide", "\\.\ScyllaHide", "\\.\HyperHide", "\\.\SharpOD",
    "\\.\KProcessHacker2", "\\.\KProcessHacker3", "\\.\DBKProcList64",
    "\\.\CEDRIVER73", "\\.\HttpDebuggerDrv", "\\.\PROCMON24"
)
$script:InjectedModules = [System.Collections.Generic.List[string]]@(
    "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
    "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
    "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
    "api_log", "dir_watch", "snxhk", "vmcheck"
)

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

# Native Win32 Anti-Debug & Kernel Driver Bridge
if (-not ("EliteShieldNative" -as [type])) {
    try {
        $nativeSrc = @'
using System;
using System.Runtime.InteropServices;
public static class EliteShieldNative {
    [DllImport("kernel32.dll")] public static extern bool IsDebuggerPresent();
    [DllImport("kernel32.dll")] public static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll")] public static extern bool CheckRemoteDebuggerPresent(IntPtr hProcess, ref bool isDebuggerPresent);
    [DllImport("ntdll.dll")] public static extern int NtQueryInformationProcess(IntPtr processHandle, int processInformationClass, ref IntPtr processInformation, int processInformationLength, out int returnLength);
    [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
    public static extern IntPtr CreateFile(string lpFileName, uint dwDesiredAccess, uint dwShareMode, IntPtr lpSecurityAttributes, uint dwCreationDisposition, uint dwFlagsAndAttributes, IntPtr hTemplateFile);
    [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr hObject);
}
'@
        Add-Type -TypeDefinition $nativeSrc -ErrorAction SilentlyContinue
    } catch {}
}

# Pure-.NET Asymmetric RFC 8032 Ed25519 Verifier (C# 5.0 compatible for PS 5.1 & PS 7+)
if (-not ("EliteEd25519Verifier" -as [type])) {
    try {
        $edSrc = @'
using System;
using System.Collections.Generic;
using System.Numerics;
using System.Security.Cryptography;
using System.Text;

public static class EliteEd25519Verifier {
    private static readonly BigInteger P = BigInteger.Pow(2, 255) - 19;
    private static readonly BigInteger L = BigInteger.Pow(2, 252) + BigInteger.Parse("27742317777372353535851937790883648493");
    private static readonly BigInteger D = Mod(new BigInteger(-121665) * ModInv(new BigInteger(121666), P), P);
    private static readonly BigInteger I = BigInteger.ModPow(new BigInteger(2), (P - 1) / 4, P);
    private static readonly BigInteger BY = Mod(new BigInteger(4) * ModInv(new BigInteger(5), P), P);
    private static readonly BigInteger BX = RecoverX(BY, false);
    private static readonly BigInteger[] BPT = new BigInteger[] { BX, BY, BigInteger.One, Mod(BX * BY, P) };

    private static BigInteger Mod(BigInteger a, BigInteger m) {
        BigInteger r = a % m;
        return r < 0 ? r + m : r;
    }
    private static BigInteger ModInv(BigInteger a, BigInteger m) {
        return BigInteger.ModPow(Mod(a, m), m - 2, m);
    }
    private static BigInteger FromLeBytes(byte[] b, int off, int len) {
        byte[] tmp = new byte[len + 1];
        Array.Copy(b, off, tmp, 0, len);
        return new BigInteger(tmp);
    }
    private static byte[] FromHex(string hex) {
        if (string.IsNullOrEmpty(hex) || (hex.Length % 2) != 0) return null;
        byte[] outb = new byte[hex.Length / 2];
        for (int i = 0; i < outb.Length; i++) {
            outb[i] = Convert.ToByte(hex.Substring(i * 2, 2), 16);
        }
        return outb;
    }
    private static BigInteger RecoverX(BigInteger y, bool sign) {
        if (y >= P) return new BigInteger(-1);
        BigInteger x2 = Mod((y * y - 1) * ModInv(Mod(D * y * y + 1, P), P), P);
        if (x2.IsZero) return sign ? new BigInteger(-1) : BigInteger.Zero;
        BigInteger x = BigInteger.ModPow(x2, (P + 3) / 8, P);
        if (Mod(x * x - x2, P) != 0) x = Mod(x * I, P);
        if (Mod(x * x - x2, P) != 0) return new BigInteger(-1);
        if ((x.IsEven ? false : true) != sign) x = P - x;
        return x;
    }
    private static BigInteger[] DecodePoint(byte[] enc) {
        if (enc == null || enc.Length != 32) return null;
        byte[] copy = new byte[32];
        Array.Copy(enc, copy, 32);
        bool sign = (copy[31] & 0x80) != 0;
        copy[31] &= 0x7F;
        BigInteger y = FromLeBytes(copy, 0, 32);
        BigInteger x = RecoverX(y, sign);
        if (x < 0) return null;
        return new BigInteger[] { x, y, BigInteger.One, Mod(x * y, P) };
    }
    private static BigInteger[] PtAdd(BigInteger[] p1, BigInteger[] p2) {
        BigInteger A = Mod((p1[1] - p1[0]) * (p2[1] - p2[0]), P);
        BigInteger B = Mod((p1[1] + p1[0]) * (p2[1] + p2[0]), P);
        BigInteger C = Mod(2 * p1[3] * p2[3] * D, P);
        BigInteger DD = Mod(2 * p1[2] * p2[2], P);
        BigInteger E = Mod(B - A, P);
        BigInteger F = Mod(DD - C, P);
        BigInteger G = Mod(DD + C, P);
        BigInteger H = Mod(B + A, P);
        return new BigInteger[] { Mod(E * F, P), Mod(G * H, P), Mod(F * G, P), Mod(E * H, P) };
    }
    private static BigInteger[] ScalarMult(BigInteger[] pt, BigInteger e) {
        BigInteger[] q = new BigInteger[] { BigInteger.Zero, BigInteger.One, BigInteger.One, BigInteger.Zero };
        BigInteger[] a = pt;
        while (e > 0) {
            if (!e.IsEven) q = PtAdd(q, a);
            a = PtAdd(a, a);
            e >>= 1;
        }
        return q;
    }
    private static bool PtEqual(BigInteger[] p1, BigInteger[] p2) {
        return Mod(p1[0] * p2[2] - p2[0] * p1[2], P).IsZero && Mod(p1[1] * p2[2] - p2[1] * p1[2], P).IsZero;
    }
    public static bool VerifyHex(string sigHex, string msg, string pubHex) {
        try {
            if (string.IsNullOrEmpty(sigHex) || sigHex.Length != 128) return false;
            if (string.IsNullOrEmpty(pubHex) || pubHex.Length != 64) return false;
            byte[] sig = FromHex(sigHex);
            byte[] pub = FromHex(pubHex);
            if (sig == null || pub == null) return false;
            byte[] rBytes = new byte[32];
            Array.Copy(sig, 0, rBytes, 0, 32);
            BigInteger s = FromLeBytes(sig, 32, 32);
            if (s < 0 || s >= L) return false;
            BigInteger[] A = DecodePoint(pub);
            BigInteger[] R = DecodePoint(rBytes);
            if (A == null || R == null) return false;
            byte[] mBytes = Encoding.UTF8.GetBytes(msg ?? "");
            byte[] hIn = new byte[64 + mBytes.Length];
            Array.Copy(rBytes, 0, hIn, 0, 32);
            Array.Copy(pub, 0, hIn, 32, 32);
            Array.Copy(mBytes, 0, hIn, 64, mBytes.Length);
            byte[] hBytes;
            using (SHA512 sha = SHA512.Create()) { hBytes = sha.ComputeHash(hIn); }
            BigInteger k = Mod(FromLeBytes(hBytes, 0, 64), L);
            BigInteger[] lhs = ScalarMult(BPT, s);
            BigInteger[] rhs = PtAdd(R, ScalarMult(A, k));
            return PtEqual(lhs, rhs);
        } catch {
            return false;
        }
    }
    private sealed class RawNum { public string R; public RawNum(string r) { R = r; } }
    private static void SkipWs(string s, ref int p) { while (p < s.Length && (s[p] == ' ' || s[p] == '\t' || s[p] == '\r' || s[p] == '\n')) p++; }
    private static string ParseStr(string s, ref int p) {
        if (p >= s.Length || s[p] != '"') throw new FormatException();
        p++;
        StringBuilder sb = new StringBuilder();
        while (p < s.Length) {
            char c = s[p++];
            if (c == '"') return sb.ToString();
            if (c == '\\') {
                char e = s[p++];
                if (e == '"') sb.Append('"');
                else if (e == '\\') sb.Append('\\');
                else if (e == '/') sb.Append('/');
                else if (e == 'b') sb.Append('\b');
                else if (e == 'f') sb.Append('\f');
                else if (e == 'n') sb.Append('\n');
                else if (e == 'r') sb.Append('\r');
                else if (e == 't') sb.Append('\t');
                else if (e == 'u') { int cp = Convert.ToInt32(s.Substring(p, 4), 16); p += 4; sb.Append((char)cp); }
                else throw new FormatException();
            } else sb.Append(c);
        }
        throw new FormatException();
    }
    private static object ParseVal(string s, ref int p) {
        SkipWs(s, ref p);
        char c = s[p];
        if (c == '{') {
            p++;
            SortedDictionary<string, object> m = new SortedDictionary<string, object>(StringComparer.Ordinal);
            SkipWs(s, ref p);
            if (p < s.Length && s[p] == '}') { p++; return m; }
            while (true) {
                SkipWs(s, ref p);
                string k = ParseStr(s, ref p);
                SkipWs(s, ref p);
                if (s[p++] != ':') throw new FormatException();
                m[k] = ParseVal(s, ref p);
                SkipWs(s, ref p);
                if (s[p] == ',') { p++; continue; }
                if (s[p] == '}') { p++; return m; }
                throw new FormatException();
            }
        }
        if (c == '[') {
            p++;
            List<object> arr = new List<object>();
            SkipWs(s, ref p);
            if (p < s.Length && s[p] == ']') { p++; return arr; }
            while (true) {
                arr.Add(ParseVal(s, ref p));
                SkipWs(s, ref p);
                if (s[p] == ',') { p++; continue; }
                if (s[p] == ']') { p++; return arr; }
                throw new FormatException();
            }
        }
        if (c == '"') return ParseStr(s, ref p);
        if (c == 't' && p + 4 <= s.Length && s.Substring(p, 4) == "true") { p += 4; return true; }
        if (c == 'f' && p + 5 <= s.Length && s.Substring(p, 5) == "false") { p += 5; return false; }
        if (c == 'n' && p + 4 <= s.Length && s.Substring(p, 4) == "null") { p += 4; return null; }
        int st = p;
        if (s[p] == '-') p++;
        while (p < s.Length && ((s[p] >= '0' && s[p] <= '9') || s[p] == '.' || s[p] == 'e' || s[p] == 'E' || s[p] == '+' || s[p] == '-')) p++;
        return new RawNum(s.Substring(st, p - st));
    }
    private static void EscStr(string s, StringBuilder sb) {
        sb.Append('"');
        for (int i = 0; i < s.Length; i++) {
            char c = s[i];
            if (c == '"') sb.Append("\\\"");
            else if (c == '\\') sb.Append("\\\\");
            else if (c == '\b') sb.Append("\\b");
            else if (c == '\f') sb.Append("\\f");
            else if (c == '\n') sb.Append("\\n");
            else if (c == '\r') sb.Append("\\r");
            else if (c == '\t') sb.Append("\\t");
            else if (c < 0x20 || c > 0x7E) sb.AppendFormat("\\u{0:x4}", (int)c);
            else sb.Append(c);
        }
        sb.Append('"');
    }
    private static void WriteCan(object v, StringBuilder sb, bool isTop) {
        if (v == null) { sb.Append("null"); return; }
        if (v is bool) { sb.Append(((bool)v) ? "true" : "false"); return; }
        if (v is RawNum) { sb.Append(((RawNum)v).R); return; }
        if (v is string) { EscStr((string)v, sb); return; }
        List<object> l = v as List<object>;
        if (l != null) {
            sb.Append('[');
            for (int i = 0; i < l.Count; i++) { if (i > 0) sb.Append(','); WriteCan(l[i], sb, false); }
            sb.Append(']');
            return;
        }
        SortedDictionary<string, object> m = v as SortedDictionary<string, object>;
        if (m != null) {
            sb.Append('{');
            bool first = true;
            foreach (KeyValuePair<string, object> kv in m) {
                if (isTop && (kv.Key == "sig" || kv.Key == "ed25519_sig")) continue;
                if (!first) sb.Append(',');
                first = false;
                EscStr(kv.Key, sb);
                sb.Append(':');
                WriteCan(kv.Value, sb, false);
            }
            sb.Append('}');
        }
    }
    public static string CanonicalizeExcluding(string raw) {
        int p = 0;
        object root = ParseVal(raw, ref p);
        StringBuilder sb = new StringBuilder(raw.Length);
        WriteCan(root, sb, true);
        return sb.ToString();
    }
}
'@
        Add-Type -TypeDefinition $edSrc -ReferencedAssemblies System.Numerics -ErrorAction SilentlyContinue
    } catch {}
}

function Test-EliteEd25519Hex {
    param([string]$SignatureHex, [string]$Message, [string]$PublicKeyHex)
    if (-not ("EliteEd25519Verifier" -as [type])) { return $false }
    return [EliteEd25519Verifier]::VerifyHex($SignatureHex, $Message, $PublicKeyHex)
}

function Get-EliteNonce {
    $bytes = New-Object byte[] 16
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    return ([System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant())
}

function Get-EliteHmacSha256Hex {
    param([string]$Key, [string]$Message)
    $hmac = New-Object System.Security.Cryptography.HMACSHA256(,[System.Text.Encoding]::UTF8.GetBytes($Key))
    try {
        $hash = $hmac.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($Message))
        return ([System.BitConverter]::ToString($hash).Replace("-", "").ToLowerInvariant())
    } finally {
        $hmac.Dispose()
    }
}

function Test-EliteConstantTimeEqual {
    param([string]$A, [string]$B)
    if ($null -eq $A -or $null -eq $B -or $A.Length -ne $B.Length) { return $false }
    $diff = 0
    for ($i = 0; $i -lt $A.Length; $i++) {
        $diff = $diff -bor ([int][char]$A[$i] -bxor [int][char]$B[$i])
    }
    return ($diff -eq 0)
}

function Get-HWID {
    $parts = @()
    try {
        $mg = (Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Cryptography" -Name "MachineGuid" -ErrorAction Stop).MachineGuid
        if ($mg) { $parts += $mg }
    } catch {}
    try {
        $uuid = (Get-CimInstance -ClassName Win32_ComputerSystemProduct -ErrorAction Stop).UUID
        if ($uuid) { $parts += $uuid }
    } catch {}
    try {
        $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
        if ($sid) { $parts += $sid }
    } catch {}
    if ($parts.Count -eq 0) { $parts += [System.Environment]::MachineName }
    $raw = ($parts -join "|")
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $h = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($raw))
        return ([System.BitConverter]::ToString($h).Replace("-", "").Substring(0, 32).ToUpperInvariant())
    } finally {
        $sha.Dispose()
    }
}

function Invoke-EliteRawPost {
    param([hashtable]$Body)
    if ($script:AllowedHosts.Count -gt 0) {
        $targetHost = ([uri]$script:ApiBase).Host.ToLowerInvariant()
        if (-not $script:AllowedHosts.Contains($targetHost)) {
            Invoke-EliteTriggerAntiCrack -DetectedTool ("host_lock_violation:" + $targetHost) -DetectionType "mitm"
        }
    }
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12
    $pinsCopy = @($script:PinnedCertHashes)
    [System.Net.ServicePointManager]::ServerCertificateValidationCallback = {
        param($senderObj, $cert, $chain, $sslErrors)
        if ($sslErrors -ne [System.Net.Security.SslPolicyErrors]::None -or $null -eq $cert) { return $false }
        $issuer = ($cert.Issuer + " " + $cert.Subject).ToLowerInvariant()
        foreach ($m in @("fiddler", "charles", "burp", "portswigger", "http debugger", "mitmproxy", "proxyman", "reqable", "do_not_trust")) {
            if ($issuer.Contains($m)) {
                [System.Environment]::Exit(1)
                return $false
            }
        }
        if ($pinsCopy.Count -gt 0) {
            $sha = [System.Security.Cryptography.SHA256]::Create()
            try {
                $matched = $false
                $leafHash = ([System.BitConverter]::ToString($sha.ComputeHash($cert.GetRawCertData())).Replace("-", "").ToLowerInvariant())
                if ($pinsCopy -contains $leafHash) { $matched = $true }
                if (-not $matched -and $null -ne $chain) {
                    foreach ($el in $chain.ChainElements) {
                        $h = ([System.BitConverter]::ToString($sha.ComputeHash($el.Certificate.GetRawCertData())).Replace("-", "").ToLowerInvariant())
                        if ($pinsCopy -contains $h) { $matched = $true; break }
                    }
                }
                if (-not $matched) { return $false }
            } finally {
                $sha.Dispose()
            }
        }
        return $true
    }
    $encoded = ($Body.GetEnumerator() | ForEach-Object {
        [uri]::EscapeDataString([string]$_.Key) + "=" + [uri]::EscapeDataString([string]$_.Value)
    }) -join "&"
    $wc = New-Object System.Net.WebClient
    try {
        # Completely bypass Windows/Fiddler/HTTP Debugger/Burp system proxies
        $wc.Proxy = $null
        $wc.Encoding = [System.Text.Encoding]::UTF8
        $wc.Headers.Add("Content-Type", "application/x-www-form-urlencoded")
        $url = $script:ApiBase.TrimEnd("/") + "/"
        return $wc.UploadString($url, "POST", $encoded)
    } catch {
        return $null
    } finally {
        $wc.Dispose()
    }
}

function Invoke-EliteTriggerAntiCrack {
    param([string]$DetectedTool, [string]$DetectionType = "process", [string]$Username = "", [string]$Key = "")
    if ($script:Terminating) { [System.Environment]::Exit(1) }
    $script:Terminating = $true
    if ($DetectionType -ne "mitm" -and $script:AntiCrackAutoBlacklist) {
        try {
            $u = if ($Username) { $Username } elseif ($script:LastUsername) { $script:LastUsername } else { $script:UserData.Username }
            $k = if ($Key) { $Key } else { $script:LastKey }
            $null = Invoke-EliteRawPost -Body @{
                type           = "anticrack"
                name           = $script:AppName
                ownerid        = $script:OwnerID
                sessionid      = $script:SessionID
                hwid           = (Get-HWID)
                username       = $u
                key            = $k
                detected_tool  = $DetectedTool
                detection_type = $DetectionType
            }
        } catch {}
    }
    Write-Error "[ELITE SHIELD v5.0] Security violation detected ($($DetectionType): $DetectedTool). Terminating."
    [System.Environment]::Exit(1)
}

# <ELITE_SHIELD_CORE>
function Test-EliteAntiCrack {
    param([string]$Username = "", [string]$Key = "")
    if (-not $script:AntiCrackEnabled) { $script:StepAcOk = $true; return }
    # 1. Managed + Native + Remote Debugger Checks
    if ([System.Diagnostics.Debugger]::IsAttached) {
        Invoke-EliteTriggerAntiCrack -DetectedTool "ManagedDebugger" -DetectionType "debugger" -Username $Username -Key $Key
    }
    if ("EliteShieldNative" -as [type]) {
        try {
            $remoteDbg = $false
            [void][EliteShieldNative]::CheckRemoteDebuggerPresent([EliteShieldNative]::GetCurrentProcess(), [ref]$remoteDbg)
            if ([EliteShieldNative]::IsDebuggerPresent() -or $remoteDbg) {
                Invoke-EliteTriggerAntiCrack -DetectedTool "IsDebuggerPresent" -DetectionType "debugger" -Username $Username -Key $Key
            }
            $dbgPort = [IntPtr]::Zero
            $retLen = 0
            if ([EliteShieldNative]::NtQueryInformationProcess([EliteShieldNative]::GetCurrentProcess(), 0x7, [ref]$dbgPort, [IntPtr]::Size, [ref]$retLen) -eq 0 -and $dbgPort -ne [IntPtr]::Zero) {
                Invoke-EliteTriggerAntiCrack -DetectedTool "NtQuery_ProcessDebugPort" -DetectionType "debugger" -Username $Username -Key $Key
            }
            $invalid = [IntPtr]::new(-1)
            foreach ($drv in $script:KernelDrivers) {
                $h = [EliteShieldNative]::CreateFile($drv, [uint32]0x80000000, [uint32]3, [IntPtr]::Zero, [uint32]3, [uint32]0, [IntPtr]::Zero)
                if ($h -ne [IntPtr]::Zero -and $h -ne $invalid) {
                    [void][EliteShieldNative]::CloseHandle($h)
                    Invoke-EliteTriggerAntiCrack -DetectedTool ("kernel_driver:" + $drv) -DetectionType "driver" -Username $Username -Key $Key
                }
            }
        } catch {}
    }

    # 1b. Injected Cracker / Sandboxie DLL Scanner inside current process
    try {
        foreach ($mod in (Get-Process -Id $PID -ErrorAction SilentlyContinue).Modules) {
            $mname = ($mod.ModuleName + "").ToLowerInvariant()
            foreach ($badMod in $script:InjectedModules) {
                if ($badMod -and $mname.Contains($badMod.ToLowerInvariant())) {
                    Invoke-EliteTriggerAntiCrack -DetectedTool ("injected_dll:" + $mod.ModuleName) -DetectionType "injection" -Username $Username -Key $Key
                }
            }
        }
    } catch {}

    # 2. Windows Hosts File Tamper Check
    try {
        $hostsPath = Join-Path $env:SystemRoot "System32\drivers\etc\hosts"
        $authHost = ([uri]$script:ApiBase).Host.ToLowerInvariant()
        if ($authHost -and (Test-Path $hostsPath)) {
            foreach ($line in Get-Content -Path $hostsPath -ErrorAction SilentlyContinue) {
                $clean = ($line -split "#", 2)[0].Trim().ToLowerInvariant()
                if ($clean.Contains($authHost)) {
                    Invoke-EliteTriggerAntiCrack -DetectedTool ("hosts_tamper:" + $authHost) -DetectionType "hosts" -Username $Username -Key $Key
                }
            }
        }
    } catch {}

    # 3. Running Process & Window Title Scan
    try {
        foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
            $pname = ($p.ProcessName + "").ToLowerInvariant()
            foreach ($sigRaw in $script:CrackerSignatures) {
                $sig = ($sigRaw + "").Trim().ToLowerInvariant().Replace(".exe", "")
                if (-not $sig) { continue }
                if (($sig.Length -lt 3 -and $pname -eq $sig) -or ($sig.Length -ge 3 -and ($pname -eq $sig -or $pname.Contains($sig)))) {
                    Invoke-EliteTriggerAntiCrack -DetectedTool $p.ProcessName -DetectionType "process" -Username $Username -Key $Key
                }
            }
            $title = ($p.MainWindowTitle + "").ToLowerInvariant()
            if ($title) {
                foreach ($kw in $script:WindowKeywords) {
                    if ($kw -and $title.Contains($kw.ToLowerInvariant())) {
                        Invoke-EliteTriggerAntiCrack -DetectedTool $p.MainWindowTitle -DetectionType "window" -Username $Username -Key $Key
                    }
                }
            }
        }
    } catch {}
    $script:StepAcOk = $true
}

function Test-EliteShieldSourceSeal {
    if ($null -eq $script:CoreMasked -or $script:CoreMasked.Length -ne 64 -or $null -eq $script:CoreKey -or $script:CoreKey.Length -eq 0) {
        return $true
    }
    $plainBytes = New-Object byte[] $script:CoreMasked.Length
    for ($i = 0; $i -lt $plainBytes.Length; $i++) {
        $plainBytes[$i] = $script:CoreMasked[$i] -bxor $script:CoreKey[$i % $script:CoreKey.Length]
    }
    $expectedDigest = [System.Text.Encoding]::UTF8.GetString($plainBytes)
    $selfPath = $PSCommandPath
    if ([string]::IsNullOrEmpty($selfPath) -or -not (Test-Path -LiteralPath $selfPath)) { return $true }
    $src = [System.IO.File]::ReadAllText($selfPath, [System.Text.Encoding]::UTF8)
    $sTag = "# <ELITE_SHIELD_CORE>"
    $eTag = "# </ELITE_SHIELD_CORE>"
    $sIdx = $src.IndexOf($sTag)
    $eIdx = $src.IndexOf($eTag)
    if ($sIdx -lt 0 -or $eIdx -le $sIdx) {
        Write-Error "[ELITE SHIELD CORRUPT] Security core markers stripped. Aborting."
        [System.Environment]::Exit(1)
    }
    $inner = $src.Substring($sIdx + $sTag.Length, $eIdx - ($sIdx + $sTag.Length))
    $normLines = New-Object System.Collections.Generic.List[string]
    foreach ($ln in ($inner -split "`r?`n")) {
        $st = $ln.Trim()
        if ($st.Length -gt 0) { [void]$normLines.Add($st) }
    }
    $norm = [string]::Join("`n", $normLines.ToArray())
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try {
        $hashBytes = $sha.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($norm))
        $actualDigest = ([BitConverter]::ToString($hashBytes)).Replace("-", "").ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
    if (-not (Test-EliteConstantTimeEqual -A $actualDigest -B $expectedDigest)) {
        Write-Error "[ELITE SHIELD CORRUPT] Security core code was modified or tampered. Aborting."
        [System.Environment]::Exit(1)
    }
    return $true
}

function Test-EliteShieldCoreKat {
    $katPk  = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    $katSig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    if (-not (Test-EliteEd25519Hex -SignatureHex $katSig -Message "" -PublicKeyHex $katPk) -or -not (Test-EliteShieldSourceSeal)) {
        Write-Error "[ELITE SHIELD CORRUPT] Cryptographic KAT verification failed."
        [System.Environment]::Exit(1)
    }
    $script:StepKatOk = $true
}

function Test-EliteCanonicalSeal {
    try {
        $chk = [EliteEd25519Verifier]::CanonicalizeExcluding('{"b":1,"a":2}')
        if ($chk -eq '{"a":2,"b":1}') { $script:StepCanonOk = $true }
    } catch {}
}

function Invoke-EliteRequest {
    param([hashtable]$Body)
    if ($script:OwnerID.Length -ne 10) {
        Write-Error "[ELITE SHIELD] Invalid OwnerID - must be exactly 10 characters."
        return $null
    }
    $script:StepKatOk = $false
    $script:StepAcOk = $false
    $script:StepCanonOk = $false
    Test-EliteShieldCoreKat
    Test-EliteAntiCrack
    Test-EliteCanonicalSeal
    $acc = 0
    if ($script:StepKatOk) { $acc = $acc -bxor 0x11A5C3 }
    if ($script:StepAcOk) { $acc = $acc -bxor 0x22B6D4 }
    if ($script:StepCanonOk) { $acc = $acc -bxor 0x44D8F6 }
    $shieldMask = ("{0:x6}" -f $acc)

    $sentNonce = Get-EliteNonce
    $tsStr = [string][DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $expectedMode = "v1"
    $payload = @{}
    foreach ($k in $Body.Keys) { $payload[$k] = $Body[$k] }
    $payload["nonce"] = $sentNonce
    $payload["ts"] = $tsStr
    $payload["sig_ver"] = "5"
    $payload["sdk_ver"] = $script:SdkVersion
    $payload["shield_mask"] = $shieldMask
    if ($script:AppSecret) {
        $expectedMode = "v2"
        $payload["sig_mode"] = "v2"
        # Zero-Plaintext-Secret Proof: secret NEVER crosses the wire in plaintext
        $payload["client_proof"] = Get-EliteHmacSha256Hex -Key $script:AppSecret -Message "$sentNonce|$tsStr|$($script:OwnerID)|$($script:AppName)"
        $shieldKey = $script:AppSecret
    } else {
        $payload["sig_mode"] = "v1"
        $shieldKey = "EA2:$($script:OwnerID):$($script:AppName)"
    }
    $payload["shield_proof"] = Get-EliteHmacSha256Hex -Key $shieldKey -Message "$sentNonce|$tsStr|$($script:SdkVersion)|$shieldMask|$($script:OwnerID)|$($script:AppName)"

    $raw = Invoke-EliteRawPost -Body $payload
    if ([string]::IsNullOrEmpty($raw)) { return $null }
    if ($raw -eq "Syndex_Invalid" -or $raw -eq "KeyAuth_Invalid") { return "KeyAuth_Invalid" }

    try { $resp = $raw | ConvertFrom-Json } catch { return $null }

    # Full-Body Canonical JSON Dual Verification (ELITE SHIELD v6.0)
    $respNonce = [string]$resp.nonce
    $serverTs  = [string]$resp.server_ts
    $sig       = [string]$resp.sig
    $sigMode   = [string]$resp.sig_mode
    $sigVer    = [string]$resp.sig_ver
    if (-not $sig -or -not $serverTs -or $respNonce -ne $sentNonce) {
        Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:missing_or_mismatched_sig" -DetectionType "mitm"
    }
    if ($sigVer -ne "5") {
        Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:sig_version_downgrade" -DetectionType "mitm"
    }
    $srvTsNum = 0L
    $nowTs = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    if (-not [long]::TryParse($serverTs, [ref]$srvTsNum) -or [Math]::Abs($nowTs - $srvTsNum) -gt 300) {
        Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:expired_server_ts" -DetectionType "mitm"
    }
    if ($expectedMode -eq "v2") {
        if ($sigMode -ne "v2") {
            Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:sig_downgrade" -DetectionType "mitm"
        }
        $sigKey = "$($script:AppSecret):$sentNonce"
    } else {
        $sigKey = "EA2:$($script:OwnerID):$($script:AppName):$sentNonce"
    }
    $canonicalPayload = ""
    try {
        $canonicalPayload = [EliteEd25519Verifier]::CanonicalizeExcluding($raw)
    } catch {
        Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:invalid_json_ast" -DetectionType "mitm"
    }
    $expectedSig = Get-EliteHmacSha256Hex -Key $sigKey -Message $canonicalPayload
    if (-not (Test-EliteConstantTimeEqual -A $sig -B $expectedSig)) {
        Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:invalid_fullbody_hmac_sig" -DetectionType "mitm"
    }
    if ($script:ServerEd25519Pub -and $script:ServerEd25519Pub.Length -eq 64) {
        $edSig = [string]$resp.ed25519_sig
        if (-not $edSig -or $edSig.Length -ne 128 -or -not (Test-EliteEd25519Hex -SignatureHex $edSig -Message $canonicalPayload -PublicKeyHex $script:ServerEd25519Pub)) {
            Invoke-EliteTriggerAntiCrack -DetectedTool "response_tamper:invalid_fullbody_ed25519_sig" -DetectionType "mitm"
        }
    }
    if ($resp.update_required -eq $true) {
        Write-Warning ("[ELITE SHIELD v" + $script:SdkVersion + "] SDK Update Required: " + [string]$resp.message)
    }
    return $resp
}
# </ELITE_SHIELD_CORE>

function Get-EliteSdkManifest {
    try {
        $u = $script:ApiBase.TrimEnd('/') + "/api/sdk/manifest"
        return Invoke-RestMethod -Uri $u -Method Get -TimeoutSec 8
    } catch { return $null }
}

function Initialize-Elite {
    [CmdletBinding()]
    param()
    Test-EliteAntiCrack
    if ($script:OwnerID.Length -ne 10) {
        Write-Error "[ELITE SHIELD] Invalid OwnerID."
        return $false
    }
    $resp = Invoke-EliteRequest -Body @{
        type    = "init"
        ver     = $script:AppVersion
        name    = $script:AppName
        ownerid = $script:OwnerID
        hwid    = (Get-HWID)
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        Write-Error "[ELITE SHIELD] Init failed - server unreachable or application not found."
        return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if (-not $script:Response.Success) {
        Write-Error "[ELITE SHIELD] Init failed: $($script:Response.Message)"
        return $false
    }
    $script:SessionID = [string]$resp.sessionid
    $script:AppData.NumUsers       = [string]$resp.appinfo.numUsers
    $script:AppData.NumOnlineUsers = [string]$resp.appinfo.numOnlineUsers
    $script:AppData.NumKeys        = [string]$resp.appinfo.numKeys
    $script:AppData.Version        = [string]$resp.appinfo.version
    if ($resp.appinfo -and $resp.appinfo.antiCrack) {
        $ac = $resp.appinfo.antiCrack
        $script:AntiCrackEnabled = [bool]$ac.enabled
        foreach ($s in $ac.signatures) { if ($s -and -not $script:CrackerSignatures.Contains($s)) { $script:CrackerSignatures.Add($s) } }
        foreach ($w in $ac.windowKeywords) { if ($w -and -not $script:WindowKeywords.Contains($w)) { $script:WindowKeywords.Add($w) } }
        foreach ($d in $ac.kernelDrivers) { if ($d -and -not $script:KernelDrivers.Contains($d)) { $script:KernelDrivers.Add($d) } }
        foreach ($m in $ac.injectedModules) { if ($m -and -not $script:InjectedModules.Contains($m)) { $script:InjectedModules.Add($m) } }
    }
    $script:Initialized = $true
    Test-EliteAntiCrack
    return $true
}

function Invoke-EliteLogin {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Password
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $script:LastUsername = $Username
    Test-EliteAntiCrack -Username $Username
    $resp = Invoke-EliteRequest -Body @{
        type      = "login"
        username  = $Username
        pass      = $Password
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        $script:Response.Success = $false; $script:Response.Message = "Invalid server response."; return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info) {
        $script:UserData.Username      = [string]$resp.info.username
        $script:UserData.IP            = [string]$resp.info.ip
        $script:UserData.HWID          = [string]$resp.info.hwid
        $script:UserData.CreateDate    = [string]$resp.info.createdate
        $script:UserData.LastLogin     = [string]$resp.info.lastlogin
        $script:UserData.Subscriptions = @($resp.info.subscriptions)
    }
    return $script:Response.Success
}

function Invoke-EliteLicense {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$LicenseKey)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $script:LastKey = $LicenseKey
    Test-EliteAntiCrack -Key $LicenseKey
    $resp = Invoke-EliteRequest -Body @{
        type      = "license"
        key       = $LicenseKey
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        $script:Response.Success = $false; $script:Response.Message = "Invalid server response."; return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info) {
        $script:UserData.Username      = [string]$resp.info.username
        $script:UserData.IP            = [string]$resp.info.ip
        $script:UserData.HWID          = [string]$resp.info.hwid
        $script:UserData.CreateDate    = [string]$resp.info.createdate
        $script:UserData.LastLogin     = [string]$resp.info.lastlogin
        $script:UserData.Subscriptions = @($resp.info.subscriptions)
    }
    return $script:Response.Success
}

function Invoke-EliteRegister {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Password,
        [Parameter(Mandatory)][string]$LicenseKey,
        [string]$Email = ""
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $script:LastUsername = $Username
    $script:LastKey = $LicenseKey
    Test-EliteAntiCrack -Username $Username -Key $LicenseKey
    $resp = Invoke-EliteRequest -Body @{
        type      = "register"
        username  = $Username
        pass      = $Password
        key       = $LicenseKey
        email     = $Email
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        $script:Response.Success = $false; $script:Response.Message = "Invalid server response."; return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info) {
        $script:UserData.Username      = [string]$resp.info.username
        $script:UserData.IP            = [string]$resp.info.ip
        $script:UserData.HWID          = [string]$resp.info.hwid
        $script:UserData.CreateDate    = [string]$resp.info.createdate
        $script:UserData.LastLogin     = [string]$resp.info.lastlogin
        $script:UserData.Subscriptions = @($resp.info.subscriptions)
    }
    return $script:Response.Success
}

function Invoke-EliteLogout {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { return }
    $null = Invoke-EliteRawPost -Body @{
        type      = "logout"
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
}

function Invoke-EliteWebLogin {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    Test-EliteAntiCrack
    $listener = [System.Net.HttpListener]::new()
    $listener.Prefixes.Add("http://localhost:1337/handshake/")
    $listener.Start()
    Start-Process ($script:ApiBase.TrimEnd("/") + "/weblogin?session=" + $script:SessionID)
    $ctx = $listener.GetContext()
    $query = $ctx.Request.QueryString
    $user = $query["user"]
    $token = $query["token"]
    $bytes = [System.Text.Encoding]::UTF8.GetBytes("<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>")
    $ctx.Response.ContentType = "text/html"
    $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
    $ctx.Response.Close()
    $listener.Stop()
    if (-not $token) {
        $script:Response.Success = $false; $script:Response.Message = "No token in OAuth callback."; return $false
    }
    $resp = Invoke-EliteRequest -Body @{
        type      = "login"
        username  = $user
        token     = $token
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        $script:Response.Success = $false; $script:Response.Message = "Invalid server response."; return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info) {
        $script:UserData.Username      = [string]$resp.info.username
        $script:UserData.IP            = [string]$resp.info.ip
        $script:UserData.HWID          = [string]$resp.info.hwid
        $script:UserData.CreateDate    = [string]$resp.info.createdate
        $script:UserData.LastLogin     = [string]$resp.info.lastlogin
        $script:UserData.Subscriptions = @($resp.info.subscriptions)
    }
    return $script:Response.Success
}

function Invoke-EliteForgot {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$Email
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $resp = Invoke-EliteRequest -Body @{
        type      = "forgot"
        username  = $Username
        email     = $Email
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") {
        $script:Response.Success = $false; $script:Response.Message = "Invalid server response."; return $false
    }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return $script:Response.Success
}

function Get-ExpiryDaysLeft {
    [CmdletBinding()]
    param(
        [string]$SubName  = "default",
        [int]   $SubIndex = 1
    )
    if ($script:UserData.Subscriptions.Count -eq 0) { return 0 }
    $sub = $script:UserData.Subscriptions | Where-Object { $_.subscription -eq $SubName } | Select-Object -First 1
    if ($null -eq $sub) { $sub = $script:UserData.Subscriptions[$SubIndex - 1] }
    if ($null -eq $sub) { return 0 }
    $expSec = 0L
    if ([long]::TryParse([string]$sub.expiry, [ref]$expSec) -and $expSec -gt 0) {
        $diff = $expSec - [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        if ($diff -lt 0) { return 0 }
        return [int][Math]::Floor($diff / 86400)
    }
    return 0
}

function Invoke-EliteCheck {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type      = "check"
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
        hwid      = (Get-HWID)
        username  = $u
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return $script:Response.Success
}

function Get-EliteVar {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$VarId)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return "" }
    $resp = Invoke-EliteRequest -Body @{
        type      = "var"
        varid     = $VarId
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
        hwid      = (Get-HWID)
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return "" }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success) { return $script:Response.Message }
    return ""
}

function Set-EliteAllowedHosts {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string[]]$Hosts)
    $script:AllowedHosts.Clear()
    foreach ($h in $Hosts) {
        if ($h) { $script:AllowedHosts.Add($h.Trim().ToLowerInvariant()) }
    }
}

function Add-ElitePinnedCert {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$Sha256Hex)
    $clean = $Sha256Hex.Replace(":", "").Replace(" ", "").Replace("-", "").ToLowerInvariant()
    if ($clean.Length -eq 64 -and -not $script:PinnedCertHashes.Contains($clean)) {
        $script:PinnedCertHashes.Add($clean)
    }
}

function Set-EliteUserVar {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$VarKey,
        [Parameter(Mandatory)][string]$VarValue
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type      = "setvar"
        var       = $VarKey
        data      = $VarValue
        username  = $u
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return $script:Response.Success
}

function Get-EliteUserVar {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$VarKey)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return "" }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type      = "getuservar"
        var       = $VarKey
        username  = $u
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return "" }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success) {
        if ($null -ne $resp.response) { return [string]$resp.response }
        return $script:Response.Message
    }
    return ""
}

function Invoke-EliteUpgrade {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$LicenseKey
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    Test-EliteAntiCrack -Username $Username -Key $LicenseKey
    $resp = Invoke-EliteRequest -Body @{
        type      = "upgrade"
        username  = $Username
        key       = $LicenseKey
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info -and $resp.info.subscriptions) {
        $script:UserData.Subscriptions = @($resp.info.subscriptions)
    }
    return $script:Response.Success
}

function Invoke-EliteChangeUsername {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$NewUsername)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type         = "changeusername"
        username     = $u
        new_username = $NewUsername
        hwid         = (Get-HWID)
        sessionid    = $script:SessionID
        name         = $script:AppName
        ownerid      = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success) {
        $script:UserData.Username = $NewUsername
        $script:LastUsername = $NewUsername
    }
    return $script:Response.Success
}

function Invoke-EliteForgotHwid {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$Username,
        [Parameter(Mandatory)][string]$NewPassword
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $resp = Invoke-EliteRequest -Body @{
        type         = "forgot"
        username     = $Username
        new_password = $NewPassword
        hwid         = (Get-HWID)
        sessionid    = $script:SessionID
        name         = $script:AppName
        ownerid      = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return $script:Response.Success
}

function Invoke-EliteCheckUpdate {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $null }
    $resp = Invoke-EliteRequest -Body @{
        type      = "checkupdate"
        ver       = $script:AppVersion
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $null }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return [PSCustomObject]@{
        UpdateAvailable = ($resp.update_available -eq $true)
        CurrentVersion  = $script:AppVersion
        LatestVersion   = [string]$resp.latest_version
        DownloadUrl     = [string]$resp.download_url
        FileHash        = [string]$resp.file_hash
    }
}

function Send-EliteLog {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$Message)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type      = "log"
        pcuser    = $u
        message   = $Message
        hwid      = (Get-HWID)
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return $script:Response.Success
}

function Get-EliteFile {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$FileId)
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return [byte[]]@() }
    $resp = Invoke-EliteRequest -Body @{
        type      = "file"
        fileid    = $FileId
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
        hwid      = (Get-HWID)
        format    = "json"
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return [byte[]]@() }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if (-not $script:Response.Success -or -not $resp.info -or -not $resp.info.contents) { return [byte[]]@() }
    $hex = [string]$resp.info.contents
    $bytes = New-Object byte[] ($hex.Length / 2)
    for ($i = 0; $i -lt $bytes.Length; $i++) {
        $bytes[$i] = [Convert]::ToByte($hex.Substring($i * 2, 2), 16)
    }
    $expectedHash = ([string]$resp.info.file_hash).ToLowerInvariant()
    if ($expectedHash) {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try {
            $actual = ([System.BitConverter]::ToString($sha.ComputeHash($bytes)).Replace("-", "").ToLowerInvariant())
            if (-not (Test-EliteConstantTimeEqual -A $actual -B $expectedHash)) {
                Invoke-EliteTriggerAntiCrack -DetectedTool "file_download_sha256_mismatch" -DetectionType "mitm"
            }
        } finally { $sha.Dispose() }
    }
    return ,$bytes
}

function Invoke-EliteWebhook {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$WebId,
        [string]$Params = "",
        [string]$Body = "",
        [string]$ContentType = "application/json"
    )
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return "" }
    $resp = Invoke-EliteRequest -Body @{
        type      = "webhook"
        webid     = $WebId
        params    = $Params
        body      = $Body
        conttype  = $ContentType
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
        hwid      = (Get-HWID)
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return "" }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.info -and $null -ne $resp.info.response) { return [string]$resp.info.response }
    return ""
}

function Test-EliteBlacklist {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $u = if ($script:UserData.Username) { $script:UserData.Username } else { $script:LastUsername }
    $resp = Invoke-EliteRequest -Body @{
        type      = "checkblacklist"
        hwid      = (Get-HWID)
        username  = $u
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    return ($script:Response.Success -or ($resp.info -and $resp.info.blacklisted -eq "true"))
}

function Get-EliteStats {
    [CmdletBinding()]
    param()
    if (-not $script:Initialized) { Write-Error "[ELITE SHIELD] Call Initialize-Elite first."; return $false }
    $resp = Invoke-EliteRequest -Body @{
        type      = "fetchstats"
        sessionid = $script:SessionID
        name      = $script:AppName
        ownerid   = $script:OwnerID
        hwid      = (Get-HWID)
    }
    if ($null -eq $resp -or $resp -eq "KeyAuth_Invalid") { return $false }
    $script:Response.Success = ($resp.success -eq $true)
    $script:Response.Message = [string]$resp.message
    if ($script:Response.Success -and $resp.appinfo) {
        $script:AppData.NumUsers       = [string]$resp.appinfo.numUsers
        $script:AppData.NumOnlineUsers = [string]$resp.appinfo.numOnlineUsers
        $script:AppData.NumKeys        = [string]$resp.appinfo.numKeys
        $script:AppData.Version        = [string]$resp.appinfo.version
    }
    return $script:Response.Success
}

Set-Alias -Name Initialize-SynDex -Value Initialize-Elite
Export-ModuleMember -Function Initialize-Elite, Invoke-EliteLogin, Invoke-EliteLicense, Invoke-EliteRegister, `
    Invoke-EliteLogout, Invoke-EliteWebLogin, Invoke-EliteForgot, Invoke-EliteForgotHwid, Invoke-EliteCheck, `
    Get-EliteVar, Set-EliteUserVar, Get-EliteUserVar, Invoke-EliteUpgrade, Invoke-EliteChangeUsername, `
    Invoke-EliteCheckUpdate, Send-EliteLog, Get-EliteFile, Invoke-EliteWebhook, Test-EliteBlacklist, Get-EliteStats, `
    Set-EliteAllowedHosts, Add-ElitePinnedCert, Get-EliteSdkManifest, `
    Get-ExpiryDaysLeft, Test-EliteAntiCrack, Test-EliteEd25519Hex -Alias Initialize-SynDex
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

    # Per-download random XOR obfuscation so app_secret NEVER appears as plaintext in binaries/source
    sec_bytes = (app_secret or "").encode("utf-8")
    xor_key = secrets.token_bytes(16)
    masked = [sec_bytes[i] ^ xor_key[i % len(xor_key)] for i in range(len(sec_bytes))]
    xor_bytes_csv = ", ".join(str(b) for b in masked)
    xor_key_csv = ", ".join(str(b) for b in xor_key)
    content = content.replace("YOUR_APP_SECRET_XOR_BYTES", xor_bytes_csv)
    content = content.replace("YOUR_APP_SECRET_XOR_KEY", xor_key_csv)
    content = content.replace("YOUR_APP_SECRET_HERE", app_secret or "")

    # Bake persistent server RFC 8032 Ed25519 public key (private key NEVER leaves server!)
    try:
        from services import ed25519_signer
        ed_pub_hex = ed25519_signer.get_public_key_hex()
    except Exception:
        ed_pub_hex = ""
    content = content.replace("YOUR_ED25519_PUBLIC_KEY_HERE", ed_pub_hex)

    content = _apply_base_url(content, base_url)

    # Anti-Modification Core Source Seal for interpreted SDKs (Python, Lua, PowerShell)
    if "YOUR_CORE_SHA256_XOR_BYTES" in content:
        core_digest = ""
        for s_tag, e_tag in (
            ("# <ELITE_SHIELD_CORE>", "# </ELITE_SHIELD_CORE>"),
            ("-- <ELITE_SHIELD_CORE>", "-- </ELITE_SHIELD_CORE>"),
        ):
            s_i = content.find(s_tag)
            e_i = content.find(e_tag)
            if s_i != -1 and e_i > s_i:
                inner = content[s_i + len(s_tag):e_i]
                norm = "\n".join(ln.strip() for ln in inner.splitlines() if ln.strip())
                core_digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
                break
        if core_digest:
            c_bytes = core_digest.encode("utf-8")
            c_key = secrets.token_bytes(16)
            c_masked = [c_bytes[i] ^ c_key[i % len(c_key)] for i in range(len(c_bytes))]
            content = content.replace("YOUR_CORE_SHA256_XOR_BYTES", ", ".join(str(b) for b in c_masked))
            content = content.replace("YOUR_CORE_SHA256_XOR_KEY", ", ".join(str(b) for b in c_key))
        else:
            content = content.replace("YOUR_CORE_SHA256_XOR_BYTES", "").replace("YOUR_CORE_SHA256_XOR_KEY", "")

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
