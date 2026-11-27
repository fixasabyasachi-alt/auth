function renderApi() {
  const baseUrl = getPanelConfig().baseUrl || window.location.origin;

  document.getElementById('content').innerHTML = `
    <div class="card" style="margin-bottom:18px">
      <div class="card-header">
        <div>
          <div class="card-title">Syndex.cs — C# SDK</div>
          <div class="card-sub">Drop-in replacement for KeyAuth. Copy Syndex.cs into your project and start authenticating.</div>
        </div>
        <button class="btn btn-primary btn-sm" onclick="downloadSyndexCs()">⬇ Download Syndex.cs</button>
      </div>
      <div class="card-body" style="padding:0">
        <div style="background:var(--bg3);border-top:1px solid var(--border);padding:12px 18px;font-size:11px;color:var(--muted);display:flex;gap:24px;flex-wrap:wrap">
          <span>📦 Namespace: <code style="color:var(--text)">Syndex.Auth</code></span>
          <span>🔗 Server: <code style="color:var(--accent)">${escapeHtml(baseUrl)}</code></span>
          <span>✅ KeyAuth compatible</span>
        </div>

        <!-- Quick start -->
        <div style="padding:18px 20px;border-bottom:1px solid var(--border)">
          <div style="font-size:12px;font-weight:700;color:var(--text);margin-bottom:10px;letter-spacing:.5px">QUICK START</div>
          <pre style="background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:14px;font-size:12px;line-height:1.7;color:#abb2bf;overflow-x:auto;font-family:var(--mono)"><span style="color:#c678dd">using</span> <span style="color:#e5c07b">Syndex</span>.<span style="color:#e5c07b">Auth</span>;

<span style="color:#61afef">var</span> app = <span style="color:#c678dd">new</span> <span style="color:#e5c07b">api</span>(
    name:    <span style="color:#98c379">"YourAppName"</span>,
    ownerid: <span style="color:#98c379">"XXXXXXXXXX"</span>,   <span style="color:#5c6370">// 10-char Owner ID</span>
    version: <span style="color:#98c379">"1.0"</span>
);

app.init();   <span style="color:#5c6370">// Must call first</span>

<span style="color:#5c6370">// Login</span>
app.login(<span style="color:#98c379">"username"</span>, <span style="color:#98c379">"password"</span>);
<span style="color:#c678dd">if</span> (app.response.success) {
    <span style="color:#61afef">Console</span>.WriteLine(<span style="color:#98c379">"Logged in: "</span> + app.user_data.username);
}

<span style="color:#5c6370">// Register with license key</span>
app.register(<span style="color:#98c379">"username"</span>, <span style="color:#98c379">"password"</span>, <span style="color:#98c379">"SDX-XXXXX-XXXXX-XXXXX-XXXXX"</span>);

<span style="color:#5c6370">// Logout</span>
app.logout();</pre>
        </div>

        <!-- Methods table -->
        <div style="padding:18px 20px">
          <div style="font-size:12px;font-weight:700;color:var(--text);margin-bottom:12px;letter-spacing:.5px">METHODS</div>
          <table class="users-table">
            <thead><tr><th>Method</th><th>Parameters</th><th>Description</th></tr></thead>
            <tbody>
              <tr><td><code style="color:var(--accent);font-family:var(--mono)">init()</code></td><td style="color:var(--muted)">—</td><td>Initialize app session. Call before anything else.</td></tr>
              <tr><td><code style="color:var(--accent);font-family:var(--mono)">login(user, pass)</code></td><td style="color:var(--muted)">username, password</td><td>Authenticate user. HWID auto-detected from Windows SID.</td></tr>
              <tr><td><code style="color:var(--accent);font-family:var(--mono)">register(user, pass, key)</code></td><td style="color:var(--muted)">username, password, license key</td><td>Register new user with SDX-XXXXX license key.</td></tr>
              <tr><td><code style="color:var(--accent);font-family:var(--mono)">logout()</code></td><td style="color:var(--muted)">—</td><td>End the current session.</td></tr>
              <tr><td><code style="color:var(--accent);font-family:var(--mono)">expirydaysleft(type, sub)</code></td><td style="color:var(--muted)">"days"/"months"/"hours", subIndex</td><td>Get days left on subscription.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- POST / endpoint docs -->
    <div class="card" style="margin-bottom:18px">
      <div class="card-header">
        <div class="card-title">KeyAuth-Compatible REST API</div>
        <span class="badge badge-green">POST /</span>
      </div>
      <div class="card-body">
        <p style="font-size:12px;color:var(--muted);margin-bottom:16px">
          Send <code style="background:var(--bg3);padding:1px 6px;border-radius:4px">application/x-www-form-urlencoded</code> POST to <code style="background:var(--bg3);padding:1px 6px;border-radius:4px;color:var(--accent)">${escapeHtml(baseUrl)}/</code>
        </p>
        ${[
          { type:'init',     fields:'type, name, ownerid, ver',                    desc:'Initialize session. Returns sessionid + appinfo.' },
          { type:'login',    fields:'type, name, ownerid, username, pass, hwid',   desc:'Authenticate user. Returns user info + subscription.' },
          { type:'register', fields:'type, name, ownerid, username, pass, key, hwid', desc:'Register with license key. Marks key as used.' },
          { type:'logout',   fields:'type, name, ownerid, sessionid',              desc:'End session.' },
        ].map(e => `
          <div style="padding:12px 0;border-bottom:1px solid var(--border)">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:5px">
              <span class="badge badge-gold" style="font-family:var(--mono)">${e.type}</span>
              <span style="font-size:11px;color:var(--muted);font-family:var(--mono)">${e.fields}</span>
            </div>
            <p style="font-size:12px;color:var(--muted)">${e.desc}</p>
          </div>`).join('')}

        <div style="margin-top:16px;background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:14px;font-family:var(--mono);font-size:12px;line-height:1.9;color:var(--text)">
          <div><span style="color:var(--accent-text,#ff6b6b)">// Example response (login success)</span></div>
          <div>{</div>
          <div style="padding-left:20px">
            <span style="color:#e5c07b">"success"</span>: <span style="color:#56b6c2">true</span>,<br/>
            <span style="color:#e5c07b">"message"</span>: <span style="color:#98c379">"Login successful"</span>,<br/>
            <span style="color:#e5c07b">"ownerid"</span>: <span style="color:#98c379">"XXXXXXXXXX"</span>,<br/>
            <span style="color:#e5c07b">"info"</span>: {<br/>
            <span style="padding-left:20px"><span style="color:#e5c07b">"username"</span>: <span style="color:#98c379">"player1"</span>,</span><br/>
            <span style="padding-left:20px"><span style="color:#e5c07b">"hwid"</span>: <span style="color:#98c379">"S-1-5-..."</span>,</span><br/>
            <span style="padding-left:20px"><span style="color:#e5c07b">"subscriptions"</span>: [{<span style="color:#e5c07b">"expiry"</span>: <span style="color:#98c379">"1750000000"</span>}]</span><br/>
            }
          </div>
          <div>}</div>
        </div>
      </div>
    </div>

    <!-- UID API docs -->
    <div class="card">
      <div class="card-header"><div class="card-title">UID Bypass API</div></div>
      <div class="card-body" style="padding:0">
        ${[
          {method:'GET',  path:'/api/uid/list',   desc:'List all registered UIDs', auth:'API Key'},
          {method:'POST', path:'/api/uid/add',    desc:'Add a UID', body:'{"uid":"...","days":30,"bluestack":true}', auth:'API Key'},
          {method:'POST', path:'/api/uid/remove', desc:'Remove a UID', body:'{"uid":"..."}', auth:'API Key'},
        ].map(e => `
          <div style="padding:14px 20px;border-bottom:1px solid var(--border)">
            <div style="display:flex;align-items:center;gap:10px;margin-bottom:5px">
              <span class="badge ${e.method==='GET'?'badge-green':'badge-gold'}" style="font-family:var(--mono)">${e.method}</span>
              <code style="font-family:var(--mono);font-size:13px;color:var(--text)">${e.path}</code>
              <span class="badge badge-muted" style="margin-left:auto">${e.auth}</span>
            </div>
            <p style="font-size:12px;color:var(--muted)">${e.desc}</p>
            ${e.body ? `<code style="display:block;margin-top:6px;font-size:11px;color:var(--muted);font-family:var(--mono);background:var(--bg);padding:6px 10px;border-radius:6px;border:1px solid var(--border)">${e.body}</code>` : ''}
          </div>`).join('')}
      </div>
    </div>
  `;
}

