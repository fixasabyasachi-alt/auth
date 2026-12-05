"""ELITE Auth SDK for Python — ELITE SHIELD v6.0 (Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Anti-Modification Core Self-Attestation + Outdated SDK Gate + Zero-Secret Mode)."""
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
    _EMBEDDED_SECRET_MASKED = []
    _EMBEDDED_SECRET_KEY = [23, 201, 52, 199, 164, 244, 98, 27, 181, 10, 181, 166, 116, 251, 97, 22]
    _EMBEDDED_CORE_MASKED = [174, 229, 198, 190, 168, 197, 97, 228, 18, 144, 33, 128, 88, 163, 144, 121, 169, 183, 193, 232, 255, 148, 99, 184, 20, 155, 38, 143, 15, 245, 149, 41, 249, 177, 196, 191, 172, 146, 52, 226, 26, 146, 39, 142, 90, 247, 154, 44, 170, 228, 195, 237, 254, 196, 56, 181, 26, 198, 115, 129, 92, 249, 150, 120]
    _EMBEDDED_CORE_KEY = [157, 135, 242, 142, 155, 240, 0, 129, 34, 162, 69, 185, 57, 192, 163, 77]
    _SERVER_ED25519_PUBLIC_KEY = "e2c98f290c3978df0e1b5526db50319fdf6546f822b0ead47987491a5fa9feeb"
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
        base_url: str = "https://www.eliteauth.online",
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
                print("[ELITE SHIELD CORRUPT] Security core markers stripped. Aborting.")
                os._exit(1)
            inner = src_text[s_idx + len(start_tag):e_idx]
            norm = "\n".join(ln.strip() for ln in inner.splitlines() if ln.strip())
            actual_digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(actual_digest, expected_digest):
                print("[ELITE SHIELD CORRUPT] Security core code was modified or tampered. Aborting.")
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
            print("[ELITE SHIELD CORRUPT] Cryptographic KAT verification failed.")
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
        
        webbrowser.open(f"https://www.eliteauth.online/weblogin?session={self.sessionid}")
        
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
