"""
SynDex / ELITE AUTH - Discord Bot Service
Full Discord Bot control for Managing Applications, License Keys,
User Accounts, HWID Reset, and Hosted Files via Discord Commands.
Enforces Server ID and Role ID locks so only authorized server members can execute commands.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from datetime import datetime
from typing import Any, Optional

try:
    import discord
    from discord import app_commands
    from discord.ext import commands
    DISCORD_AVAILABLE = True
except ImportError:
    discord = None
    app_commands = None
    commands = None
    DISCORD_AVAILABLE = False

from database import db

# Thread-safe in-memory log buffer
_BOT_LOGS: list[dict] = []
_MAX_LOGS = 60

def _add_log(level: str, message: str, user: str = "System"):
    now = datetime.utcnow().strftime("%H:%M:%S")
    entry = {
        "time": now,
        "level": level,  # 'info', 'success', 'warning', 'error'
        "user": user,
        "message": message,
    }
    _BOT_LOGS.append(entry)
    if len(_BOT_LOGS) > _MAX_LOGS:
        _BOT_LOGS.pop(0)


class BotState:
    status: str = "offline"  # 'offline', 'starting', 'online', 'error'
    error_message: str = ""
    bot_user: Optional[str] = None
    bot_id: Optional[int] = None
    guilds_count: int = 0
    started_at: Optional[str] = None
    thread: Optional[threading.Thread] = None
    loop: Optional[asyncio.AbstractEventLoop] = None
    client: Optional[commands.Bot] = None
    owner_user_id: int = 1
    active_app_cache: dict[int, int] = {}  # discord_user_id -> app_id


state = BotState()


def get_logs() -> list[dict]:
    return list(_BOT_LOGS)


def get_status() -> dict:
    return {
        "status": state.status,
        "error_message": state.error_message,
        "bot_user": state.bot_user,
        "bot_id": state.bot_id,
        "guilds_count": state.guilds_count,
        "started_at": state.started_at,
    }


def _check_permission(ctx_or_interaction: Any, config: dict) -> tuple[bool, str]:
    """
    Check if the user and server match the configured Server ID, Channel ID, and Role ID.
    Returns (is_allowed, reason).
    """
    allowed_guild = (config.get("guild_id") or "").strip()
    allowed_channel = (config.get("channel_id") or "").strip()
    allowed_role = (config.get("role_id") or "").strip()

    # Determine guild, member and channel
    if isinstance(ctx_or_interaction, discord.Interaction):
        guild = ctx_or_interaction.guild
        member = ctx_or_interaction.user
        channel = ctx_or_interaction.channel
    else:
        guild = ctx_or_interaction.guild
        member = ctx_or_interaction.author
        channel = ctx_or_interaction.channel

    if not guild:
        return False, "Commands can only be used within an authorized Discord server (not in DMs)."

    # 1. Guild ID check
    if allowed_guild:
        try:
            if guild.id != int(allowed_guild):
                return False, f"⛔ Unauthorized Server: This bot is locked to server ID `{allowed_guild}`."
        except ValueError:
            pass

    # 2. Channel ID check (Channel Lock)
    if allowed_channel and channel:
        try:
            if channel.id != int(allowed_channel):
                return False, f"⛔ Channel Restricted: Bot commands are only permitted in <#{allowed_channel}>."
        except ValueError:
            pass

    # 3. Role ID check
    if allowed_role and isinstance(member, discord.Member):
        # Server owner or admin always allowed
        if member.guild_permissions.administrator:
            return True, ""

        try:
            role_id_int = int(allowed_role)
            user_role_ids = [r.id for r in member.roles]
            if role_id_int not in user_role_ids:
                return False, f"⛔ Permission Denied: You require the Manager Role (<@&{allowed_role}>) to use this command."
        except ValueError:
            pass

    return True, ""


def _find_app(app_ident: Optional[str], owner_id: int, role: str) -> Optional[dict]:
    """Find application by ID, App_ID, or Name."""
    apps = db.list_applications(owner_id, role)
    if not apps:
        return None

    if not app_ident:
        return apps[0]

    app_ident_str = str(app_ident).strip().lower()

    # Try numeric ID
    for a in apps:
        if str(a["id"]) == app_ident_str:
            return a

    # Try app_id
    for a in apps:
        if str(a.get("app_id", "")).lower() == app_ident_str:
            return a

    # Try name exact or substring
    for a in apps:
        if str(a["name"]).lower() == app_ident_str:
            return a

    for a in apps:
        if app_ident_str in str(a["name"]).lower():
            return a

    return apps[0]


def _build_bot(config: dict, owner_id: int, intents: Optional[discord.Intents] = None) -> commands.Bot:
    if intents is None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True

    prefix = config.get("bot_prefix") or "!"
    bot = commands.Bot(command_prefix=prefix, intents=intents, help_command=None)

    # ── Autocomplete Providers ────────────────────────────────────────────────
    async def app_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        try:
            apps = db.list_applications(owner_id, "superadmin")
            choices = []
            for a in apps:
                name = a["name"]
                if not current or current.lower() in name.lower():
                    choices.append(app_commands.Choice(name=name[:100], value=name))
            return choices[:25]
        except Exception:
            return []

    # ── Events ───────────────────────────────────────────────────────────────
    @bot.event
    async def on_ready():
        state.status = "online"
        state.error_message = ""
        state.bot_user = str(bot.user)
        state.bot_id = bot.user.id if bot.user else None
        state.guilds_count = len(bot.guilds)
        state.started_at = datetime.utcnow().strftime("%d/%m/%Y, %H:%M:%S")

        act_text = config.get("activity_status") or "ELITE AUTH v2.0"
        await bot.change_presence(activity=discord.Game(name=act_text))

        # Sync slash commands: guild-level sync gives instant registration in Discord
        try:
            # Sync to all guilds the bot has currently joined
            for g in bot.guilds:
                try:
                    bot.tree.copy_global_to(guild=g)
                    g_synced = await bot.tree.sync(guild=g)
                    _add_log("success", f"Instant slash (/) commands synced ({len(g_synced)}) to server: '{g.name}' (ID: {g.id})")
                except Exception as ge:
                    _add_log("warning", f"Could not sync to server '{g.name}': {ge}")

            # If a specific Target Guild ID is configured, sync to it as well
            guild_id_str = (config.get("guild_id") or "").strip()
            if guild_id_str:
                try:
                    guild_obj = discord.Object(id=int(guild_id_str))
                    bot.tree.copy_global_to(guild=guild_obj)
                    synced = await bot.tree.sync(guild=guild_obj)
                    _add_log("success", f"Instant slash (/) commands synced ({len(synced)}) to Target Server ID {guild_id_str}")
                except Exception as ge:
                    pass

            # CRITICAL: Clear Discord's global command cache so commands are NEVER duplicated
            try:
                app_id = bot.application_id or (bot.user.id if bot.user else None)
                if app_id:
                    await bot.http.bulk_upsert_global_commands(app_id, [])
                    _add_log("info", "Discord Global slash commands cleared (only 1 clean instance per server active).")
            except Exception as ge:
                _add_log("warning", f"Could not clear global slash commands: {ge}")
        except Exception as e:
            _add_log("warning", f"Slash sync error: {e}")

    @bot.event
    async def on_guild_join(guild):
        try:
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
            _add_log("success", f"Joined server '{guild.name}' (ID: {guild.id}) - Synced {len(synced)} instant slash commands!")
        except Exception as e:
            _add_log("warning", f"Could not sync slash commands on join: {e}")

    @bot.event
    async def on_command_error(ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return
        _add_log("error", f"Command error: {error}", str(ctx.author))
        embed = discord.Embed(
            title="⚠️ Command Error",
            description=f"```\n{error}\n```",
            color=0xef4444
        )
        await ctx.send(embed=embed)

    @bot.tree.error
    async def on_tree_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
        _add_log("error", f"Slash command error: {error}", str(interaction.user))
        orig = getattr(error, "original", error)
        embed = make_embed("⚠️ Slash Command Error", f"```\n{orig}\n```", 0xef4444)
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embed, ephemeral=True)
            else:
                await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception:
            pass

    # ── Helper Embed Generator ───────────────────────────────────────────────
    def make_embed(title: str, description: str = "", color: int = 0xa855f7) -> discord.Embed:
        e = discord.Embed(title=title, description=description, color=color, timestamp=datetime.utcnow())
        e.set_footer(text="ELITE AUTH • Platform v2.0", icon_url="https://auth.excheatsofficial.xyz/static/img/logo.png")
        return e

    # ── 1. Help Command ──────────────────────────────────────────────────────
    @bot.command(name="help")
    async def cmd_help(ctx):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        e = make_embed("🛡️ ELITE AUTH — Discord Bot Commands", "Manage your applications, users, and license keys directly from Discord.")
        e.add_field(
            name="📱 Applications",
            value="`!apps` or `/apps` — List all applications",
            inline=False
        )
        e.add_field(
            name="🔑 License Keys",
            value="`!genkey [app] [days] [count]` or `/genkey` — Generate licenses (Interactive App selection)\n`!extendkey <key> <days>` or `/extendkey` — Extend key duration\n`!delkey <key>` or `/delkey` — Delete license key",
            inline=False
        )
        e.add_field(
            name="👤 User Accounts",
            value="`!createuser <app> <user> <pass> [days]` or `/createuser` — Create user (Interactive App selection)\n`!resethwid <user> [app]` or `/resethwid` — Reset HWID\n`!extenduser <user> <days> [app]` or `/extenduser` — Extend user time\n`!userinfo <user> [app]` or `/userinfo` — View account details\n`!deluser <user> [app]` or `/deluser` — Delete user account",
            inline=False
        )
        await ctx.send(embed=e)

    @bot.tree.command(name="help", description="Show all ELITE AUTH bot commands")
    async def slash_help(interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        e = make_embed("🛡️ ELITE AUTH — Discord Bot Commands", "Manage your applications, users, and license keys directly from Discord.")
        e.add_field(name="📱 Applications", value="`/apps` — List all apps", inline=False)
        e.add_field(name="🔑 Licenses", value="`/genkey` — Generate licenses (select App, Days, Count)\n`/extendkey` — Extend key expiry (Days)\n`/delkey` — Delete license key", inline=False)
        e.add_field(name="👤 Users", value="`/createuser` — Create user account (select App, Username, Password, Days)\n`/resethwid` — Reset user HWID\n`/extenduser` — Extend user subscription time\n`/userinfo` — View user account details\n`/deluser` — Delete user account", inline=False)
        await interaction.followup.send(embed=e)

    # ── 2. Apps List Command ─────────────────────────────────────────────────
    @bot.command(name="apps")
    async def cmd_apps(ctx):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        apps = db.list_applications(owner_id, "superadmin")
        if not apps:
            await ctx.send(embed=make_embed("No Applications", "No applications found in your platform.", 0xf59e0b))
            return

        e = make_embed("📱 Your Applications", f"Found **{len(apps)}** applications on ELITE AUTH:")
        for a in apps:
            with db.get_conn() as conn:
                ucnt = conn.execute("SELECT COUNT(*) AS c FROM auth_credentials WHERE application_id=?", (a["id"],)).fetchone()["c"]
                kcnt = conn.execute("SELECT COUNT(*) AS c FROM license_keys WHERE owner_user_id=?", (a["owner_user_id"],)).fetchone()["c"]
            e.add_field(
                name=f"📦 {a['name']} (ID: `{a['id']}`)",
                value=f"• App ID: `{a.get('app_id')}`\n• Version: `v{a.get('version', '1.0.0')}`\n• Users: **{ucnt}** | Keys: **{kcnt}**",
                inline=False
            )
        await ctx.send(embed=e)

    @bot.tree.command(name="apps", description="List all applications on your ELITE AUTH platform")
    async def slash_apps(interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        apps = db.list_applications(owner_id, "superadmin")
        if not apps:
            await interaction.followup.send(embed=make_embed("No Applications", "No applications found.", 0xf59e0b))
            return

        e = make_embed("📱 Your Applications", f"Found **{len(apps)}** applications:")
        for a in apps:
            with db.get_conn() as conn:
                ucnt = conn.execute("SELECT COUNT(*) AS c FROM auth_credentials WHERE application_id=?", (a["id"],)).fetchone()["c"]
            e.add_field(
                name=f"📦 {a['name']} (ID: `{a['id']}`)",
                value=f"• App ID: `{a.get('app_id')}`\n• Version: `v{a.get('version', '1.0.0')}`\n• Users: **{ucnt}**",
                inline=False
            )
        await interaction.followup.send(embed=e)

    # ── 3. Generate License Key Command ──────────────────────────────────────
    @bot.command(name="genkey")
    async def cmd_genkey(ctx, arg1: Optional[str] = None, arg2: Optional[str] = None, arg3: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        app_name = None
        days = 30
        count = 1
        args = [a for a in [arg1, arg2, arg3] if a is not None]
        for a in args:
            if a.isdigit():
                if days == 30 and int(a) > 0:
                    days = int(a)
                elif count == 1 and int(a) > 0:
                    count = int(a)
            else:
                app_name = a

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        count = max(1, min(100, count))
        days = max(1, days)

        generated = []
        for _ in range(count):
            k = db.create_license_key(
                owner_user_id=target_app["owner_user_id"],
                days=days,
                notes=f"Generated via Discord by {ctx.author}",
                assigned_to="",
                application_id=target_app["id"],
                )
            generated.append(k["key_value"])

        _add_log("success", f"Generated {count} keys ({days}d) for '{target_app['name']}'", str(ctx.author))

        e = make_embed(
            f"🔑 Generated {count} License Key{'s' if count > 1 else ''}",
            f"**Application:** `{target_app['name']}`\n**Duration:** `{days} Days`\n\n```\n" + "\n".join(generated) + "\n```",
            0x22c55e
        )
        await ctx.send(embed=e)

    @bot.tree.command(name="genkey", description="Generate license keys with application selection")
    @app_commands.describe(app="Select application", days="Key duration in days (default 30)", count="Number of keys to generate (default 1)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_genkey(interaction: discord.Interaction, app: str, days: int = 30, count: int = 1):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found matching your selection.", 0xef4444), ephemeral=True)
            return

        count = max(1, min(100, count))
        days = max(1, days)

        generated = []
        for _ in range(count):
            k = db.create_license_key(
                owner_user_id=target_app["owner_user_id"],
                days=days,
                notes=f"Generated via Discord by {interaction.user}",
                assigned_to="",
                application_id=target_app["id"],
                )
            generated.append(k["key_value"])

        _add_log("success", f"Generated {count} keys ({days}d) for '{target_app['name']}'", str(interaction.user))

        e = make_embed(
            f"🔑 Generated {count} License Key{'s' if count > 1 else ''}",
            f"**Application:** `{target_app['name']}`\n**Duration:** `{days} Days`\n\n```\n" + "\n".join(generated) + "\n```",
            0x22c55e
        )
        await interaction.followup.send(embed=e)

    # ── 4. Create User Command ───────────────────────────────────────────────
    @bot.command(name="createuser")
    async def cmd_createuser(ctx, username: str, password: str, days: int = 30, app_name: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        if db.get_credential_by_username(target_app["id"], username):
            await ctx.send(embed=make_embed("Username Exists", f"Username `{username}` already exists in `{target_app['name']}`.", 0xef4444))
            return

        cid = db.create_auth_credential(
            owner_user_id=target_app["owner_user_id"],
            application_id=target_app["id"],
            username=username,
            password=password,
            days=days,
            hwid="none",
            notes=f"Created via Discord by {ctx.author}",
        )

        _add_log("success", f"Created user '{username}' ({days}d) in '{target_app['name']}'", str(ctx.author))

        e = make_embed("👤 User Created Successfully", "", 0x22c55e)
        e.add_field(name="Username", value=f"`{username}`", inline=True)
        e.add_field(name="Password", value=f"`{password}`", inline=True)
        e.add_field(name="Duration", value=f"`{days} Days`", inline=True)
        e.add_field(name="Application", value=f"`{target_app['name']}`", inline=True)
        e.add_field(name="HWID Lock", value="`Auto-Lock (Unlocked)`", inline=True)
        await ctx.send(embed=e)

    @bot.tree.command(name="createuser", description="Create a new user account with application selection")
    @app_commands.describe(app="Select application", username="User account username", password="User account password", days="Subscription duration in days (default 30)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_createuser(interaction: discord.Interaction, app: str, username: str, password: str, days: int = 30):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found matching your selection.", 0xef4444), ephemeral=True)
            return

        if db.get_credential_by_username(target_app["id"], username):
            await interaction.followup.send(embed=make_embed("Username Exists", f"Username `{username}` already exists.", 0xef4444), ephemeral=True)
            return

        cid = db.create_auth_credential(
            owner_user_id=target_app["owner_user_id"],
            application_id=target_app["id"],
            username=username,
            password=password,
            days=days,
            hwid="none",
            notes=f"Created via Discord by {interaction.user}",
        )

        _add_log("success", f"Created user '{username}' ({days}d) in '{target_app['name']}'", str(interaction.user))

        e = make_embed("👤 User Created Successfully", "", 0x22c55e)
        e.add_field(name="Username", value=f"`{username}`", inline=True)
        e.add_field(name="Password", value=f"`{password}`", inline=True)
        e.add_field(name="Duration", value=f"`{days} Days`", inline=True)
        e.add_field(name="Application", value=f"`{target_app['name']}`", inline=True)
        e.add_field(name="HWID Lock", value="`Auto-Lock (Unlocked)`", inline=True)
        await interaction.followup.send(embed=e)

    # ── 5. Reset HWID Command ────────────────────────────────────────────────
    @bot.command(name="resethwid")
    async def cmd_resethwid(ctx, username: str, app_name: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await ctx.send(embed=make_embed("Not Found", f"User `{username}` not found in `{target_app['name']}`.", 0xef4444))
            return

        db.update_credential_hwid(cred["id"], "none")
        _add_log("info", f"HWID reset for user '{username}' in '{target_app['name']}'", str(ctx.author))

        e = make_embed("🔓 HWID Reset Successful", f"Hardware ID for user **`{username}`** has been unlocked!\nThey can now log in and bind to their new computer.", 0x22c55e)
        await ctx.send(embed=e)

    @bot.tree.command(name="resethwid", description="Reset and unlock HWID for a user account")
    @app_commands.describe(username="Username to reset HWID for", app="Select application (optional)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_resethwid(interaction: discord.Interaction, username: str, app: Optional[str] = None):
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found.", 0xef4444), ephemeral=True)
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await interaction.followup.send(embed=make_embed("Not Found", f"User `{username}` not found.", 0xef4444), ephemeral=True)
            return

        db.update_credential_hwid(cred["id"], "none")
        _add_log("info", f"HWID reset for user '{username}' in '{target_app['name']}'", str(interaction.user))

        e = make_embed("🔓 HWID Reset Successful", f"Hardware ID for user **`{username}`** has been unlocked!\nThey can now log in and bind to their new device.", 0x22c55e)
        await interaction.followup.send(embed=e)

    # ── 6. User Info Command ─────────────────────────────────────────────────
    @bot.command(name="userinfo")
    async def cmd_userinfo(ctx, username: str, app_name: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await ctx.send(embed=make_embed("Not Found", f"User `{username}` not found in `{target_app['name']}`.", 0xef4444))
            return

        status = "Banned" if cred.get("banned") else ("Active" if cred.get("active") else "Paused")
        color = 0xef4444 if cred.get("banned") else (0x22c55e if cred.get("active") else 0x94a3b8)

        e = make_embed(f"👤 User: {username}", f"Account details in **{target_app['name']}**:", color)
        e.add_field(name="Status", value=f"`{status}`", inline=True)
        e.add_field(name="Expires At", value=f"`{cred.get('expires_at', 'Never')}`", inline=True)
        e.add_field(name="Password", value=f"`{cred.get('password', '••••')}`", inline=True)
        e.add_field(name="HWID", value=f"`{cred.get('hwid') or 'none'}`", inline=False)
        e.add_field(name="Created", value=f"`{cred.get('created_at', '—')}`", inline=True)
        e.add_field(name="Notes", value=f"`{cred.get('notes') or 'None'}`", inline=True)
        await ctx.send(embed=e)

    @bot.tree.command(name="userinfo", description="View user account details, subscription expiry, and HWID status")
    @app_commands.describe(username="Username to inspect", app="Select application (optional)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_userinfo(interaction: discord.Interaction, username: str, app: Optional[str] = None):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found.", 0xef4444), ephemeral=True)
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await interaction.followup.send(embed=make_embed("Not Found", f"User `{username}` not found in `{target_app['name']}`.", 0xef4444), ephemeral=True)
            return

        status = "Banned" if cred.get("banned") else ("Active" if cred.get("active") else "Paused")
        color = 0xef4444 if cred.get("banned") else (0x22c55e if cred.get("active") else 0x94a3b8)

        e = make_embed(f"👤 User: {username}", f"Account details in **{target_app['name']}**:", color)
        e.add_field(name="Status", value=f"`{status}`", inline=True)
        e.add_field(name="Expires At", value=f"`{cred.get('expires_at', 'Never')}`", inline=True)
        e.add_field(name="Password", value=f"`{cred.get('password', '••••')}`", inline=True)
        e.add_field(name="HWID", value=f"`{cred.get('hwid') or 'none'}`", inline=False)
        e.add_field(name="Created", value=f"`{cred.get('created_at', '—')}`", inline=True)
        e.add_field(name="Notes", value=f"`{cred.get('notes') or 'None'}`", inline=True)
        await interaction.followup.send(embed=e)

    # ── 7. Extend User Expiry ────────────────────────────────────────────────
    @bot.command(name="extenduser")
    async def cmd_extenduser(ctx, username: str, days: int = 30, app_name: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await ctx.send(embed=make_embed("Not Found", f"User `{username}` not found.", 0xef4444))
            return

        db.extend_auth_credential(cred["id"], owner_id, "superadmin", days)
        updated = db.get_credential_by_username(target_app["id"], username)
        _add_log("info", f"Extended user '{username}' by {days}d in '{target_app['name']}'", str(ctx.author))

        e = make_embed("⏱️ User Subscription Extended", f"Added **{days} days** to user **`{username}`**.\nNew Expiry: `{updated.get('expires_at')}`", 0x22c55e)
        await ctx.send(embed=e)

    @bot.tree.command(name="extenduser", description="Extend user subscription time in days")
    @app_commands.describe(username="Username to extend", days="Number of days to add (default 30)", app="Select application (optional)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_extenduser(interaction: discord.Interaction, username: str, days: int = 30, app: Optional[str] = None):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found.", 0xef4444), ephemeral=True)
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await interaction.followup.send(embed=make_embed("Not Found", f"User `{username}` not found.", 0xef4444), ephemeral=True)
            return

        db.extend_auth_credential(cred["id"], owner_id, "superadmin", days)
        updated = db.get_credential_by_username(target_app["id"], username)
        _add_log("info", f"Extended user '{username}' by {days}d in '{target_app['name']}'", str(interaction.user))

        e = make_embed("⏱️ User Subscription Extended", f"Added **{days} days** to user **`{username}`**.\nNew Expiry: `{updated.get('expires_at')}`", 0x22c55e)
        await interaction.followup.send(embed=e)

    # ── 8. Extend License Key ────────────────────────────────────────────────
    @bot.command(name="extendkey")
    async def cmd_extendkey(ctx, key_value: str, days: int = 30):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        key_row = db.get_license_key_by_value(key_value)
        if not key_row:
            await ctx.send(embed=make_embed("Not Found", f"License key `{key_value}` not found.", 0xef4444))
            return

        db.extend_license_key(key_row["id"], owner_id, "superadmin", days)
        updated = db.get_license_key_by_value(key_value)
        _add_log("info", f"Extended key '{key_value}' by {days}d", str(ctx.author))

        e = make_embed("⏱️ License Extended", f"Added **{days} days** to license **`{key_value}`**.\nNew Expiry: `{updated.get('expires_at')}`", 0x22c55e)
        await ctx.send(embed=e)

    @bot.tree.command(name="extendkey", description="Extend duration of an existing license key")
    @app_commands.describe(key="License key value (e.g. EX-XXXX-XXXX)", days="Number of days to add (default 30)")
    async def slash_extendkey(interaction: discord.Interaction, key: str, days: int = 30):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        key_row = db.get_license_key_by_value(key)
        if not key_row:
            await interaction.followup.send(embed=make_embed("Not Found", f"License key `{key}` not found.", 0xef4444), ephemeral=True)
            return

        db.extend_license_key(key_row["id"], owner_id, "superadmin", days)
        updated = db.get_license_key_by_value(key)
        _add_log("info", f"Extended key '{key}' by {days}d", str(interaction.user))

        e = make_embed("⏱️ License Extended", f"Added **{days} days** to license **`{key}`**.\nNew Expiry: `{updated.get('expires_at')}`", 0x22c55e)
        await interaction.followup.send(embed=e)

    # ── 9. Delete User / Key ─────────────────────────────────────────────────
    @bot.command(name="deluser")
    async def cmd_deluser(ctx, username: str, app_name: Optional[str] = None):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        target_app = _find_app(app_name, owner_id, "superadmin")
        if not target_app:
            await ctx.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await ctx.send(embed=make_embed("Not Found", f"User `{username}` not found.", 0xef4444))
            return

        db.delete_auth_credential(cred["id"], owner_id, "superadmin")
        _add_log("warning", f"Deleted user '{username}' from '{target_app['name']}'", str(ctx.author))

        e = make_embed("🗑️ User Deleted", f"User account **`{username}`** has been permanently removed.", 0xef4444)
        await ctx.send(embed=e)

    @bot.tree.command(name="deluser", description="Permanently delete a user account")
    @app_commands.describe(username="Username to delete", app="Select application (optional)")
    @app_commands.autocomplete(app=app_autocomplete)
    async def slash_deluser(interaction: discord.Interaction, username: str, app: Optional[str] = None):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        target_app = _find_app(app, owner_id, "superadmin")
        if not target_app:
            await interaction.followup.send(embed=make_embed("Error", "No application found.", 0xef4444))
            return

        cred = db.get_credential_by_username(target_app["id"], username)
        if not cred:
            await interaction.followup.send(embed=make_embed("Not Found", f"User `{username}` not found.", 0xef4444), ephemeral=True)
            return

        db.delete_auth_credential(cred["id"], owner_id, "superadmin")
        _add_log("warning", f"Deleted user '{username}' from '{target_app['name']}'", str(interaction.user))

        e = make_embed("🗑️ User Deleted", f"User account **`{username}`** has been permanently removed.", 0xef4444)
        await interaction.followup.send(embed=e)

    @bot.command(name="delkey")
    async def cmd_delkey(ctx, key_value: str):
        allowed, reason = _check_permission(ctx, config)
        if not allowed:
            await ctx.send(embed=make_embed("Access Denied", reason, 0xef4444))
            return

        key_row = db.get_license_key_by_value(key_value)
        if not key_row:
            await ctx.send(embed=make_embed("Not Found", f"License key `{key_value}` not found.", 0xef4444))
            return

        db.delete_license_key(key_row["id"])
        _add_log("warning", f"Deleted key '{key_value}'", str(ctx.author))

        e = make_embed("🗑️ License Deleted", f"License key **`{key_value}`** has been deleted.", 0xef4444)
        await ctx.send(embed=e)

    @bot.tree.command(name="delkey", description="Permanently delete a license key")
    @app_commands.describe(key="License key value to delete")
    async def slash_delkey(interaction: discord.Interaction, key: str):
        await interaction.response.defer(ephemeral=False)
        allowed, reason = _check_permission(interaction, config)
        if not allowed:
            await interaction.followup.send(embed=make_embed("Access Denied", reason, 0xef4444), ephemeral=True)
            return

        key_row = db.get_license_key_by_value(key)
        if not key_row:
            await interaction.followup.send(embed=make_embed("Not Found", f"License key `{key}` not found.", 0xef4444))
            return

        db.delete_license_key(key_row["id"])
        _add_log("warning", f"Deleted key '{key}'", str(interaction.user))

        e = make_embed("🗑️ License Deleted", f"License key **`{key}`** has been deleted.", 0xef4444)
        await interaction.followup.send(embed=e)

    return bot


def _run_bot_thread(token: str, config: dict, owner_id: int):
    """Worker thread running the discord bot asyncio loop."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    state.loop = loop

    bot = _build_bot(config, owner_id)
    state.client = bot

    state.status = "starting"
    _add_log("info", "Starting Discord Bot connection...")

    try:
        loop.run_until_complete(bot.start(token))
    except discord.PrivilegedIntentsRequired:
        _add_log("warning", "Privileged 'Message Content Intent' is not enabled. Retrying in Slash Commands only mode...")
        fallback_intents = discord.Intents.default()
        fallback_intents.guilds = True
        fallback_bot = _build_bot(config, owner_id, intents=fallback_intents)
        state.client = fallback_bot
        try:
            loop.run_until_complete(fallback_bot.start(token))
        except Exception as e2:
            state.status = "error"
            state.error_message = f"Gateway Intent Error: {e2}. Please enable 'Message Content Intent' in Discord Developer Portal."
            _add_log("error", f"Fallback failed: {e2}")
    except discord.LoginFailure:
        state.status = "error"
        state.error_message = "Invalid Discord Bot Token. Please check and re-copy token from Discord Developer Portal."
        _add_log("error", "Failed to login: Invalid Bot Token")
    except Exception as e:
        state.status = "error"
        state.error_message = str(e)
        _add_log("error", f"Bot stopped with exception: {e}")
    finally:
        try:
            loop.run_until_complete(bot.close())
        except Exception:
            pass
        loop.close()
        if state.status != "error":
            state.status = "offline"