function downloadSyndexCs() {
  const baseUrl = getPanelConfig().baseUrl || window.location.origin;

  // Get owner info for pre-filling
  apiFetch('/api/auth/me').then(me => {
    const ownerNote = me.success && me.user ? `// Your Owner ID: ${me.user.display_name || me.user.username}` : '';

    const code = `// =====================================================
// Syndex.cs — SYNDEX Auth SDK
// Drop-in replacement for KeyAuth
// Usage: using Syndex.Auth;
// Server: ${baseUrl}
${ownerNote}
// =====================================================

using System;
using System.Security.Cryptography;
using System.Collections.Specialized;
using System.Text;
using System.Net;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Diagnostics;
using System.Security.Principal;
using System.Collections.Generic;
using System.Security.Cryptography.X509Certificates;
using System.Net.Security;
using System.Threading;
using System.Runtime.InteropServices;

namespace Syndex.Auth
{
    public class api
    {
        // ── Win32 Imports ──────────────────────────────────
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool TerminateProcess(IntPtr hProcess, uint uExitCode);
        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern IntPtr GetCurrentProcess();
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalAddAtom(string lpString);
        [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern ushort GlobalFindAtom(string lpString);

        public string name, ownerid, version, seed;

        /// <summary>Initialize SYNDEX app credentials</summary>
        public api(string name, string ownerid, string version)
        {
            if (ownerid.Length != 10)
            {
                error("Invalid OwnerID. Must be exactly 10 characters.");
                TerminateProcess(GetCurrentProcess(), 1);
            }
            this.name = name;
            this.ownerid = ownerid;
            this.version = version;
        }

        // ── Structures ─────────────────────────────────────
        [DataContract]
        private class ResponseStruct
        {
            [DataMember] public bool success { get; set; }
            [DataMember] public string sessionid { get; set; }
            [DataMember] public string message { get; set; }
            [DataMember] public string ownerid { get; set; }
            [DataMember] public string download { get; set; }
            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public UserDataStruct info { get; set; }
            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public AppDataStruct appinfo { get; set; }
        }

        [DataContract]
        private class UserDataStruct
        {
            [DataMember] public string username   { get; set; }
            [DataMember] public string ip         { get; set; }
            [DataMember] public string hwid       { get; set; }
            [DataMember] public string createdate { get; set; }
            [DataMember] public string lastlogin  { get; set; }
            [DataMember] public List<SubscriptionData> subscriptions { get; set; }
        }

        [DataContract]
        private class AppDataStruct
        {
            [DataMember] public string numUsers       { get; set; }
            [DataMember] public string numOnlineUsers { get; set; }
            [DataMember] public string numKeys        { get; set; }
            [DataMember] public string version        { get; set; }
            [DataMember] public string customerPanel  { get; set; }
            [DataMember] public string downloadLink   { get; set; }
        }

        private static string sessionid, enckey;
        bool initialized;

        // ── Init ────────────────────────────────────────────
        public void init()
        {
            Random rng = new Random();
            StringBuilder sb = new StringBuilder();
            int len = rng.Next(5, 51);
            for (int i = 0; i < len; i++)
                sb.Append((char)rng.Next(32, 127));
            seed = sb.ToString();

            var vals = new NameValueCollection
            {
                ["type"]    = "init",
                ["ver"]     = version,
                ["name"]    = name,
                ["ownerid"] = ownerid
            };
            var resp = req(vals);
            if (resp == "Syndex_Invalid") { error("Application not found"); TerminateProcess(GetCurrentProcess(), 1); }

            var json = decoder.string_to_generic<ResponseStruct>(resp);
            if (json.ownerid == ownerid)
            {
                load_response(json);
                if (json.success) { sessionid = json.sessionid; initialized = true; }
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Login ───────────────────────────────────────────
        public void login(string username, string pass)
        {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent().User.Value;
            var vals = new NameValueCollection
            {
                ["type"]      = "login",
                ["username"]  = username,
                ["pass"]      = pass,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            if (json.ownerid == ownerid)
            {
                GlobalAddAtom(seed); GlobalAddAtom(ownerid);
                load_response(json);
                if (json.success) load_user_data(json.info);
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Register ────────────────────────────────────────
        public void register(string username, string pass, string key, string email = "")
        {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent().User.Value;
            var vals = new NameValueCollection
            {
                ["type"]      = "register",
                ["username"]  = username,
                ["pass"]      = pass,
                ["key"]       = key,
                ["email"]     = email,
                ["hwid"]      = hwid,
                ["sessionid"] = sessionid,
                ["name"]      = name,
                ["ownerid"]   = ownerid
            };
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            if (json.ownerid == ownerid)
            {
                GlobalAddAtom(seed); GlobalAddAtom(ownerid);
                load_response(json);
                if (json.success) load_user_data(json.info);
            }
            else TerminateProcess(GetCurrentProcess(), 1);
        }

        // ── Logout ──────────────────────────────────────────
        public void logout()
        {
            CheckInit();
            req(new NameValueCollection {
                ["type"]="logout",["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            });
        }

        // ── Web (Google) Login ──────────────────────────────
        public void web_login()
        {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent().User.Value;
            Process.Start("https://auth.excheatsofficial.xyz/weblogin?session=" + sessionid);
            // Listens on localhost:1337/handshake/ for OAuth callback
            HttpListener listener = new HttpListener();
            listener.Prefixes.Add("http://localhost:1337/handshake/");
            listener.Start();
            HttpListenerContext ctx = listener.GetContext();
            string data = ctx.Request.RawUrl
                .Replace("/handshake?user=", "")
                .Replace("&token=", " ");
            string user  = data.Split()[0];
            string token = data.Split(' ')[1];
            var vals = new NameValueCollection {
                ["type"]="login",["username"]=user,
                ["token"]=token,["hwid"]=hwid,
                ["sessionid"]=sessionid,["name"]=name,["ownerid"]=ownerid
            };
            var resp = req(vals);
            var json = decoder.string_to_generic<ResponseStruct>(resp);
            if (json.ownerid == ownerid) { load_response(json); if(json.success) load_user_data(json.info); }
            else TerminateProcess(GetCurrentProcess(), 1);
            listener.Stop();
        }

        // ── Expiry Helper ───────────────────────────────────
        public string expirydaysleft(string type, int sub)
        {
            CheckInit();
            DateTime dt = new DateTime(1970, 1, 1, 0, 0, 0, 0, DateTimeKind.Local)
                .AddSeconds(long.Parse(user_data.subscriptions[sub].expiry)).ToLocalTime();
            TimeSpan diff = dt - DateTime.Now;
            switch (type.ToLower())
            {
                case "months":
                    return Convert.ToString(diff.Days / 30);
                case "days":
                    return Convert.ToString(diff.Days);
                case "hours":
                    return Convert.ToString(diff.Hours);
                default:
                    return "0";
            }
        }

        // ── Forgot Password ─────────────────────────────────
        public void forgot(string username, string email)
        {
            CheckInit();
            var resp = req(new NameValueCollection {
                ["type"]="forgot",["username"]=username,
                ["email"]=email,["sessionid"]=sessionid,
                ["name"]=name,["ownerid"]=ownerid
            });
            load_response(decoder.string_to_generic<ResponseStruct>(resp));
        }

        // ── CheckInit ───────────────────────────────────────
        public void CheckInit()
        {
            if (!initialized)
            { error("Call SyndexApp.init() first"); TerminateProcess(GetCurrentProcess(), 1); }
        }

        // ── Public Data ─────────────────────────────────────
        public UserDataClass     user_data = new UserDataClass();
        public ResponseClass     response  = new ResponseClass();
        public AppDataClass      app_data  = new AppDataClass();

        public class UserDataClass {
            public string username, ip, hwid, createdate, lastlogin;
            public List<SubscriptionData> subscriptions;
        }
        public class SubscriptionData {
            public string subscription, expiry, timeleft;
        }
        public class ResponseClass  { public bool success; public string message; }
        public class AppDataClass   { public string numUsers, numOnlineUsers, numKeys, version; }

        private void load_response(ResponseStruct d) {
            response.success = d.success; response.message = d.message;
        }
        private void load_user_data(UserDataStruct d) {
            user_data.username=d.username; user_data.ip=d.ip;
            user_data.hwid=d.hwid; user_data.createdate=d.createdate;
            user_data.lastlogin=d.lastlogin; user_data.subscriptions=d.subscriptions;
        }

        // ── HTTP Request ─────────────────────────────────────
        private string req(NameValueCollection data)
        {
            try
            {
                ServicePointManager.ServerCertificateValidationCallback = assertSSL;
                using (var wc = new WebClient())
                {
                    wc.Headers[HttpRequestHeader.ContentType] = "application/x-www-form-urlencoded";
                    byte[] resp = wc.UploadValues("${baseUrl}/", data);
                    return Encoding.Default.GetString(resp);
                }
            }
            catch { error("Connection failed. Check your internet connection."); return ""; }
        }

        private static bool assertSSL(object s, X509Certificate cert, X509Chain chain, SslPolicyErrors err)
            => err == SslPolicyErrors.None;

        public static void error(string msg)
            => System.Windows.Forms.MessageBox.Show(msg, "Syndex Error");

        private json_wrapper decoder = new json_wrapper(new ResponseStruct());
    }

    // ── JSON Wrapper ──────────────────────────────────────
    public class json_wrapper
    {
        private DataContractJsonSerializer s;
        private object obj;
        public json_wrapper(object o) { obj=o; s=new DataContractJsonSerializer(o.GetType()); }
        public T string_to_generic<T>(string json) {
            var buf = Encoding.Default.GetBytes(json);
            using (var ms = new MemoryStream(buf))
            {
                return (T)s.ReadObject(ms);
            }
        }
    }
}`;

    const blob = new Blob([code], { type: 'text/plain' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'Syndex.cs';
    a.click();
    toast('Syndex.cs downloaded!', 'success');
  });
}
