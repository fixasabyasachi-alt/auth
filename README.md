---
title: ELITE AUTH
emoji: 🛡️
colorFrom: red
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# SynDex Auth Platform — Standalone Authentication & Licensing System

A high-performance, self-hosted, **KeyAuth-compatible** software licensing and authentication platform built with Python & Flask.

---

## 🌟 Key Features

- **KeyAuth Drop-in Replacement (POST /)**: Standard endpoints (init, login, egister, orgot, logout) compatible with existing cheat and application loaders.
- **Modern Obsidian Developer Panel**: Create applications, manage cheat users, generate timed license keys (XXXX-XXXX-XXXX), and inspect real-time logs.
- **Hardware ID (HWID) Locking**: Prevents multi-account sharing with auto-lock and 1-click HWID reset.
- **Multi-Language SDK Generator**: Instant generation & download of tailored SDK files for **C++, C# (.NET), Python, Rust, and Golang**.
- **Role-Based Access Control**: Supports superadmin, dmin, developer, and eseller roles with customizable credit pools.
- **Webhooks & Discord Integration**: Real-time event notifications and automated database backups.
- **OAuth Login**: Optional Google and Discord one-click authentication for platform developers.

---

## 🚀 Quick Start

### 1. Installation

Ensure you have Python 3.9+ installed:

`ash
cd c:\Users\Unknown\Desktop\syndex-auth
pip install -r requirements.txt
`

### 2. Run the Server

`ash
python app.py
`

The server will automatically initialize the SQLite database (data/syndex_auth.sqlite3) and start on **http://127.0.0.1:5000**.

---

## 🔑 Default Credentials

- **Superadmin Username**: dmin
- **Superadmin Password**: dmin123

---

## 🌐 Web Endpoints

| Route | Description |
|---|---|
| GET / | Public Landing Page & Features Showcase |
| GET /login | Developer Sign In / Account Registration |
| GET /dashboard | Full-featured Developer Control Panel |
| GET /docs | Loader Integration & SDK Documentation |
| GET /health | Service health status check |
| POST / | **KeyAuth-compatible client API endpoint** |

---

## 💻 Client Loader Integration (KeyAuth-Compatible)

Any application or game cheat loader can communicate with this server using standard HTTP POST requests:

### 1. Initialize Handshake (init)
`http
POST / HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/x-www-form-urlencoded

type=init&name=MyApplication&ownerid=YOUR_OWNER_ID&secret=YOUR_APP_SECRET&ver=1.0.0
`

### 2. User Login (login)
`http
POST / HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/x-www-form-urlencoded

type=login&name=MyApplication&ownerid=YOUR_OWNER_ID&secret=YOUR_APP_SECRET&username=user1&pass=pass1&hwid=HWID_HERE
`

### 3. Key Registration (egister)
`http
POST / HTTP/1.1
Host: 127.0.0.1:5000
Content-Type: application/x-www-form-urlencoded

type=register&name=MyApplication&ownerid=YOUR_OWNER_ID&secret=YOUR_APP_SECRET&username=newuser&pass=newpass&key=SDX-XXXX-XXXX-XXXX&hwid=HWID_HERE
`

---

## 📂 Project Architecture

`
syndex-auth/
├── app.py                      # Main entrypoint & KeyAuth POST / endpoint
├── config.py                   # Configuration and secret management
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
├── database/
│   ├── __init__.py
│   └── db.py                   # SQLite models, queries, and migrations
├── routes/
│   ├── __init__.py             # Modular blueprint registration
│   ├── pages.py                # Web page controllers (/, /login, /dashboard, /docs)
│   ├── auth_api.py             # Session API & OAuth endpoints
│   └── platform_api.py         # Full developer CRUD API
├── services/
│   ├── __init__.py
│   ├── sdk_generator.py        # C++, C#, Python, Rust, Go code generator
│   └── backup_service.py       # Automated data backup service
├── templates/
│   ├── index.html              # Modern futuristic landing page
│   ├── login.html              # Sign in / Register modal page
│   ├── dashboard.html          # Developer Control Panel
│   └── docs.html               # Integration & SDK documentation
└── static/
    ├── css/                    # Stylesheets (auth-platform.css, etc.)
    └── js/                     # Client JavaScript & Dashboard controllers
`

---

## 🛡️ License & Copyright

© 2026 SynDex Official. All rights reserved.
