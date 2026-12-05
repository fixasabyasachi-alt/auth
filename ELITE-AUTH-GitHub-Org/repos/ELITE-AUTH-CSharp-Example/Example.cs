// ELITE AUTH C# Example — ELITE SHIELD v5.1
using System;
using Elite.Auth;

class Program
{
    static void Main()
    {
        var elite = new api(
            name: "YourAppName",
            ownerid: "YOUR10CHAR",
            version: "1.0.0",
            secret: "", // Uses XOR-masked embedded secret
            apiUrl: "https://www.eliteauth.online/"
        );

        elite.SetAllowedHosts(new[] { "www.eliteauth.online" });
        elite.SetAntiCrackAutoBlacklist(false); // Safe default
        elite.init();
        if (!elite.response.success)
        {
            Console.WriteLine("Init failed: " + elite.response.message);
            return;
        }

        Console.Write("Username: ");
        string user = Console.ReadLine();
        Console.Write("Password: ");
        string pass = Console.ReadLine();

        elite.login(user, pass);
        if (!elite.response.success)
        {
            Console.WriteLine("Login failed: " + elite.response.message);
            return;
        }

        Console.WriteLine("Authenticated: " + elite.user_data.username);
        elite.set_user_var("cfg", "enabled");
        Console.WriteLine("User Var: " + elite.get_user_var("cfg"));
        elite.fetchStats();
        Console.WriteLine("App Users: " + elite.app_data.numUsers);
    }
}