def start_bot(owner_id: int = 1) -> tuple[bool, str]:
    """Start Discord Bot in background thread."""
    if not DISCORD_AVAILABLE:
        state.status = 'error'
        state.error_message = "Package 'discord.py' is not installed. Please run: pip install discord.py"
        _add_log('error', "discord.py not installed on server.")
        return False, "discord.py is not installed. Run 'pip install discord.py' first."
    if state.status in ("online", "starting"):
        if state.thread and state.thread.is_alive():
            return True, "Bot is already running"
        else:
            state.status = "offline"

    conf = db.get_discord_bot_config(owner_id)
    token = (conf.get("bot_token") or "").strip()

    if not token:
        state.status = "error"
        state.error_message = "Discord Bot Token is empty. Please enter your Bot Token and click 'Save Configuration' first."
        _add_log("error", "Bot Token is missing in configuration")
        return False, "Bot token is not configured. Please enter and save your Discord Bot Token first."

    state.status = "starting"
    state.error_message = ""
    state.owner_user_id = owner_id

    t = threading.Thread(target=_run_bot_thread, args=(token, conf, owner_id), daemon=True)
    state.thread = t
    t.start()

    _add_log("info", "Bot process dispatched in background")
    return True, "Bot started successfully"


def stop_bot() -> tuple[bool, str]:
    """Stop Discord Bot."""
    if state.status == "offline":
        return True, "Bot is already offline"

    if state.client and state.loop and state.loop.is_running():
        asyncio.run_coroutine_threadsafe(state.client.close(), state.loop)
        state.status = "offline"
        _add_log("info", "Discord Bot stopped by administrator")
        return True, "Bot stopped"

    state.status = "offline"
    return True, "Bot marked offline"


def restart_bot(owner_id: int = 1) -> tuple[bool, str]:
    """Restart Discord Bot."""
    stop_bot()
    time.sleep(1.5)
    return start_bot(owner_id)
