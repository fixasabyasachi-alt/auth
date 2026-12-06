<div align="center">
  <a href="https://www.eliteauth.online">
    <img src="static/img/elite-auth-logo-avatar.png" width="96" height="96" alt="ELITE-AUTH Logo" />
  </a>
  <h1>ELITE-AUTH</h1>
</div>

---

<div align="center">

[![Website](https://img.shields.io/badge/WEBSITE-ELITEAUTH.ONLINE-ef233c?style=for-the-badge&logo=googlechrome&logoColor=white)](https://www.eliteauth.online)
[![Discord](https://img.shields.io/badge/DISCORD-JOIN_ELITE_AUTH-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/FaGsjCRHfZ)
[![Docs & SDKs](https://img.shields.io/badge/DOCS_%26_SDKS-VIEW_GUIDES-ef233c?style=for-the-badge&logo=gitbook&logoColor=white)](https://www.eliteauth.online/docs)
[![Security](https://img.shields.io/badge/SECURITY-ELITE_SHIELD_V6.0-b91c1c?style=for-the-badge&logo=letsencrypt&logoColor=white)](https://www.eliteauth.online/security)
[![Status](https://img.shields.io/badge/STATUS-4--CLUSTER_HA_ONLINE-22c55e?style=for-the-badge&logo=statuspage&logoColor=white)](https://www.eliteauth.online/status)

</div>

<p align="center">
  ELITE-AUTH gives developers a fast, reliable way to add <strong>authentication</strong>, <strong>licensing</strong>, and <strong>anti-tamper protection</strong> to any project — backed by Full-Body Ed25519 signing and zero-dependency v6.0 SDKs in the languages you already use.
</p>

---

### 📋 Contents

- [Features](#-features)
- [Client SDKs](#-client-sdks)
- [Automation & Bots](#-automation--bots)
- [Security & Audits](#-security--audits)
- [Connect With Us](#-connect-with-us)

---

### ✨ Features

- 🔐 **Secure by Design** — Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 signing keeps credentials, expiry, variables, and updates unforgeable.
- ⚡ **High Performance SDKs** — Lightweight single-file libraries built for speed in C++, Python, C#, Java, Lua, and PowerShell with zero external bloat.
- 🛡️ **Anti-Modification Core Seal** — ELITE SHIELD v6.0 self-attestation (`shield_mask`, `shield_proof`, and `<ELITE_SHIELD_CORE>` SHA-256 verification) blocks stripped or AI-modified SDKs and outdated client builds.
- 📜 **Licensing & User Management** — Manage license keys, HWID locks, global blacklists, cloud variables, webhooks, and team access from one dashboard.
- 🧩 **Plug-and-Play Integration** — Drop a single SDK into your project with KeyAuth 1.3 compatibility and you're authenticating in minutes.

---

### 📦 Client SDKs (`ELITE SHIELD v6.0`)

| Language | SDK File | Direct Server Download | Source & Example |
| :--- | :--- | :--- | :--- |
| **C++ (C++17 / WinHTTP)** | `KeyAuth.hpp` | [Download C++ v6.0](https://www.eliteauth.online/api/sdk/public/cpp) | [`ELITE-SDKs/sdks/cpp/KeyAuth.hpp`](ELITE-SDKs/sdks/cpp/KeyAuth.hpp) · [`example_main.cpp`](ELITE-SDKs/cpp/example_main.cpp) |
| **Python 3.8+** | `elite.py` | [Download Python v6.0](https://www.eliteauth.online/api/sdk/public/python) | [`ELITE-SDKs/sdks/python/elite.py`](ELITE-SDKs/sdks/python/elite.py) · [`example.py`](ELITE-SDKs/python/example.py) |
| **C# (.NET 4.6+ / .NET 8)** | `KeyAuth.cs` | [Download C# v6.0](https://www.eliteauth.online/api/sdk/public/csharp) | [`ELITE-SDKs/sdks/csharp/KeyAuth.cs`](ELITE-SDKs/sdks/csharp/KeyAuth.cs) · [`Example.cs`](ELITE-SDKs/csharp/Example.cs) |
| **Java 11+** | `Elite.java` | [Download Java v6.0](https://www.eliteauth.online/api/sdk/public/java) | [`ELITE-SDKs/sdks/java/Elite.java`](ELITE-SDKs/sdks/java/Elite.java) · [`Example.java`](ELITE-SDKs/java/Example.java) |
| **Lua 5.1–5.4 / LuaJIT** | `elite.lua` | [Download Lua v6.0](https://www.eliteauth.online/api/sdk/public/lua) | [`ELITE-SDKs/sdks/lua/elite.lua`](ELITE-SDKs/sdks/lua/elite.lua) · [`example.lua`](ELITE-SDKs/lua/example.lua) |
| **PowerShell 5.1 / 7+** | `Elite.psm1` | [Download PowerShell v6.0](https://www.eliteauth.online/api/sdk/public/powershell) | [`ELITE-SDKs/sdks/powershell/Elite.psm1`](ELITE-SDKs/sdks/powershell/Elite.psm1) · [`example.ps1`](ELITE-SDKs/powershell/example.ps1) |

> Need pre-filled credentials? Generate a ready-to-compile SDK with your **App ID**, **Owner ID**, **XOR-masked secret**, and **Server Ed25519 Public Key** inside **Dashboard -> SDKs & Loaders** at [https://www.eliteauth.online/dashboard](https://www.eliteauth.online/dashboard).

---

### 🤖 Automation & Bots

- **Discord & Telegram Manager Bots** — Generate license keys, reset HWIDs, inspect user sessions, and manage applications straight from chat.
- **Hidden Server-Side Webhooks (`webhook`)** — Trigger Discord/API notifications through our SSRF-guarded proxy so webhook URLs never appear inside your binary.
- **Signed File Delivery (`download`)** — Serve Ed25519-signed hex payloads with mandatory client-side SHA-256 verification.

---

### 🔒 Security & Audits

- **Live Cryptographic Architecture:** [https://www.eliteauth.online/security](https://www.eliteauth.online/security)
- **Live Server Ed25519 Public Key:** [https://www.eliteauth.online/api/public-key](https://www.eliteauth.online/api/public-key)
- **Live SDK Manifest & Version Gate:** [https://www.eliteauth.online/api/sdk/manifest](https://www.eliteauth.online/api/sdk/manifest)
- **Full Security Specification:** [`ELITE-SDKs/SECURITY.md`](ELITE-SDKs/SECURITY.md)

---

### 🌐 Connect With Us

- **Official Website:** [https://www.eliteauth.online](https://www.eliteauth.online)
- **Official Discord Server:** [https://discord.gg/FaGsjCRHfZ](https://discord.gg/FaGsjCRHfZ) *(Free 6-Month Seller Plan verification + Official Bot support)*
- **Live Uptime & MongoDB HA Status:** [https://www.eliteauth.online/status](https://www.eliteauth.online/status)
- **API & SDK Documentation:** [https://www.eliteauth.online/docs](https://www.eliteauth.online/docs)
- **Dedicated `ELITE-AUTH` GitHub Org Publisher Kit:** [`ELITE-AUTH-GitHub-Org/`](ELITE-AUTH-GitHub-Org/)
