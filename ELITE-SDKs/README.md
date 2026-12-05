# ELITE AUTH — Official Open-Source Client SDKs (`ELITE SHIELD v5.1`)

[![Live Status](https://img.shields.io/badge/Status-Operational-22c55e)](https://www.eliteauth.online/status)
[![Security Spec](https://img.shields.io/badge/ELITE%20SHIELD-v5.1-ef4444)](https://www.eliteauth.online/security)
[![Ed25519](https://img.shields.io/badge/Cryptography-Full--Body%20Ed25519%20%2B%20HMAC-blue)](https://www.eliteauth.online/api/public-key)

Official single-file client SDKs and examples for **[ELITE AUTH](https://www.eliteauth.online)** — a high-assurance licensing and authentication platform with **Full-Body Canonical JSON RFC 8032 Ed25519** response signing, **Zero-Secret Mode**, **KeyAuth 1.3 drop-in compatibility**, and **zero external dependencies**.

- **Live Platform Status & 4-Cluster HA Telemetry:** https://www.eliteauth.online/status
- **Live Cryptographic Security Spec:** https://www.eliteauth.online/security
- **Live Server Ed25519 Public Key JSON:** https://www.eliteauth.online/api/public-key
- **Machine-Readable Security Spec:** https://www.eliteauth.online/api/security-spec

---

## Why ELITE SHIELD v5.1?

| Capability | Official KeyAuth | AuthLX (v3) | **ELITE AUTH (v5.1)** |
| :--- | :---: | :---: | :---: |
| **Full-Body Canonical JSON Ed25519 Signing** | Yes | Yes | **Yes — Dual Ed25519 + HMAC-SHA256** |
| **Zero-Secret Mode (No Secret in Binary)** | Partial | Yes | **Yes (Full-Body Ed25519)** |
| **Single-Header Zero-Dependency Windows C++ SDK** | No (libcurl) | Multi-file + `nlohmann::json` | **1 Header (Native WinHTTP + RFC 8259 JSON + Ed25519 + `ELITE_CRYPT`)** |
| **Pre-Init Chain-Aware TLS Pinning + Host Locking** | Basic TLS | `init()` runs before pinning | **Pre-Init `SecurityConfig` before `init()`** |
| **Verified Auto-Updater (HTTPS + Pin + No-Redir + SHA-256)** | URL only | Unpinned, no SHA-256 | **HTTPS-Only + Pinning + No-Redirect + Mandatory SHA-256 + `.old` cleanup** |
| **Server-Side Signed File Download (`download`)** | Yes | Limited | **Yes (Ed25519-signed hex + SHA-256 check)** |
| **Server-Side Hidden Webhook Proxy (`webhook`)** | Yes | No | **Yes (SSRF-guarded proxy — URL never touches `.exe`)** |
| **RAII WinHTTP Reuse + Joinable Watchdog (Zero UAF)** | N/A | Yes | **Yes (non-copyable RAII + CV-joinable thread)** |
| **Zero-False-Positive Configurable Anti-Crack** | Basic | Startup check only | **14-layer shield (`ExitOnly` safe default / `CallbackOnly` / `AutoBlacklist`)** |

---

## Supported Languages (Download Pre-Configured From Your Dashboard)

Download your pre-configured single-file SDK (with your App ID, Owner ID, XOR-masked secret, and live Server Ed25519 Public Key baked in) from **Dashboard -> SDKs & Loaders**, then drop it next to the examples below:

| Language | SDK File | Example | Dependencies |
| :--- | :--- | :--- | :--- |
| **C++ (C++17)** | `KeyAuth.hpp` | [`cpp/example_main.cpp`](cpp/example_main.cpp) | **Zero** on Windows (`winhttp.lib`, `crypt32.lib`, `ws2_32.lib`) |
| **Python 3.8+** | `elite.py` | [`python/example.py`](python/example.py) | `requests` |
| **C# (.NET 4.6+ / .NET 6–9)** | `KeyAuth.cs` | [`csharp/Example.cs`](csharp/Example.cs) | Built-in .NET (`System.Numerics`) |
| **Java 11+** | `Elite.java` | [`java/Example.java`](java/Example.java) | **Zero** external JARs |
| **Lua 5.1–5.4 / LuaJIT** | `elite.lua` | [`lua/example.lua`](lua/example.lua) | `luasocket` / `luasec` |
| **PowerShell 5.1 / 7+** | `Elite.psm1` | [`powershell/example.ps1`](powershell/example.ps1) | Built-in Windows PowerShell |

---

## Security & Audits

Read the full cryptographic protocol specification, threat model, and verification instructions in **[`SECURITY.md`](SECURITY.md)**.
