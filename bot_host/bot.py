"""
ELITE AUTH — Standalone Hosted Discord Bot (For VELATRIX HOSTING / Render / Python Bot Panels)
Upload this folder (`bot.py`, `main.py`, `requirements.txt`, `config.json`) to VELATRIX HOSTING (Python Bot).
Paste your `api_base` + `bot_secret` into `config.json` (from www.eliteauth.online -> Discord Bot -> Copy Velatrix Config).
Bot automatically fetches its Token, Promo Channel ID, Role ID, and Enable/Disable state live from www.eliteauth.online!
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
import requests

try:
    import discord
except ImportError:
    print("[Error] Missing dependency! Installing requirements or add 'discord.py' and 'requests' to requirements.txt.")
    sys.exit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")


def load_config() -> dict:
    cfg = {
        "api_base": (os.environ.get("ELITE_API_BASE") or "https://www.eliteauth.online").strip().rstrip("/"),
        "bot_secret": (os.environ.get("ELITE_BOT_SECRET") or "").strip(),
        "bot_token": (os.environ.get("ELITE_DISCORD_BOT_TOKEN") or "").strip(),
        "promo_channel_id": (os.environ.get("ELITE_PROMO_CHANNEL_ID") or "1578914696059289632").strip(),
        "host_label": (os.environ.get("HOST_LABEL") or "Velatrix Hosting").strip(),
    }
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f) or {}
            for k in ("api_base", "bot_secret", "bot_token", "promo_channel_id", "host_label"):
                val = str(raw.get(k) or "").strip()
                if val and "PASTE_" not in val:
                    cfg[k] = val.rstrip("/") if k == "api_base" else val
        except Exception as exc:
            print(f"[Config Warning] Could not parse config.json: {exc}")
    return cfg


CFG = load_config()
API_BASE = CFG["api_base"]
BOT_SECRET = CFG["bot_secret"]

if not BOT_SECRET:
    print("[Fatal] bot_secret missing! Open www.eliteauth.online -> Discord Bot -> Copy Velatrix Config and paste it into config.json.")
    sys.exit(1)


def fetch_bootstrap_settings() -> dict:
    """Pull Bot Token, Promo Channel ID, Guild ID & Enabled flag live from www.eliteauth.online."""
    for attempt in range(1, 6):
        try:
            resp = requests.get(
                f"{API_BASE}/api/discord-bot/bootstrap",
                headers={"X-Bot-Secret": BOT_SECRET},
                timeout=15,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("success"):
                    return data
            print(f"[Bootstrap] Attempt {attempt} returned {resp.status_code}: {resp.text[:160]}")
        except Exception as exc:
            print(f"[Bootstrap] Attempt {attempt} error: {exc}")
        time.sleep(3)
    return {}


LIVE_CONF = fetch_bootstrap_settings()
BOT_TOKEN = (LIVE_CONF.get("bot_token") or CFG["bot_token"] or "").strip()
if not BOT_TOKEN:
    print("[Fatal] Bot Token not found on www.eliteauth.online or config.json. Save Official Bot Token on website first!")
    sys.exit(1)

STATE = {
    "bot_enabled": bool(LIVE_CONF.get("bot_enabled", True)),
    "promo_channel_id": str(LIVE_CONF.get("promo_channel_id") or CFG["promo_channel_id"] or "1578914696059289632").strip(),
}

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

client = discord.Client(intents=intents)
_hb_started = False


async def _heartbeat_loop():
    await client.wait_until_ready()
    while not client.is_closed():
        try:
            lat_ms = int(round((client.latency or 0.0) * 1000))
            resp = await asyncio.to_thread(
                requests.post,
                f"{API_BASE}/api/discord-bot/heartbeat",
                headers={"X-Bot-Secret": BOT_SECRET, "Content-Type": "application/json"},
                json={
                    "host": CFG["host_label"],
                    "latency_ms": lat_ms,
                    "guilds": len(client.guilds),
                    "bot_tag": str(client.user or "ELITE AUTH"),
                },
                timeout=10,
            )
            if resp.status_code == 200:
                d = resp.json()
                STATE["bot_enabled"] = bool(d.get("bot_enabled", True))
                if d.get("promo_channel_id"):
                    STATE["promo_channel_id"] = str(d["promo_channel_id"]).strip()
        except Exception as exc:
            print(f"[Heartbeat] {exc}")
        await asyncio.sleep(25)


@client.event
async def on_ready():
    global _hb_started
    print(f"[ELITE AUTH Hosted Bot] Online as {client.user} | Host={CFG['host_label']} | Promo Channel={STATE['promo_channel_id']}")
    try:
        await client.change_presence(
            status=discord.Status.online,
            activity=discord.Activity(type=discord.ActivityType.competing, name="ELITEAUTH.online"),
        )
    except Exception:
        pass
    # Auto-register all global slash commands on startup so Discord profile & '/' stay synced
    try:
        r_sync = await asyncio.to_thread(
            requests.post,
            f"{API_BASE}/api/discord-bot/sync-commands-bridge",
            headers={"X-Bot-Secret": BOT_SECRET},
            timeout=15,
        )
        print(f"[Commands Sync] HTTP {r_sync.status_code}: {r_sync.text[:140]}")
    except Exception as exc:
        print(f"[Commands Sync Error] {exc}")

    # Catch up any messages sent while bot was restarting
    try:
        await asyncio.to_thread(
            requests.post,
            f"{API_BASE}/api/discord/promo-sync",
            headers={"X-Bot-Secret": BOT_SECRET},
            timeout=15,
        )
    except Exception as exc:
        print(f"[Startup Sync] {exc}")
    if not _hb_started:
        _hb_started = True
        client.loop.create_task(_heartbeat_loop())


@client.event
async def on_interaction(interaction: discord.Interaction):
    """Handle Gateway slash commands & autocomplete when Developer Portal HTTP Interactions isn't used."""
    try:
        member_roles = [str(r.id) for r in getattr(interaction.user, "roles", [])]
        user_obj = {
            "id": str(interaction.user.id),
            "username": getattr(interaction.user, "name", "") or "",
            "global_name": getattr(interaction.user, "display_name", "") or "",
        }
        payload = {
            "id": str(interaction.id),
            "token": interaction.token,
            "type": int(interaction.type.value),
            "guild_id": str(interaction.guild_id or ""),
            "channel_id": str(interaction.channel_id or ""),
            "data": interaction.data or {},
            "member": {"roles": member_roles, "user": user_obj} if interaction.guild_id else None,
            "user": user_obj,
        }
        resp = await asyncio.to_thread(
            requests.post,
            f"{API_BASE}/api/discord-bot/interactions-bridge",
            headers={"X-Bot-Secret": BOT_SECRET, "Content-Type": "application/json"},
            json=payload,
            timeout=12,
        )
        if resp.status_code == 200:
            cb_json = resp.json()
            await asyncio.to_thread(
                requests.post,
                f"https://discord.com/api/v10/interactions/{interaction.id}/{interaction.token}/callback",
                headers={"Authorization": f"Bot {BOT_TOKEN}", "Content-Type": "application/json"},
                json=cb_json,
                timeout=10,
            )
    except Exception as exc:
        print(f"[Gateway Interaction Error] {exc}")


