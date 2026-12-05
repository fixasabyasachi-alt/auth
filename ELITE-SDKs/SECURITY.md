# ELITE SHIELD v5.1 — Cryptographic & Security Specification

This document specifies the wire protocol, response authentication, transport pinning, updater integrity, and threat model of **ELITE AUTH (`ELITE SHIELD v5.1`)** for independent security review and audit.

---

## 1. Full-Body Canonical JSON Dual Signing (`sig_ver=5`)

Every authenticated client request includes:
- `nonce`: 32-char cryptographically random hex string (128-bit entropy, single-use, server-cached for 300 seconds)
- `ts`: Client UTC Unix timestamp (validated within +/- 300s anti-replay window)
- `sig_ver`: `"5"` (requests mandatory Full-Body Canonical JSON signing; downgrade rejected by clients)
- `sig_mode`: `"v2"` when using XOR-masked secret with zero-plaintext-secret `client_proof = HMAC-SHA256(secret, nonce|ts|ownerid|name)`, or `"v1"` in **Zero-Secret Mode** (no client secret stored in binary)

### Server Signing Procedure
Before attaching `sig` and `ed25519_sig`, the server serializes the **entire JSON response object** (including `success`, `ownerid`, `message`, `sessionid`, `nonce`, `server_ts`, `sig_mode`, `sig_ver`, `info`, `subscriptions`, `expiry`, `timeleft`, `contents`, `file_hash`, `download_url`, `response`, `appinfo`, and `antiCrack`) into deterministic RFC 8259 canonical JSON:

```python
canonical_payload = json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
```

The server then signs `canonical_payload` with **two independent layers**:
1. **Asymmetric RFC 8032 Ed25519 (`ed25519_sig`)**: Signed by the server's persistent private Ed25519 key (never leaves the server). Public key is published at `GET https://www.eliteauth.online/api/public-key` and baked into generated SDKs.
2. **Symmetric HMAC-SHA256 (`sig`)**: Keyed with `secret:nonce` (`v2`) or `EA2:ownerid:name:nonce` (`v1`).

### Client Verification Procedure
1. Parse the raw response using a standards-compliant RFC 8259 JSON parser (C++ `detail::JsonValue` AST, Python `json`, Java `JsonCursor`/`TreeMap`, C#/PowerShell `SortedDictionary`).
2. Enforce `sig_ver == "5"`, `nonce == sent_nonce`, `|now - server_ts| <= 300`, and no `sig_mode` downgrade.
3. Re-serialize the parsed AST (excluding only top-level `sig` and `ed25519_sig`) to byte-exact canonical JSON.
4. Verify `sig` in constant time AND verify `ed25519_sig` against the pinned 64-hex-char server Ed25519 public key.
5. On any failure, terminate immediately **without** sending any follow-up HTTP request over the untrusted channel (zero recursion).

### What This Prevents
- Modifying `subscriptions[].expiry` or `timeleft` in transit or via local emulator.
- Flipping `appinfo.antiCrack.enabled` from `true` to `false`.
- Hijacking `check_update()` `download_url` or `file_hash`.
- Tampering with `var()`, `get_user_var()`, `download()` `contents`, or `webhook()` responses.
- Forging responses after dumping the symmetric `app_secret` from process RAM.

---

## 2. Transport Security & Auto-Updater Integrity

- **Proxy Bypass:** Direct connections bypassing system proxies (`WINHTTP_ACCESS_TYPE_NO_PROXY`, `requests.Session.trust_env = False`, `ProxySelector.of(null)`, `WebClient.Proxy = null`).
- **Pre-Init Chain-Aware TLS Cert Pinning & Host Locking:** Configured via `SecurityConfig` in the constructor **before** `init()` executes. Validates leaf, intermediate, or root CA SHA-256 fingerprints (`CertGetCertificateChain`).
- **Hardened Auto-Updater (`perform_update`):**
  - Rejects non-HTTPS URLs (`uc.nScheme != INTERNET_SCHEME_HTTPS`).
  - Enforces Host Locking and Chain-Aware TLS Cert Pinning on the update download connection.
  - Disables redirects (`WINHTTP_OPTION_REDIRECT_POLICY_NEVER`).
  - Requires a 64-char SHA-256 hash (`fileHash` from Ed25519-signed `check_update()`) and verifies the downloaded `.new` binary on disk before atomic swap.
  - Automatically removes `.old` backup files on startup.
- **Loopback-Only OAuth (`web_login`):** Binds strictly to `127.0.0.1:1337` (`INADDR_LOOPBACK`) with socket receive timeouts — never binds `0.0.0.0`.

---

## 3. Server-Side Secret Hiding

- **`download(fileid)`:** Authenticated file/payload delivery wrapped inside Full-Body Ed25519-signed JSON with client-side SHA-256 verification.
- **`webhook(webid, params, body, conttype)`:** Server-side webhook proxy so Discord webhooks or internal API URLs never appear inside client binaries. Protected by strict SSRF filtering blocking loopback, RFC1918 private networks, link-local (`169.254.0.0/16`), and cloud metadata IPs.

---

## 4. Client-Side Anti-Crack & Stability Model

- **RAII Lifecycle (C++):** Reusable WinHTTP session closed in `~api()`, CV-joinable watchdog thread cleanly stopped in `~api()` (zero detached thread UAF), copy operations deleted.
- **Configurable Zero-False-Positive Policy:** Defaults to `AntiCrackAction::ExitOnly` with exact process matching and browser/editor window exclusion so legitimate developer machines are never falsely permanently banned.
- **Defense-in-Depth Recommendation:** Client-side anti-debug checks in source headers raise the bar against casual tooling, but production binaries should always combine ELITE SHIELD v5.1 with a binary protector (VMProtect/Themida) and keep sensitive logic/assets server-side via `var()`, `download()`, and `webhook()`.
