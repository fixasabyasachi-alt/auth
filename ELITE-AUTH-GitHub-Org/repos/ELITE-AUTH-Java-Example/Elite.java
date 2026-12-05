package elite.auth;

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

    private static final int[] EMBEDDED_SECRET_MASKED = new int[]{  };
    private static final int[] EMBEDDED_SECRET_KEY = new int[]{ 114, 199, 111, 234, 85, 6, 116, 125, 230, 134, 133, 155, 253, 102, 25, 13 };
    private static final String SERVER_ED25519_PUBLIC_KEY = "e2c98f290c3978df0e1b5526db50319fdf6546f822b0ead47987491a5fa9feeb";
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
        this(name, ownerid, version, "https://www.eliteauth.online", "");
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
