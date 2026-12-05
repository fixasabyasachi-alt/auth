-- =====================================================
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
local EMBEDDED_SECRET_MASKED = {  }
local EMBEDDED_SECRET_KEY = { 234, 149, 252, 100, 3, 238, 105, 199, 64, 170, 111, 199, 145, 201, 240, 23 }
local EMBEDDED_CORE_MASKED = { 150, 248, 18, 5, 172, 77, 163, 235, 144, 182, 76, 74, 15, 62, 11, 49, 149, 251, 64, 7, 249, 28, 243, 237, 193, 178, 76, 26, 91, 104, 92, 50, 151, 240, 19, 2, 249, 28, 167, 229, 205, 228, 29, 77, 8, 103, 9, 101, 145, 241, 71, 83, 174, 25, 253, 234, 199, 184, 31, 76, 1, 57, 10, 97 }
local EMBEDDED_CORE_KEY = { 165, 200, 112, 50, 207, 47, 197, 221, 245, 128, 46, 47, 56, 95, 56, 0 }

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
        base_url = (base_url or "https://www.eliteauth.online"):gsub("/$", ""),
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
