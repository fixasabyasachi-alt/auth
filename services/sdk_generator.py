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
        "elite.py": r'''"""ELITE Auth SDK for Python (with built-in Anti-Crack & Auto-Blacklist Shield)."""
import requests
import hashlib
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
        "fiddler", "charles", "wireshark", "tshark", "burpsuite", "mitmproxy",
        "mitmdump", "proxifier", "rawcap", "networkminer", "keyauthemu",
        "titanhide", "hyperhide", "scyllahide", "sbiectrl", "sandboxierpcss",
    ]

    def __init__(self, name: str, ownerid: str, version: str, base_url: str = "https://auth.excheatsofficial.xyz"):
        if len(ownerid) != 10:
            print("Invalid OwnerID — must be 10 chars")
            sys.exit(1)
        self.name = name
        self.ownerid = ownerid
        self.version = version
        self.base_url = base_url.rstrip("/")
        self.sessionid = None
        self.initialized = False
        self._anti_crack_enabled = True
        self._anti_crack_auto_ban = True
        self._cracker_signatures = list(self._DEFAULT_CRACKER_PROCS)
        self._last_username = ""
        self._last_key = ""
        self._watchdog_started = False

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
        try:
            if platform.system() == "Windows":
                return subprocess.check_output('wmic csproduct get uuid').decode().split('\n')[1].strip()
            else:
                return hashlib.md5(platform.node().encode()).hexdigest()
        except Exception:
            return "default_hwid"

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
            requests.post(f"{self.base_url}/", data=payload, timeout=5)
        except Exception:
            pass
        print(f"[ELITE AUTH] Security violation: cracking/debugging tool detected ({detected_tool}). HWID and license key blacklisted.")
        os._exit(1)

    def _scan_anti_crack(self, username: str = "", key: str = ""):
        if not self._anti_crack_enabled:
            return
        # 1. Native Windows debugger check
        if platform.system() == "Windows":
            try:
                if ctypes.windll.kernel32.IsDebuggerPresent():
                    self._trigger_anti_crack("IsDebuggerPresent", "debugger", username, key)
            except Exception:
                pass
            # 2. Hosts file tampering check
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
        # 3. Running process scan against built-in + server-synced signatures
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
            while True:
                time.sleep(4)
                self._scan_anti_crack()
        threading.Thread(target=_loop, daemon=True).start()

    def _req(self, data: dict):
        try:
            r = requests.post(f"{self.base_url}/", data=data, timeout=10)
            if r.text == "Syndex_Invalid":
                return "Syndex_Invalid"
            return r.json()
        except Exception as e:
            self.response.success = False
            self.response.message = f"Connection failed: {str(e)}"
            return {"success": False, "message": "Connection failed"}

    def _check_init(self):
        if not self.initialized:
            print("Call init() first")
            sys.exit(1)

    def init(self):
        self._scan_anti_crack()
        data = {
            "type": "init",
            "ver": self.version,
            "name": self.name,
            "ownerid": self.ownerid,
            "hwid": self._get_hwid(),
        }
        res = self._req(data)
        if res == "Syndex_Invalid":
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

    def logout(self):
        self._check_init()
        data = {
            "type": "logout",
            "sessionid": self.sessionid,
            "name": self.name,
            "ownerid": self.ownerid
        }
        self._req(data)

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
        "KeyAuth.cs": """// =====================================================
// Elite.cs — ELITE Auth SDK (.NET)
// Drop-in replacement for KeyAuth & modern loader auth
// Usage: using Elite.Auth;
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

namespace Elite.Auth
{
    public class api
    {
        // ── Win32 Imports ──────────────────────────────────
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool TerminateProcess(IntPtr hProcess, uint uExitCode);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool IsDebuggerPresent();
        [DllImport("kernel32.dll", SetLastError = true, ExactSpelling = true)]
        private static extern bool CheckRemoteDebuggerPresent(IntPtr hProcess, ref bool isDebuggerPresent);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalAddAtom(string lpString);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalFindAtom(string lpString);

        public string name, ownerid, version, secret, seed;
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
            "fiddler", "charles", "wireshark", "tshark", "burpsuite", "mitmproxy",
            "proxifier", "rawcap", "networkminer", "keyauthemu",
            "titanhide", "hyperhide", "scyllahide", "sbiectrl", "sandboxierpcss"
        };
        private readonly List<string> crackerWindowKeywords = new List<string>
        {
            "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
            "http debugger", "fiddler", "wireshark", "process hacker",
            "system informer", "dnspy", "ghidra", "burp suite", "scylla"
        };

        /// <summary>Initialize ELITE AUTH app credentials</summary>
        public api(string name, string ownerid, string version, string secret = "")
        {
            if (ownerid.Length != 10)
            {
                error("Invalid OwnerID. Must be exactly 10 characters.");
                TerminateProcess(GetCurrentProcess(), 1);
            }
            this.name = name;
            this.ownerid = ownerid;
            this.version = version;
            this.secret = secret;
        }

        // ── Anti-Crack & Auto-Blacklist Shield ──────────────
        private void ReportCrackAndTerminate(string detectedTool, string detectionType, string username = "", string key = "")
        {
            try
            {
                string hwid = WindowsIdentity.GetCurrent().User.Value;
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
                req(vals);
            }
            catch { }
            error("Security violation: cracking/debugging tool detected (" + detectedTool + "). Your HWID and license key have been permanently blacklisted.");
            TerminateProcess(GetCurrentProcess(), 1);
        }

        public void ScanAntiCrack(string username = "", string key = "")
        {
            if (!antiCrackEnabled) return;
            try
            {
                bool remoteDbg = false;
                CheckRemoteDebuggerPresent(GetCurrentProcess(), ref remoteDbg);
                if (Debugger.IsAttached || IsDebuggerPresent() || remoteDbg)
                {
                    ReportCrackAndTerminate("DebuggerAttached", "debugger", username, key);
                }

                string hostsPath = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System), @"drivers\\etc\\hosts");
                if (File.Exists(hostsPath))
                {
                    string hostTarget = new Uri("https://auth.excheatsofficial.xyz/").Host.ToLowerInvariant();
                    foreach (string rawLine in File.ReadAllLines(hostsPath))
                    {
                        string clean = rawLine.Split('#')[0].Trim().ToLowerInvariant();
                        if (!string.IsNullOrEmpty(hostTarget) && clean.Contains(hostTarget))
                        {
                            ReportCrackAndTerminate("hosts_tamper:" + hostTarget, "hosts", username, key);
                        }
                    }
                }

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
                while (true)
                {
                    Thread.Sleep(4000);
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
                ["secret"]  = secret,
                ["hwid"]    = WindowsIdentity.GetCurrent().User.Value
            };
            var resp = req(vals);
            if (string.IsNullOrEmpty(resp)) { error("Connection failed. Could not reach the auth server.
URL: https://auth.excheatsofficial.xyz/"); TerminateProcess(GetCurrentProcess(), 1); return; }
            if (resp == "Syndex_Invalid") { error("Application not found.
Check your App Name and Owner ID."); TerminateProcess(GetCurrentProcess(), 1); return; }

            ResponseStruct json;
            try { json = decoder.string_to_generic<ResponseStruct>(resp); }
            catch { error("Server returned unexpected data during init.
Response: " + resp.Substring(0, Math.Min(resp.Length, 200))); TerminateProcess(GetCurrentProcess(), 1); return; }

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
            string hwid = WindowsIdentity.GetCurrent().User.Value;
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
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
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
            string hwid = WindowsIdentity.GetCurrent().User.Value;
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
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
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
            string hwid = WindowsIdentity.GetCurrent().User.Value;
            var vals = new NameValueCollection
            {
                ["type"]      = "license",
                ["key"]       = key,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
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
            req(new NameValueCollection {
                ["type"]="logout",["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            });
        }

        // ── Web (Google) Login ──────────────────────────────
        public void web_login()
        {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent().User.Value;
            Process.Start("https://auth.excheatsofficial.xyz/weblogin?session=" + sessionid);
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
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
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
            var resp = req(new NameValueCollection {
                ["type"]="forgot",["username"]=username,
                ["email"]=email,["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            });
            load_response(decoder.string_to_generic<ResponseStruct>(resp));
        }

        // ── CheckInit ───────────────────────────────────────
        public void CheckInit()
        {
            if (!initialized)
            { error("Call SyndexApp.init() first"); TerminateProcess(GetCurrentProcess(), 1); }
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

        // ── HTTP Request ─────────────────────────────────────
        private string req(NameValueCollection data)
        {
            try
            {
                if (!string.IsNullOrEmpty(secret))
                {
                    data["secret"] = secret;
                }
                ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | SecurityProtocolType.Tls11 | SecurityProtocolType.Tls;
                ServicePointManager.ServerCertificateValidationCallback = assertSSL;
                using (var wc = new WebClient())
                {
                    wc.Headers[HttpRequestHeader.ContentType] = "application/x-www-form-urlencoded";
                    byte[] resp = wc.UploadValues("https://auth.excheatsofficial.xyz/", data);
                    return Encoding.Default.GetString(resp);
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

        // Accept all SSL certs — SDK runs on end-user machines that may not trust the chain
        private static bool assertSSL(object s, X509Certificate cert, X509Chain chain, SslPolicyErrors err)
            => true;

        public static void error(string msg)
            => System.Windows.Forms.MessageBox.Show(msg, "Syndex Error");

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
            var buf = Encoding.Default.GetBytes(json);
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
            : base(name, ownerid, version, apiUrl) { }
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
        "KeyAuth.hpp": """#pragma once
// =====================================================
// KeyAuth.hpp — ELITE C++ Client SDK (Single Header)
// Drop-in authentication for cheat loaders & applications
// Server URL: https://auth.excheatsofficial.xyz/
// =====================================================

#include <string>
#include <vector>
#include <map>
#include <stdexcept>
#include <iostream>
#include <algorithm>
#include <cctype>
#include <fstream>
#include <thread>
#include <chrono>
#include <time.h>
#include <curl/curl.h>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <tlhelp32.h>
#include <shellapi.h>
#pragma comment(lib, "ws2_32.lib")
#else
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#endif

namespace KeyAuth {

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
        "fiddler", "charles", "wireshark", "tshark", "burpsuite", "mitmproxy",
        "proxifier", "rawcap", "networkminer", "keyauthemu",
        "titanhide", "hyperhide", "scyllahide", "sbiectrl", "sandboxierpcss"
    };

    static std::string toLower(std::string s) {
        std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); });
        return s;
    }

    std::string getHwid() {
#ifdef _WIN32
        DWORD serial = 0;
        if (GetVolumeInformationA("C:\\", NULL, 0, &serial, NULL, NULL, NULL, 0)) {
            char buf[32];
            snprintf(buf, sizeof(buf), "WIN-%08lX", serial);
            return std::string(buf);
        }
#endif
        return "cpp_hwid";
    }

    void parseSignatureArray(const std::string& raw) {
        size_t pos = raw.find("\"signatures\":[");
        if (pos == std::string::npos) return;
        size_t start = pos + 14;
        size_t end = raw.find("]", start);
        if (end == std::string::npos) return;
        std::string arr = raw.substr(start, end - start);
        size_t q1 = 0;
        while ((q1 = arr.find("\"", q1)) != std::string::npos) {
            size_t q2 = arr.find("\"", q1 + 1);
            if (q2 == std::string::npos) break;
            std::string sig = toLower(arr.substr(q1 + 1, q2 - q1 - 1));
            if (!sig.empty() && std::find(crackerSignatures.begin(), crackerSignatures.end(), sig) == crackerSignatures.end()) {
                crackerSignatures.push_back(sig);
            }
            q1 = q2 + 1;
        }
    }

    void reportCrackAndExit(const std::string& detectedTool, const std::string& detectionType, const std::string& username = "", const std::string& key = "") {
        std::string u = !username.empty() ? username : (!lastUsername.empty() ? lastUsername : user_data.username);
        std::string k = !key.empty() ? key : lastKey;
        req({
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
        std::cerr << "[ELITE AUTH] Security violation: cracking/debugging tool detected (" << detectedTool << "). HWID and license key blacklisted." << std::endl;
#ifdef _WIN32
        ExitProcess(1);
#else
        _exit(1);
#endif
    }

    void scanAntiCrack(const std::string& username = "", const std::string& key = "") {
        if (!antiCrackEnabled) return;
#ifdef _WIN32
        BOOL remoteDbg = FALSE;
        CheckRemoteDebuggerPresent(GetCurrentProcess(), &remoteDbg);
        if (IsDebuggerPresent() || remoteDbg) {
            reportCrackAndExit("IsDebuggerPresent", "debugger", username, key);
        }

        // Check Windows hosts file tampering
        {
            std::string hostTarget = baseUrl;
            size_t schemePos = hostTarget.find("://");
            if (schemePos != std::string::npos) hostTarget = hostTarget.substr(schemePos + 3);
            size_t slashPos = hostTarget.find("/");
            if (slashPos != std::string::npos) hostTarget = hostTarget.substr(0, slashPos);
            hostTarget = toLower(hostTarget);

            std::ifstream hf("C:\\\\Windows\\\\System32\\\\drivers\\\\etc\\\\hosts");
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

        // Scan running processes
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
            while (true) {
                std::this_thread::sleep_for(std::chrono::seconds(4));
                this->scanAntiCrack();
            }
        }).detach();
    }

    static size_t write_cb(char* ptr, size_t s, size_t n, std::string* out) {
        out->append(ptr, s * n);
        return s * n;
    }

    std::string req(const std::map<std::string, std::string>& params) {
        CURL* c = curl_easy_init();
        if (!c) return "{}";
        std::string resp, body;
        for (auto& [k, v] : params) {
            if (!body.empty()) body += "&";
            char* escaped_k = curl_easy_escape(c, k.c_str(), (int)k.length());
            char* escaped_v = curl_easy_escape(c, v.c_str(), (int)v.length());
            body += std::string(escaped_k) + "=" + std::string(escaped_v);
            curl_free(escaped_k);
            curl_free(escaped_v);
        }
        curl_easy_setopt(c, CURLOPT_URL, (baseUrl + "/").c_str());
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, body.c_str());
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, write_cb);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &resp);
        curl_easy_perform(c);
        curl_easy_cleanup(c);
        return resp;
    }

    void checkInit() {
        if (!initialized) {
            throw std::runtime_error("Call init() first before authenticating");
        }
    }

    std::string jsonVal(const std::string& json, const std::string& key) {
        size_t idx = json.find("\"" + key + "\"");
        if (idx == std::string::npos) return "";
        size_t start = json.find(":", idx) + 1;
        while (start < json.length() && (json[start] == ' ' || json[start] == '\t')) start++;
        size_t end;
        if (json[start] == '"') {
            start++;
            end = json.find("\"", start);
        } else {
            end = json.find(",", start);
            if (end == std::string::npos) end = json.find("}", start);
        }
        if (end == std::string::npos) return "";
        return json.substr(start, end - start);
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

    api(const std::string& name, const std::string& ownerid, const std::string& version, const std::string& baseUrl = "https://auth.excheatsofficial.xyz") {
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
    }

    void init() {
        scanAntiCrack();
        std::map<std::string, std::string> data = {
            {"type", "init"},
            {"ver", version},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        std::string raw = req(data);
        if (raw == "Syndex_Invalid") {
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
                parseSignatureArray(raw);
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
        std::string raw = req(data);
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
        std::string raw = req(data);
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
        std::string raw = req(data);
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
        req({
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
                        {"hwid", "cpp_hwid"},
                        {"sessionid", sessionid},
                        {"name", name},
                        {"ownerid", ownerid}
                    };
                    std::string raw = req(data);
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
        std::string raw = req(data);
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


def generate_sdk(language: str, api_key: str, app_id: str, app_name: str, owner_id_str: str, base_url: str | None = None) -> bytes:
    """Generate SDK package containing ONLY the single SDK source file (no config.json, no extra files)."""
    if language == "all":
        return generate_all_sdks(api_key, app_id, app_name, owner_id_str, base_url=base_url)
    if language not in SDK_TEMPLATES:
        raise ValueError(f"Unsupported language: {language}")

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, content in SDK_TEMPLATES[language].items():
            content = content.replace("YOUR_API_KEY_HERE", api_key).replace("YOUR_API_KEY", api_key)
            content = content.replace("YOUR_APP_ID_HERE", app_id).replace("YOUR_APP_ID", app_id)
            content = content.replace("YOUR_APP_NAME_HERE", app_name)
            content = content.replace("YOUR_OWNER_ID_HERE", owner_id_str)
            content = _apply_base_url(content, base_url)
            # Write strictly the single file directly at the root of the zip!
            zf.writestr(filename, content)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def generate_all_sdks(api_key: str, app_id: str, app_name: str, owner_id_str: str, base_url: str | None = None) -> bytes:
    """Generate Unified ZIP containing ONLY the single SDK files (no config, no readme)."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for lang, files in SDK_TEMPLATES.items():
            for filename, content in files.items():
                content = content.replace("YOUR_API_KEY_HERE", api_key).replace("YOUR_API_KEY", api_key)
                content = content.replace("YOUR_APP_ID_HERE", app_id).replace("YOUR_APP_ID", app_id)
                content = content.replace("YOUR_APP_NAME_HERE", app_name)
                content = content.replace("YOUR_OWNER_ID_HERE", owner_id_str)
                content = _apply_base_url(content, base_url)
                zf.writestr(filename, content)

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def get_sdk_file(language: str, filename: str, api_key: str, app_id: str, app_name: str, owner_id_str: str, base_url: str | None = None) -> str:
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

    content = content.replace("YOUR_API_KEY_HERE", api_key).replace("YOUR_API_KEY", api_key)
    content = content.replace("YOUR_APP_ID_HERE", app_id).replace("YOUR_APP_ID", app_id)
    content = content.replace("YOUR_APP_NAME_HERE", app_name)
    content = content.replace("YOUR_OWNER_ID_HERE", owner_id_str)
    content = _apply_base_url(content, base_url)
    return content


def list_languages() -> list[dict]:
    return [{"id": k, **v} for k, v in LANGUAGE_META.items()]
