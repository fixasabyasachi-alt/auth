# ELITE AUTH (`ELITE SHIELD v6.0`) — High-Assurance Software Licensing & Authentication SDKs

[![Website](https://img.shields.io/badge/Website-eliteauth.online-ef4444)](https://www.eliteauth.online)
[![Status](https://img.shields.io/badge/Status-Operational-22c55e)](https://www.eliteauth.online/status)
[![Security Spec](https://img.shields.io/badge/Protection-ELITE%20SHIELD%20v6.0-38bdf8)](https://www.eliteauth.online/security)
[![SDK Manifest](https://img.shields.io/badge/SDK%20Version-v6.0.0-8b5cf6)](https://www.eliteauth.online/api/sdk/manifest)

**ELITE AUTH** is a drop-in **KeyAuth-compatible** software licensing, hardware-ID (HWID) locking, and anti-tamper authentication platform engineered with **Full-Body Canonical JSON RFC 8032 Ed25519** signing, **Zero-Secret Mode**, **SDK Anti-Modification Core Self-Attestation**, and **4-Cluster MongoDB Atlas HA**.

---

## Official ELITE AUTH SDKs (Single-File · Zero External Dependencies)

Grab the latest **ELITE SHIELD v6.0** single-file SDKs directly from [`ELITE-SDKs/sdks/`](ELITE-SDKs/sdks/) or via direct download:

| Language | File | Direct Download (Live v6.0) | Repository Path | Example |
| :--- | :--- | :--- | :--- | :--- |
| **C++ (C++17 / WinHTTP)** | `KeyAuth.hpp` | [Download C++ SDK](https://www.eliteauth.online/api/sdk/public/cpp) | [`ELITE-SDKs/sdks/cpp/KeyAuth.hpp`](ELITE-SDKs/sdks/cpp/KeyAuth.hpp) | [`example_main.cpp`](ELITE-SDKs/cpp/example_main.cpp) |
| **Python 3.8+** | `elite.py` | [Download Python SDK](https://www.eliteauth.online/api/sdk/public/python) | [`ELITE-SDKs/sdks/python/elite.py`](ELITE-SDKs/sdks/python/elite.py) | [`example.py`](ELITE-SDKs/python/example.py) |
| **C# (.NET 4.6+ / .NET 6–9)** | `KeyAuth.cs` | [Download C# SDK](https://www.eliteauth.online/api/sdk/public/csharp) | [`ELITE-SDKs/sdks/csharp/KeyAuth.cs`](ELITE-SDKs/sdks/csharp/KeyAuth.cs) | [`Example.cs`](ELITE-SDKs/csharp/Example.cs) |
| **Java 11+** | `Elite.java` | [Download Java SDK](https://www.eliteauth.online/api/sdk/public/java) | [`ELITE-SDKs/sdks/java/Elite.java`](ELITE-SDKs/sdks/java/Elite.java) | [`Example.java`](ELITE-SDKs/java/Example.java) |
| **Lua 5.1–5.4 / LuaJIT** | `elite.lua` | [Download Lua SDK](https://www.eliteauth.online/api/sdk/public/lua) | [`ELITE-SDKs/sdks/lua/elite.lua`](ELITE-SDKs/sdks/lua/elite.lua) | [`example.lua`](ELITE-SDKs/lua/example.lua) |
| **PowerShell 5.1 / 7+** | `Elite.psm1` | [Download PowerShell SDK](https://www.eliteauth.online/api/sdk/public/powershell) | [`ELITE-SDKs/sdks/powershell/Elite.psm1`](ELITE-SDKs/sdks/powershell/Elite.psm1) | [`example.ps1`](ELITE-SDKs/powershell/example.ps1) |

For pre-filled **App Name**, **Owner ID**, **XOR-masked Secret**, and **Server Ed25519 Public Key**, generate your personalized single-file SDK in **Dashboard -> SDKs & Loaders** at **[https://www.eliteauth.online/dashboard](https://www.eliteauth.online/dashboard)**.

---

## ELITE SHIELD v6.0 Security Architecture

- **Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 (`sig_ver=5`)**: Authenticates 100% of every response payload field (`subscriptions`, `expiry`, `timeleft`, `variables`, `download_url`, `file_hash`, `antiCrack`).
- **Anti-Modification Core Self-Attestation (`shield_mask` + `shield_proof` + Core SHA-256)**: Cryptographic Known-Answer Tests (`KAT`), local debugger/hook scan, and canonicalizer emit a live bitmask (`shield_mask`) and HMAC-signed `shield_proof`; interpreted SDKs (Python, Lua, PowerShell) also verify an embedded XOR-masked SHA-256 hash over `<ELITE_SHIELD_CORE>`. Stripping or modifying security functions breaks both local startup and server verification.
- **Outdated SDK Gate**: Server enforces configurable `min_sdk_version` (`6.0.0` default) and rejects legacy builds with structured update instructions (`GET /api/sdk/manifest`).
- **Pre-Init Chain-Aware TLS Pinning + Host Locking + Bypass-Proof WinHTTP**: Blocks Fiddler, Burp, Charles, mitmproxy, Reqable, and Hosts-file redirects.
- **Verified Auto-Updater**: Enforces HTTPS-only, certificate pinning, no HTTP redirects, mandatory 64-char SHA-256 verification, and `.old` cleanup.
- **Server-Side Proxy Endpoints**: Ed25519-signed `download(fileid)` and SSRF-guarded `webhook(webid)`.

---

## Public Trust & Verification Endpoints

- **Live Platform Portal & Status**: https://www.eliteauth.online/status
- **Cryptographic Architecture**: https://www.eliteauth.online/security
- **Server Ed25519 Public Key**: https://www.eliteauth.online/api/public-key
- **Live SDK Manifest**: https://www.eliteauth.online/api/sdk/manifest
- **Security Spec**: [`ELITE-SDKs/SECURITY.md`](ELITE-SDKs/SECURITY.md)

---

*Keywords: ELITE AUTH, ELITE AUTH SDK, KeyAuth Alternative, KeyAuth C++ Header, KeyAuth Python SDK, KeyAuth C# SDK, KeyAuth Java SDK, Ed25519 Licensing API, Anti-Tamper Auth SDK, Hardware ID Licensing.*
