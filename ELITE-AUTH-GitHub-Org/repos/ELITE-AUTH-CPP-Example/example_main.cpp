// ELITE AUTH C++17 Example — ELITE SHIELD v5.1
// Compile on Windows (Zero External Dependencies — NO libcurl / NO OpenSSL / NO vcpkg):
//   MSVC:  cl /EHsc /std:c++17 example_main.cpp winhttp.lib crypt32.lib ws2_32.lib advapi32.lib shell32.lib
//   MinGW: g++ -std=c++17 example_main.cpp -o loader.exe -lwinhttp -lcrypt32 -lws2_32 -ladvapi32 -lshell32

#include <iostream>
#include "KeyAuth.hpp"

int main() {
    // 1. Configure pre-init security BEFORE init() runs (Host Lock + Optional Cert Pin + Safe Policy)
    KeyAuth::SecurityConfig sec;
    sec.allowedHosts = { "www.eliteauth.online" };
    sec.antiCrackEnabled = true;
    sec.antiCrackAction = KeyAuth::AntiCrackAction::ExitOnly; // Safe default (zero false-positive bans)
    sec.enableWindowScan = false;
    // sec.pinnedCertHashes = { "<your_ca_or_leaf_sha256_hex>" };

    KeyAuth::api elite(
        ELITE_CRYPT("YourAppName"),
        ELITE_CRYPT("YOUR10CHAR"),
        ELITE_CRYPT("1.0.0"),
        ELITE_CRYPT("https://www.eliteauth.online"),
        "",   // Leave empty to use per-download XOR-masked embedded secret (or call enableZeroSecretMode())
        sec
    );

    elite.setLogCallback([](const std::string& level, const std::string& msg) {
        std::cout << "[" << level << "] " << msg << "\n";
    });

    try {
        elite.init();
        if (!elite.response.success) {
            std::cerr << "Init failed: " << elite.response.message << "\n";
            return 1;
        }

        // Print accurate cryptographic security telemetry
        auto st = elite.getSecurityStatus();
        std::cout << "Protection: " << st.protectionVersion
                  << " | Full-Body Ed25519: " << (st.ed25519FullBodyActive ? "ON" : "OFF")
                  << " | Zero-Secret Mode: " << (st.zeroSecretMode ? "ON" : "OFF") << "\n";

        // 2. Check for verified SHA-256 auto-updates
        auto upd = elite.check_update();
        if (upd.updateAvailable && !upd.fileHash.empty()) {
            std::cout << "Updating to v" << upd.latestVersion << "...\n";
            elite.perform_update(upd); // HTTPS-only + pinned + no-redirect + SHA-256 verified!
        }

        // 3. Authenticate user (Full-Body Ed25519 + HMAC verified)
        std::string user, pass;
        std::cout << "Username: "; std::cin >> user;
        std::cout << "Password: "; std::cin >> pass;
        elite.login(user, pass);
        if (!elite.response.success) {
            std::cerr << "Login failed: " << elite.response.message << "\n";
            return 1;
        }
        std::cout << "Welcome " << elite.user_data.username
                  << " | Days left: " << elite.expirydaysleft("days", 0) << "\n";

        // 4. Server-side features (secrets/payloads never hardcoded in .exe)
        elite.set_user_var("theme", "crimson");
        std::cout << "Cloud Var: " << elite.get_user_var("theme") << "\n";
        elite.fetchStats();
        std::cout << "Total App Users: " << elite.app_data.numUsers << "\n";

        // Optional: Download Ed25519-signed + SHA-256 verified payload bytes
        // auto payloadBytes = elite.download("YOUR_FILE_ID");

        // Optional: Trigger hidden server-side webhook proxy (URL never in .exe)
        // std::string whResp = elite.webhook("1", "", "{\"event\":\"login\"}", "application/json");

        elite.log("Loader session started cleanly");
    } catch (const std::exception& ex) {
        std::cerr << "Error: " << ex.what() << "\n";
        return 1;
    }
    return 0; // ~api() cleanly joins watchdog thread and closes RAII WinHTTP session
}