@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if not STATE["bot_enabled"]:
        return
    target_ch = STATE["promo_channel_id"]
    if target_ch and str(message.channel.id) != str(target_ch):
        return

    raw_content = (message.content or "").strip()
    if not raw_content:
        if getattr(message, "stickers", None):
            raw_content = f"[Sticker: {message.stickers[0].name}]"
        elif message.attachments:
            raw_content = f"[Attachment: {message.attachments[0].filename}]"
        else:
            raw_content = "(empty message)"

    payload = {
        "discord_user_id": str(message.author.id),
        "discord_username": getattr(message.author, "display_name", None) or str(message.author),
        "discord_avatar": str(message.author.display_avatar.url) if getattr(message.author, "display_avatar", None) else "",
        "content": raw_content,
        "guild_id": str(message.guild.id) if message.guild else "",
        "channel_id": str(message.channel.id),
        "message_id": str(message.id),
    }

    try:
        resp = await asyncio.to_thread(
            requests.post,
            f"{API_BASE}/api/discord-bot/promo-claim",
            headers={"X-Bot-Secret": BOT_SECRET, "Content-Type": "application/json"},
            json=payload,
            timeout=15,
        )
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        reaction = data.get("reaction") or ("<a:Rocket:1579085600647151726>" if data.get("ok") else "❌")
        try:
            await message.add_reaction(reaction)
        except Exception:
            try:
                await message.add_reaction("✅" if data.get("ok") else "❌")
            except Exception:
                pass

        rp = data.get("reply_payload") or {}
        embeds_list = rp.get("embeds") or []
        discord_embed = discord.Embed.from_dict(embeds_list[0]) if embeds_list else None
        reply_content = (rp.get("content") or "").strip()
        if discord_embed or reply_content:
            try:
                await message.reply(
                    content=reply_content or None,
                    embed=discord_embed,
                    mention_author=True,
                )
            except Exception as rep_exc:
                print(f"[Promo Reply Error] {rep_exc}")
        print(f"[Promo] {message.author} -> {reaction} ({data.get('code')}: {data.get('message')})")
    except Exception as exc:
        print(f"[Promo Error] {exc}")
        try:
            await message.add_reaction("❌")
        except Exception:
            pass


def main():
    client.run(BOT_TOKEN)


if __name__ == "__main__":
    main()
