# ELITE AUTH — Official Open-Source Client SDKs (`ELITE SHIELD v6.0`)

[![Live Status](https://img.shields.io/badge/Status-Operational-22c55e)](https://www.eliteauth.online/status)
[![Security Spec](https://img.shields.io/badge/ELITE%20SHIELD-v6.0-ef4444)](https://www.eliteauth.online/security)
[![Ed25519](https://img.shields.io/badge/Cryptography-Full--Body%20Ed25519%20%2B%20HMAC-blue)](https://www.eliteauth.online/api/public-key)
[![SDK Manifest](https://img.shields.io/badge/SDK%20Version-v6.0.0-38bdf8)](https://www.eliteauth.online/api/sdk/manifest)

Official single-file open-source client SDKs and integration examples for **[ELITE AUTH](https://www.eliteauth.online)** — a high-assurance software licensing, hardware-locked authentication, and KeyAuth-compatible platform powered by **Full-Body Canonical JSON RFC 8032 Ed25519**, **Anti-Modification Core Self-Attestation (`shield_mask` + `shield_proof`)**, **Zero-Secret Mode**, and **4-Cluster MongoDB Atlas HA**.

- **Website:** https://www.eliteauth.online
- **Live Platform Status & 4-Cluster HA Telemetry:** https://www.eliteauth.online/status
- **Live Cryptographic Security Spec:** https://www.eliteauth.online/security
- **Live Server Ed25519 Public Key JSON:** https://www.eliteauth.online/api/public-key
- **Live SDK Manifest & Version Gate:** https://www.eliteauth.online/api/sdk/manifest

---

## Direct Single-File SDK Downloads (Latest v6.0.0)

| Language | File in Repo | Direct Server Download | Example | Dependencies |
| :--- | :--- | :--- | :--- | :--- |
| **C++ (C++17)** | [`sdks/cpp/KeyAuth.hpp`](sdks/cpp/KeyAuth.hpp) | [Download KeyAuth.hpp](https://www.eliteauth.online/api/sdk/public/cpp) | [`cpp/example_main.cpp`](cpp/example_main.cpp) | **Zero** on Windows (`winhttp.lib`, `crypt32.lib`, `ws2_32.lib`) |
| **Python 3.8+** | [`sdks/python/elite.py`](sdks/python/elite.py) | [Download elite.py](https://www.eliteauth.online/api/sdk/public/python) | [`python/example.py`](python/example.py) | `requests` |
| **C# (.NET 4.6+ / .NET 6–9)** | [`sdks/csharp/KeyAuth.cs`](sdks/csharp/KeyAuth.cs) | [Download KeyAuth.cs](https://www.eliteauth.online/api/sdk/public/csharp) | [`csharp/Example.cs`](csharp/Example.cs) | Built-in .NET (`System.Numerics`) |
| **Java 11+** | [`sdks/java/Elite.java`](sdks/java/Elite.java) | [Download Elite.java](https://www.eliteauth.online/api/sdk/public/java) | [`java/Example.java`](java/Example.java) | **Zero** external JARs |
| **Lua 5.1–5.4 / LuaJIT** | [`sdks/lua/elite.lua`](sdks/lua/elite.lua) | [Download elite.lua](https://www.eliteauth.online/api/sdk/public/lua) | [`lua/example.lua`](lua/example.lua) | `luasocket` / `luasec` |
| **PowerShell 5.1 / 7+** | [`sdks/powershell/Elite.psm1`](sdks/powershell/Elite.psm1) | [Download Elite.psm1](https://www.eliteauth.online/api/sdk/public/powershell) | [`powershell/example.ps1`](powershell/example.ps1) | Built-in Windows PowerShell |

> Tip: For pre-filled `name`, `ownerid`, and XOR-masked `app_secret`, generate a personalized SDK inside **Dashboard -> SDKs & Loaders** at https://www.eliteauth.online/dashboard.

---

## Why ELITE SHIELD v6.0?

| Capability | Official KeyAuth | AuthLX (v3) | **ELITE AUTH (SHIELD v6.0)** |
| :--- | :---: | :---: | :---: |
| **Full-Body Canonical JSON Ed25519 Signing** | Yes | Yes | **Yes — Dual Ed25519 + HMAC-SHA256** |
| **SDK Anti-Modification Seal & Outdated SDK Block** | No | No | **Yes — Self-Attestation (`shield_mask` / `shield_proof` + Core SHA-256)** |
| **Zero-Secret Mode (No Secret in Binary)** | Partial | Yes | **Yes (Full-Body Ed25519)** |
| **Single-Header Zero-Dependency Windows C++ SDK** | No (libcurl) | Multi-file + `nlohmann::json` | **1 Header (Native WinHTTP + RFC 8259 JSON + Ed25519 + `ELITE_CRYPT`)** |
| **Pre-Init Chain-Aware TLS Pinning + Host Locking** | Basic TLS | `init()` runs before pinning | **Pre-Init `SecurityConfig` before `init()`** |
| **Verified Auto-Updater (HTTPS + Pin + No-Redir + SHA-256)** | URL only | Unpinned, no SHA-256 | **HTTPS-Only + Pinning + No-Redirect + Mandatory SHA-256 + `.old` cleanup** |
| **Server-Side Signed File Download (`download`)** | Yes | Limited | **Yes (Ed25519-signed hex + SHA-256 check)** |
| **Server-Side Hidden Webhook Proxy (`webhook`)** | Yes | No | **Yes (SSRF-guarded proxy — URL never touches `.exe`)** |
| **Zero-False-Positive Configurable Anti-Crack** | Basic | Startup check only | **14-layer shield (`ExitOnly` safe default / `CallbackOnly` / `AutoBlacklist`)** |

---

## Security & Audits

Read the full cryptographic protocol specification, threat model, and verification instructions in **[`SECURITY.md`](SECURITY.md)**.
