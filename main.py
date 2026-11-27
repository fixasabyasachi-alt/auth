#!/usr/bin/env python3
"""
SynDex Auth Platform - Main Application Entrypoint
Run this file to start the server: python main.py
"""

from app import app
from config import HOST, PORT

if __name__ == "__main__":
    print("=" * 60)
    print("  SynDex Auth Platform - Standalone Server")
    print(f"  Server Running on: http://{HOST}:{PORT}")
    print(f"  Web Dashboard:     http://{HOST}:{PORT}/dashboard")
    print(f"  Documentation:     http://{HOST}:{PORT}/docs")
    print(f"  KeyAuth API:       http://{HOST}:{PORT}/")
    print("=" * 60)

    # Auto-start Discord Bot if configured and enabled
    try:
        from database import db
        from services import discord_bot_service
        with db.get_conn() as conn:
            row = conn.execute("SELECT owner_user_id FROM discord_bot_config WHERE is_enabled=1 AND bot_token IS NOT NULL AND bot_token != '' LIMIT 1").fetchone()
            if row:
                ok, msg = discord_bot_service.start_bot(row["owner_user_id"])
                print(f"[Discord Bot] Auto-start: {msg}")
    except Exception as e:
        print(f"[Discord Bot Auto-start Error] {e}")

    app.run(host=HOST, port=PORT, debug=False, threaded=True)
