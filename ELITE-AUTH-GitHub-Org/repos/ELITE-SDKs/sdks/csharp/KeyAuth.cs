// =====================================================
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
        private static readonly byte[] EMBEDDED_SECRET_MASKED = new byte[] {  };
        private static readonly byte[] EMBEDDED_SECRET_KEY = new byte[] { 176, 247, 21, 43, 45, 187, 167, 5, 240, 77, 103, 216, 186, 192, 75, 37 };
        private const string SERVER_ED25519_PUBLIC_KEY = "e2c98f290c3978df0e1b5526db50319fdf6546f822b0ead47987491a5fa9feeb";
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
        private string endpointUrl = "https://www.eliteauth.online/";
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
        public api(string name, string ownerid, string version, string secret = "", string apiUrl = "https://www.eliteauth.online/")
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
        public api(string name, string ownerid, string secret, string version, string apiUrl = "https://www.eliteauth.online/")
            : base(name, ownerid, version, secret ?? "", apiUrl) { }
    }
}
