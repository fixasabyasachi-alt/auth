"""
ELITE SHIELD v4.0 — Persistent Asymmetric RFC 8032 Ed25519 Signing Service.

The private signing key NEVER leaves the server. Every generated SDK embeds ONLY
the 32-byte Ed25519 public key (64 hex chars). Even if an attacker dumps all RAM
and reverse-engineers the entire binary, forging a valid server response is
mathematically impossible without the server's private key.

On Vercel serverless, the seed is deterministically derived from SECRET_KEY
(or persisted in MongoDB runtime_config `ed25519_seed_hex`) so every Lambda
instance across every region signs with the exact same public/private keypair.
"""

from __future__ import annotations

import hashlib
import os
import threading
from typing import Optional

from nacl.signing import SigningKey, VerifyKey

from config import SECRET_KEY

_lock = threading.Lock()
_signing_key: Optional[SigningKey] = None
_public_key_hex: str = ""


def _resolve_seed_bytes() -> bytes:
    """Resolve a stable 32-byte Ed25519 seed shared identically across all serverless instances."""
    env_seed = (os.environ.get("ELITE_ED25519_SEED") or "").strip()
    if len(env_seed) == 64:
        try:
            return bytes.fromhex(env_seed)
        except ValueError:
            pass
    try:
        from services import mongo_persistence
        rc = mongo_persistence.get_runtime_config()
        rc_seed = (rc.get("ed25519_seed_hex") or "").strip()
        if len(rc_seed) == 64:
            return bytes.fromhex(rc_seed)
    except Exception:
        pass
    # Deterministic 32-byte seed derived from SECRET_KEY (which is already stable across Vercel Lambdas)
    return hashlib.sha256(f"ELITE-SHIELD-V4-ED25519::{SECRET_KEY}".encode("utf-8")).digest()


def _ensure_keys() -> SigningKey:
    global _signing_key, _public_key_hex
    if _signing_key is not None:
        return _signing_key
    with _lock:
        if _signing_key is not None:
            return _signing_key
        seed = _resolve_seed_bytes()
        _signing_key = SigningKey(seed)
        _public_key_hex = _signing_key.verify_key.encode().hex()
        return _signing_key


def get_public_key_hex() -> str:
    """Return the 64-char hex (32-byte) Ed25519 public key embedded into client SDKs."""
    _ensure_keys()
    return _public_key_hex


def sign_hex(message: str) -> str:
    """Sign a UTF-8 message with the server's private Ed25519 key -> 128-char hex (64-byte) signature."""
    sk = _ensure_keys()
    signed = sk.sign(message.encode("utf-8"))
    return signed.signature.hex()


def verify_hex(signature_hex: str, message: str, public_key_hex: Optional[str] = None) -> bool:
    """Verify an RFC 8032 Ed25519 hex signature."""
    try:
        pub = bytes.fromhex((public_key_hex or get_public_key_hex()).strip())
        sig = bytes.fromhex(signature_hex.strip())
        if len(pub) != 32 or len(sig) != 64:
            return False
        VerifyKey(pub).verify(message.encode("utf-8"), sig)
        return True
    except Exception:
        return False
