<#
.SYNOPSIS
    ELITE Auth SDK for PowerShell - ELITE SHIELD v6.0.
.DESCRIPTION
    Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
    + Anti-Modification Core Self-Attestation + Outdated SDK Gate
    + Chain-Aware TLS Cert Pinning + Host Locking + Zero-Recursion MITM Guard
    + NtQuery/Injected-DLL/Kernel-Driver/Cloud-Vars/Auto-Update/Live-Heartbeat Shield.
#>

$script:SdkVersion             = "6.0.0"
$script:ApiBase                = "https://www.eliteauth.online"
$script:OwnerID                = "YOUR_OWNER_ID_HERE"
$script:AppName                = "YOUR_APP_NAME_HERE"
$script:AppVersion             = "1.0"
$script:ServerEd25519Pub       = "e2c98f290c3978df0e1b5526db50319fdf6546f822b0ead47987491a5fa9feeb"
$script:AntiCrackAutoBlacklist = $false
$script:Terminating            = $false
$script:StepKatOk              = $false
$script:StepAcOk               = $false
$script:StepCanonOk            = $false
$script:AllowedHosts     = [System.Collections.Generic.List[string]]::new()
$script:PinnedCertHashes = [System.Collections.Generic.List[string]]::new()
$script:SecretMasked     = [byte[]]@()
$script:SecretKey        = [byte[]]@(18, 180, 181, 224, 86, 151, 206, 176, 226, 255, 27, 151, 190, 187, 197, 244)
$script:CoreMasked       = [byte[]]@(144, 161, 113, 159, 193, 165, 51, 170, 85, 31, 184, 255, 134, 63, 184, 19, 145, 172, 116, 201, 193, 166, 58, 165, 15, 29, 179, 251, 209, 104, 189, 68, 197, 166, 113, 147, 146, 166, 56, 255, 4, 79, 238, 174, 133, 104, 184, 66, 145, 165, 39, 201, 194, 243, 60, 174, 1, 24, 234, 173, 208, 59, 184, 66)
$script:CoreKey          = [byte[]]@(166, 149, 68, 171, 164, 146, 11, 156, 55, 44, 139, 157, 231, 12, 136, 117)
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
