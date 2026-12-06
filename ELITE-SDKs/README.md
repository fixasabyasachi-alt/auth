<div align="center">
  <a href="https://www.eliteauth.online">
    <img src="assets/elite-auth-avatar.png" width="96" height="96" alt="ELITE-AUTH Logo" />
  </a>
  <h1>ELITE-AUTH — Official Open-Source Client SDKs</h1>
</div>

---

<div align="center">

[![Website](https://img.shields.io/badge/WEBSITE-ELITEAUTH.ONLINE-ef233c?style=for-the-badge&logo=googlechrome&logoColor=white)](https://www.eliteauth.online)
[![Discord](https://img.shields.io/badge/DISCORD-JOIN_ELITE_AUTH-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/FaGsjCRHfZ)
[![Security Spec](https://img.shields.io/badge/ELITE_SHIELD-V6.0-b91c1c?style=for-the-badge)](https://www.eliteauth.online/security)
[![Live Status](https://img.shields.io/badge/STATUS-4--CLUSTER_HA_ONLINE-22c55e?style=for-the-badge)](https://www.eliteauth.online/status)
[![SDK Manifest](https://img.shields.io/badge/SDK_VERSION-V6.0.0-38bdf8?style=for-the-badge)](https://www.eliteauth.online/api/sdk/manifest)

</div>

Official single-file open-source client SDKs and examples for **[ELITE AUTH](https://www.eliteauth.online)** — featuring **Full-Body Canonical JSON RFC 8032 Ed25519**, **Anti-Modification Core Self-Attestation (`shield_mask` + `shield_proof` + Core SHA-256)**, **Zero-Secret Mode**, and **KeyAuth 1.3 drop-in compatibility**.

---

### Direct Single-File SDK Downloads (Latest v6.0.0)

| Language | File in Repo | Direct Server Download | Example | Dependencies |
| :--- | :--- | :--- | :--- | :--- |
| **C++ (C++17)** | [`sdks/cpp/KeyAuth.hpp`](sdks/cpp/KeyAuth.hpp) | [Download KeyAuth.hpp](https://www.eliteauth.online/api/sdk/public/cpp) | [`cpp/example_main.cpp`](cpp/example_main.cpp) | **Zero** on Windows (`winhttp.lib`, `crypt32.lib`, `ws2_32.lib`) |
| **Python 3.8+** | [`sdks/python/elite.py`](sdks/python/elite.py) | [Download elite.py](https://www.eliteauth.online/api/sdk/public/python) | [`python/example.py`](python/example.py) | `requests` |
| **C# (.NET 4.6+ / .NET 8)** | [`sdks/csharp/KeyAuth.cs`](sdks/csharp/KeyAuth.cs) | [Download KeyAuth.cs](https://www.eliteauth.online/api/sdk/public/csharp) | [`csharp/Example.cs`](csharp/Example.cs) | Built-in .NET (`System.Numerics`) |
| **Java 11+** | [`sdks/java/Elite.java`](sdks/java/Elite.java) | [Download Elite.java](https://www.eliteauth.online/api/sdk/public/java) | [`java/Example.java`](java/Example.java) | **Zero** external JARs |
| **Lua 5.1–5.4 / LuaJIT** | [`sdks/lua/elite.lua`](sdks/lua/elite.lua) | [Download elite.lua](https://www.eliteauth.online/api/sdk/public/lua) | [`lua/example.lua`](lua/example.lua) | `luasocket` / `luasec` |
| **PowerShell 5.1 / 7+** | [`sdks/powershell/Elite.psm1`](sdks/powershell/Elite.psm1) | [Download Elite.psm1](https://www.eliteauth.online/api/sdk/public/powershell) | [`powershell/example.ps1`](powershell/example.ps1) | Built-in Windows PowerShell |

---

### Security & Audits

Read the full cryptographic protocol specification, threat model, and verification instructions in **[`SECURITY.md`](SECURITY.md)**.
