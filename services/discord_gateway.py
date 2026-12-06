"""
ELITE AUTH — Lightweight Zero-Dependency Discord Gateway v10 WebSocket Listener
Runs automatically on persistent hosts (Render / HF Spaces / Local server) in a background daemon thread
so plain Gmail messages posted in #request-to-get-6month-seller-plan verify & react in milliseconds 24/7.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import socket
import ssl
import struct
import threading
import time
from typing import Optional
from urllib.parse import urlparse

from database import db
from services import discord_interactions

log = logging.getLogger("elite.discord_gateway")

_GATEWAY_THREAD: Optional[threading.Thread] = None
_POLLER_THREAD: Optional[threading.Thread] = None
_STOP_EVENT = threading.Event()
_LOCK = threading.Lock()
_PROCESSED_MSG_IDS: set[str] = set()

# GUILDS (1) + GUILD_MESSAGES (512) + MESSAGE_CONTENT (32768)
_GATEWAY_INTENTS = 1 | (1 << 9) | (1 << 15)


def _mark_seen(mid: str) -> bool:
    if not mid:
        return True
    with _LOCK:
        if mid in _PROCESSED_MSG_IDS:
            return False
        if len(_PROCESSED_MSG_IDS) > 2000:
            _PROCESSED_MSG_IDS.clear()
        _PROCESSED_MSG_IDS.add(mid)
        return True


def _process_promo_message(msg: dict, conf: dict) -> None:
    channel_id = str(msg.get("channel_id") or "").strip()
    promo_channel = (conf.get("promo_channel_id") or "1578914696059289632").strip()
    if not channel_id or (promo_channel and channel_id != promo_channel):
        return
    if msg.get("type") not in (None, 0, 19):
        return
    author = msg.get("author") or {}
    if author.get("bot"):
        return

    mid = str(msg.get("id") or "").strip()
    if not _mark_seen(mid):
        return

    token = (conf.get("bot_token") or "").strip()
    guild_id = str(msg.get("guild_id") or conf.get("guild_id") or "").strip()
    promo_role_id = (conf.get("promo_role_id") or "").strip()
    d_uid = str(author.get("id") or "").strip()
    d_uname = str(author.get("global_name") or author.get("username") or "").strip()
    d_avatar = discord_interactions.build_discord_avatar_url(
        d_uid, author.get("avatar") or "", author.get("discriminator") or "0"
    )
    content = str(msg.get("content") or "").strip()
    candidate = discord_interactions.extract_email_candidate(content) or content

    res = db.claim_discord_free_seller_plan(
        discord_user_id=d_uid,
        gmail=candidate,
        discord_username=d_uname,
        discord_avatar=d_avatar,
        guild_id=guild_id,
        channel_id=channel_id,
        message_id=mid,
    )
    discord_interactions.add_discord_reaction(token, channel_id, mid, res["reaction"])
    role_assigned = False
    if res.get("ok"):
        if promo_role_id and guild_id:
            role_assigned = discord_interactions.assign_promo_seller_role(token, guild_id, d_uid, promo_role_id)
        discord_interactions.add_owner_log(
            1,
            "success",
            f"Live Promo ✅: {res.get('gmail')} -> {res.get('plan')} ({res.get('days')}d) (Discord {d_uname or d_uid}){' + Role' if role_assigned else ''}",
            actor=d_uname or d_uid,
        )
    else:
        discord_interactions.add_owner_log(
            1,
            "warning",
            f"Live Promo ❌ ({res.get('code')}): {res.get('gmail') or content[:40]}",
            actor=d_uname or d_uid,
        )
    reply_payload = discord_interactions.build_promo_reply_payload(
        res,
        content or "(empty)",
        d_uid,
        plan_name=res.get("plan") or conf.get("promo_plan"),
        days=res.get("days") or conf.get("promo_days"),
        role_assigned=role_assigned,
    )
    discord_interactions.post_discord_channel_reply(token, channel_id, mid, reply_payload)
    try:
        from services import mongo_persistence
        mongo_persistence.trigger_sync_async()
    except Exception:
        pass


class _MinimalWS:
    """RFC-6455 TLS WebSocket client over stdlib socket+ssl (supports masking & fragmented payloads)."""

    def __init__(self, url: str, timeout: float = 20.0):
        u = urlparse(url)
        host = u.hostname or "gateway.discord.gg"
        port = u.port or 443
        path = (u.path or "/") + (f"?{u.query}" if u.query else "")
        raw = socket.create_connection((host, port), timeout=timeout)
        ctx = ssl.create_default_context()
        self.sock = ctx.wrap_socket(raw, server_hostname=host)
        self.sock.settimeout(timeout)

        ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {ws_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket handshake failed")
            buf += chunk
        hdr = buf.split(b"\r\n\r\n", 1)[0].decode("latin1", errors="ignore")
        if "101 " not in hdr.splitlines()[0]:
            raise ConnectionError(f"WebSocket rejected: {hdr.splitlines()[0]}")
        expected_accept = base64.b64encode(
            hashlib.sha1((ws_key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected_accept not in hdr:
            raise ConnectionError("WebSocket accept mismatch")

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise EOFError("WebSocket closed")
            out.extend(chunk)
        return bytes(out)

    def send_frame(self, opcode: int, data: bytes) -> None:
        mask = os.urandom(4)
        length = len(data)
        hdr = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            hdr.append(0x80 | length)
        elif length < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(hdr) + masked)

    def send_json(self, obj: dict) -> None:
        self.send_frame(0x1, json.dumps(obj).encode("utf-8"))

    def recv_json(self) -> Optional[dict]:
        full = bytearray()
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else b""
            payload = self._recv_exact(length) if length else b""
            if masked:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:  # Close
                return None
            if opcode == 0x9:  # Ping -> Pong
                self.send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # Pong
                continue
            full.extend(payload)
            if fin:
                break
        if not full:
            return None
        return json.loads(full.decode("utf-8"))

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def _gateway_loop() -> None:
    while not _STOP_EVENT.is_set():
        conf = db.get_official_discord_settings()
        token = (conf.get("bot_token") or "").strip()
        if not token or not conf.get("bot_enabled"):
            _STOP_EVENT.wait(15)
            continue

        ws: Optional[_MinimalWS] = None
        hb_stop = threading.Event()
        seq = {"val": None}
        try:
            # Initial catch-up poll on connect
            try:
                discord_interactions.poll_official_promo_channel()
            except Exception:
                pass

            ws = _MinimalWS("wss://gateway.discord.gg/?v=10&encoding=json", timeout=65.0)
            hello = ws.recv_json() or {}
            hb_ms = int(((hello.get("d") or {}).get("heartbeat_interval")) or 41250)

            ws.send_json({
                "op": 2,
                "d": {
                    "token": token,
                    "intents": _GATEWAY_INTENTS,
                    "properties": {"os": "linux", "browser": "eliteauth", "device": "eliteauth"},
                },
            })

            def _hb():
                while not hb_stop.is_set() and not _STOP_EVENT.is_set():
                    hb_stop.wait(max(5.0, hb_ms / 1000.0))
                    if hb_stop.is_set():
                        break
                    try:
                        ws.send_json({"op": 1, "d": seq["val"]})
                    except Exception:
                        break

            threading.Thread(target=_hb, daemon=True, name="discord-gw-hb").start()

            while not _STOP_EVENT.is_set():
                pkt = ws.recv_json()
                if pkt is None:
                    break
                if pkt.get("s") is not None:
                    seq["val"] = pkt["s"]
                op = pkt.get("op")
                if op == 1:  # Immediate heartbeat request
                    ws.send_json({"op": 1, "d": seq["val"]})
                elif op == 7 or op == 9:  # Reconnect / Invalid session
                    break
                elif op == 0:
                    ev = pkt.get("t")
                    if ev == "READY":
                        log.info("Official ELITE AUTH Discord Gateway connected live.")
                    elif ev == "MESSAGE_CREATE":
                        latest_conf = db.get_official_discord_settings()
                        _process_promo_message(pkt.get("d") or {}, latest_conf)
        except Exception as exc:
            log.warning("Discord Gateway reconnecting: %s", exc)
        finally:
            hb_stop.set()
            if ws:
                ws.close()
        _STOP_EVENT.wait(5)


def _fallback_poller_loop() -> None:
    while not _STOP_EVENT.is_set():
        _STOP_EVENT.wait(30)
        if _STOP_EVENT.is_set():
            break
        try:
            conf = db.get_official_discord_settings()
            if conf.get("bot_enabled") and conf.get("bot_token") and conf.get("promo_channel_id"):
                res = discord_interactions.poll_official_promo_channel()
                if res.get("processed"):
                    try:
                        from services import mongo_persistence
                        mongo_persistence.trigger_sync_async()
                    except Exception:
                        pass
        except Exception:
            pass


def start_official_gateway() -> None:
    global _GATEWAY_THREAD, _POLLER_THREAD
    if _GATEWAY_THREAD is None or not _GATEWAY_THREAD.is_alive():
        _GATEWAY_THREAD = threading.Thread(target=_gateway_loop, daemon=True, name="official-discord-gw")
        _GATEWAY_THREAD.start()
    if _POLLER_THREAD is None or not _POLLER_THREAD.is_alive():
        _POLLER_THREAD = threading.Thread(target=_fallback_poller_loop, daemon=True, name="official-discord-poll")
        _POLLER_THREAD.start()
