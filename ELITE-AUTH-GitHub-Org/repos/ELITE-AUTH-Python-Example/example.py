"""ELITE AUTH Python Example — ELITE SHIELD v5.1"""
from elite import api

def main():
    elite = api(
        name="YourAppName",
        ownerid="YOUR10CHAR",
        version="1.0.0",
        base_url="https://www.eliteauth.online",
    )
    elite.set_allowed_hosts(["www.eliteauth.online"])
    elite.set_anti_crack_action("exit_only")  # Safe default

    elite.init()
    if not elite.response.success:
        raise SystemExit(f"Init failed: {elite.response.message}")

    print("Security status:", elite.get_security_status())

    upd = elite.check_update()
    if upd["update_available"]:
        print(f"Update available: v{upd['latest_version']} | SHA-256: {upd['file_hash']}")

    username = input("Username: ").strip()
    password = input("Password: ").strip()
    elite.login(username, password)
    if not elite.response.success:
        raise SystemExit(f"Login failed: {elite.response.message}")

    print(f"Logged in as {elite.user_data.username} | Blacklisted: {elite.checkblacklist()}")
    elite.set_user_var("last_mode", "v5.1")
    print("Cloud user var:", elite.get_user_var("last_mode"))
    elite.fetchStats()
    print("App stats:", elite.app_data.numUsers, "users,", elite.app_data.numKeys, "keys")
    elite.log("Python client authenticated")

if __name__ == "__main__":
    main()
