-- ELITE AUTH Lua Example — ELITE SHIELD v5.1
local Elite = require("elite")

local client = Elite.new("https://www.eliteauth.online")
client:set_allowed_hosts({ "www.eliteauth.online" })
client:init("YourAppName", "YOUR10CHAR", "1.0.0")

if not client.response.success then
    error("Init failed: " .. tostring(client.response.message))
end

client:login("demo_user", "demo_pass")
if client.response.success then
    print("Authenticated:", client.user_data.username)
    client:set_user_var("cfg", "v5.1")
    print("User var:", client:get_user_var("cfg"))
    client:fetchStats()
    print("App users:", client.app_data.numUsers)
end
