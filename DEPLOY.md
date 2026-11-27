# ELITE AUTH — Render + Vercel Deployment

Architecture:
- **Backend:** Render (Flask + Gunicorn + SQLite + MongoDB snapshots)
- **Frontend:** Vercel URL, proxying every request to Render via `vercel.json`
  (login/session/cookies sab kaam karte hain, kyunki browser ko sirf Vercel
  domain dikhta hai)

---

## 1. GitHub repo banao

```bash
cd "C:\Users\fixas\Documents\EX AUTH V1"
git init
git add .
git commit -m "ELITE AUTH"
git branch -M main
git remote add origin https://github.com/YOURNAME/elite-auth.git
git push -u origin main
```

`.gitignore` already `.env`, database aur uploads ko exclude karta hai.
**Kabhi `.env` push mat karna.**

---

## 2. Render — backend

1. https://render.com → **New → Web Service** → repo connect
2. Settings:
   - Runtime: **Python 3**
   - Build: `pip install --upgrade pip && pip install -r requirements.txt`
   - Start: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120`
   - Health check: `/health`
   - Plan: Free
3. Environment variables:
```
SECRET_KEY=<64 random hex>
MONGODB_URI_1=mongodb+srv://...
MONGODB_URI_2=mongodb+srv://...
MONGODB_URI_3=mongodb+srv://...
MONGODB_DB_NAME=elite_auth
MONGODB_MIRROR_WRITES=1

PUBLIC_BASE_URL=https://YOUR-PROJECT.vercel.app
FRONTEND_URL=https://YOUR-PROJECT.vercel.app
CORS_ORIGINS=https://YOUR-PROJECT.vercel.app

SESSION_COOKIE_SECURE=1
SESSION_COOKIE_SAMESITE=Lax
```
> `PUBLIC_BASE_URL` baad mein update karna — pehle Render URL bhi daal sakte ho.

4. Deploy → `https://elite-auth-api.onrender.com/health` check karo:
```json
{"status":"healthy","mongo":{"ok":true}}
```

5. MongoDB Atlas → **Network Access** → `0.0.0.0/0`
   (Render free ke IPs fixed nahi hote)

---

## 3. Vercel — frontend proxy

1. https://vercel.com → **Add New Project** → same repo import
2. Framework: **Other** — build command khali, output directory khali
3. `vercel.json` mein Render URL daalo:
```json
{
  "rewrites": [
    {
      "source": "/(.*)",
      "destination": "https://elite-auth-api.onrender.com/$1"
    }
  ]
}
```
4. Deploy → `https://YOUR-PROJECT.vercel.app/health` kholo.
   Wahi response aana chahiye jo Render par tha.

5. Render environment mein `PUBLIC_BASE_URL`, `FRONTEND_URL`,
   `CORS_ORIGINS` ko apne Vercel URL par update karke **Manual Deploy** karo.

---

## 4. Test checklist

- [ ] `https://YOUR-PROJECT.vercel.app/health` → healthy + mongo ok
- [ ] Home page load
- [ ] Login: `Dhruv` / password
- [ ] Dashboard → Applications
- [ ] SDK download → server URL Vercel ka ho
- [ ] App Settings → Webhook add + Test → Discord log
- [ ] Kisi user se login → webhook log
- [ ] Mongo Atlas → `elite_auth.db_snapshots` mein snapshot

---

## 5. Important notes

### Cold starts
Render free 15 min inactivity ke baad sleep hota hai. Pehla request 30-60s
le sakta hai aur Vercel proxy timeout ho sakta hai. Solution:
- UptimeRobot se har 5 min `https://YOUR-PROJECT.vercel.app/health` ping karo
- Ya Render paid instance lo

### Uploads
`data/uploads/` Render ke ephemeral disk par hai. Restart par files chali
jayengi (database snapshot se restore hoti hai, uploads nahi).
Options:
- Render **Persistent Disk** (paid) mount karo `/var/data/uploads`
- Ya main uploads ko MongoDB GridFS par shift kar dun

### Database
SQLite local chalti hai, har 20s mein MongoDB snapshot upload hota hai.
Render restart par snapshot auto-restore hota hai. Isliye **MongoDB URIs
khali mat chhodna**, warna data restart par chala jayega.

### Security
- `.env` GitHub par kabhi nahi
- Admin password strong rakho
- Mongo passwords rotate karo (chat mein share hue hain)
- HTTPS automatic (Render + Vercel dono)
