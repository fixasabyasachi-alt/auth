// ELITE AUTH Java 11+ Example — ELITE SHIELD v5.1 (Zero External JARs)
import elite.auth.api;
import java.util.List;
import java.util.Scanner;

public class Example {
    public static void main(String[] args) {
        api elite = new api("YourAppName", "YOUR10CHAR", "1.0.0", "https://www.eliteauth.online");
        elite.setAllowedHosts(List.of("www.eliteauth.online"));
        elite.setAntiCrackAutoBlacklist(false);
        elite.init();

        if (!elite.response.success) {
            System.err.println("Init failed: " + elite.response.message);
            return;
        }

        Scanner sc = new Scanner(System.in);
        System.out.print("Username: ");
        String user = sc.nextLine();
        System.out.print("Password: ");
        String pass = sc.nextLine();

        elite.login(user, pass);
        if (!elite.response.success) {
            System.err.println("Login failed: " + elite.response.message);
            return;
        }

        System.out.println("Logged in: " + elite.user_data.username);
        elite.set_user_var("profile", "default");
        System.out.println("User Var: " + elite.get_user_var("profile"));
        elite.fetchStats();
        System.out.println("Users: " + elite.app_data.numUsers);
    }
}
