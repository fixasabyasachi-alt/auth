"""
ELITE AUTH Official Discord Bot — Real-Time Channel Listener (Gateway)
Monitors the configured #request-to-get-6month-seller-plan channel,
verifies each member's registered Gmail against www.eliteauth.online,
grants 6-month (180 days) Free Seller Plan once per Discord account & Gmail,
and reacts with ✅ or ❌ in real time.

Usage:
  pip install discord.py requests
  set ELITE_DISCORD_BOT_TOKEN=YOUR_BOT_TOKEN
  set ELITE_PROMO_CHANNEL_ID=YOUR_CHANNEL_ID
  set ELITE_BOT_SECRET=YOUR_WORKER_SECRET_FROM_OWNER_PANEL
  python discord_bot_runner.py
"""

from __future__ import annotations

import os
import sys
import requests

try:
    import discord
except ImportError:
    print("Missing dependency: run 'pip install discord.py requests'")
    sys.exit(1)

API_BASE = (os.environ.get("ELITE_API_BASE") or "https://www.eliteauth.online").rstrip("/")
BOT_TOKEN = (os.environ.get("ELITE_DISCORD_BOT_TOKEN") or "").strip()
PROMO_CHANNEL_ID = (os.environ.get("ELITE_PROMO_CHANNEL_ID") or "1578914696059289632").strip()
OFFICIAL_GUILD_ID = (os.environ.get("ELITE_OFFICIAL_GUILD_ID") or "1578812379578372209").strip()
BOT_SECRET = (os.environ.get("ELITE_BOT_SECRET") or "").strip()

if not BOT_TOKEN:
    BOT_TOKEN = input("Enter Official Discord Bot Token: ").strip()
if not PROMO_CHANNEL_ID:
    PROMO_CHANNEL_ID = input("Enter #request-to-get-6month-seller-plan Channel ID: ").strip()
if not BOT_SECRET:
    BOT_SECRET = input("Enter Worker Bridge Secret (from Owner Discord Panel): ").strip()

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

client = discord.Client(intents=intents)


@client.event
async def on_ready():
    print(f"[ELITE AUTH Bot] Connected as {client.user} | Monitoring promo channel ID: {PROMO_CHANNEL_ID}")


@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if PROMO_CHANNEL_ID and str(message.channel.id) != str(PROMO_CHANNEL_ID):
        return

    payload = {
        "discord_user_id": str(message.author.id),
        "discord_username": getattr(message.author, "display_name", None) or str(message.author),
        "discord_avatar": str(message.author.display_avatar.url) if getattr(message.author, "display_avatar", None) else "",
        "content": (message.content or "").strip(),
        "guild_id": str(message.guild.id) if message.guild else "",
        "channel_id": str(message.channel.id),
        "message_id": str(message.id),
    }

    try:
        resp = requests.post(
            f"{API_BASE}/api/discord-bot/promo-claim",
            headers={"X-Bot-Secret": BOT_SECRET, "Content-Type": "application/json"},
            json=payload,
            timeout=12,
        )
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        reaction = data.get("reaction") or ("<a:Rocket:1579085600647151726>" if data.get("ok") else "<a:ban:1579086092760784960>")
        try:
            await message.add_reaction(reaction)
        except Exception:
            await message.add_reaction("✅" if data.get("ok") else "❌")
        print(f"[Promo] {message.author} ({payload['discord_user_id']}) -> {reaction} ({data.get('code')}: {data.get('message')})")
    except Exception as exc:
        print(f"[Promo Error] {exc}")
        try:
            await message.add_reaction("<a:ban:1579086092760784960>")
        except Exception:
            try:
                await message.add_reaction("❌")
            except Exception:
                pass


if __name__ == "__main__":
    client.run(BOT_TOKEN)
