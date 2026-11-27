# ELITE AUTH — MongoDB + Deploy Guide

> Status: code scaffolding ready. MongoDB URIs aane par `database/db.py` ko
> MongoDB par switch karke SQLite hata diya jayega.

---

## 1. MongoDB Atlas setup (4 clusters)

Har cluster ke liye same steps:

1. https://cloud.mongodb.com → **Create** → **M0 Free** cluster.
2. **Database Access** → *Add New Database User*
   - Username: `elite`
   - Password: strong password (save karo)
   - Role: `Atlas admin` (ya `Read and write to any database`)
3. **Network Access** → *Add IP Address* → `0.0.0.0/0`
   - (Render ke IPs fixed nahi hote, isliye sab allow karna padta hai.
     Baad mein Render egress IPs se restrict kar sakte ho.)
4. **Connect** → **Drivers** → **Python** → copy **SRV** string:
   ```
   mongodb+srv://elite:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```
5. `<password>` ko actual password se replace karo. Agar password mein
   `@ : / ? # [ ] %` hai to URL-encode karo.

Chaaron clusters alag-alag projects mein bana sakte ho (free limit ke liye).

---

## 2. 4 links ka structure

Recommended (default code isi par based hai):

| Env | Cluster | Role |
|---|---|---|
| `MONGODB_URI_1` | Cluster A | **Primary** — saara data |
| `MONGODB_URI_2` | Cluster B | Mirror / backup |
| `MONGODB_URI_3` | Cluster C | Mirror / backup |
| `MONGODB_URI_4` | Cluster D | Mirror / backup |

- Primary down hua to next healthy cluster primary ban jayega.
- `MONGODB_MIRROR_WRITES=1` rakho to har write baaki clusters par bhi replay hoti hai.
- Chaaron mein **same DB name** rakho: `elite_auth`.

Agar aap chahte ho ki har cluster alag data rakhe (users | logs | files | backup),
to bolo — split strategy bana dunga.

---

## 3. Render (backend)

1. GitHub par repo push karo.
2. Render → **New → Web Service** → repo select.
   - Runtime: **Python**
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
   - Health check: `/health`
3. **Environment** mein ye add karo (ya `render.yaml` use karo):
   ```
   MONGODB_URI_1=...
   MONGODB_URI_2=...
   MONGODB_URI_3=...
   MONGODB_URI_4=...
   MONGODB_DB_NAME=elite_auth
   SECRET_KEY=<random 64 hex>
   FRONTEND_URL=https://your-app.vercel.app
   CORS_ORIGINS=https://your-app.vercel.app
   SESSION_COOKIE_SECURE=1
   SESSION_COOKIE_SAMESITE=None
   ```
4. Deploy → `https://elite-auth-api.onrender.com/health` check karo.

> Free Render instance 15 min inactivity ke baad sleep hota hai (cold start ~30s).
> UptimeRobot se ping karke jagaya ja sakta hai.

---

## 4. Vercel (frontend)

Frontend abhi Flask/Jinja templates hain. Vercel par alag host karne ke liye
in changes ki zaroorat hai (main karunga):

- Templates ko static HTML mein convert (Jinja `url_for` → `/static/...`).
- JS ke saare `fetch('/api/...')` → `fetch(API_BASE + '/api/...')`.
- `API_BASE` = Render URL (`https://elite-auth-api.onrender.com`).
- Cross-site session cookie (`SameSite=None; Secure`) + CORS (already config ready).
- Vercel rewrites/redirects optional.

---

## 5. Login IP + device logs (new)

Naya MongoDB collection: **`login_logs`**

Har successful/failed login par save hoga:

```json
{
  "username": "Dhruv",
  "user_id": 1,
  "application_id": null,
  "ip": "103.21.244.5",
  "os": "Windows 11",
  "device": "Desktop",
  "browser": "Chrome 131",
  "user_agent": "...",
  "success": true,
  "created_at": "2026-11-27T10:32:00Z"
}
```

- IP: `CF-Connecting-IP` → `X-Forwarded-For` → `request.remote_addr`
- OS/device: User-Agent se detect (Windows / Android / iOS / macOS / Linux)
- Dashboard mein **Login Logs** tab: user, IP, OS, device, time, success/fail.

---

## 6. SQLite removal (fresh start)

MongoDB switch hote hi ye hat jayenge:

- `data/syndex_auth.sqlite3`
- `database/db.py` ka SQLite code (MongoDB version se replace)
- `config.py` ka `AUTH_DB_PATH`
- `requirements.txt` se kuch nahi (SQLite stdlib tha)

Purana data migrate **nahi** hoga (aapne fresh start bola hai).
