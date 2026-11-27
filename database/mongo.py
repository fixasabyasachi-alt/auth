"""
ELITE AUTH — MongoDB connection manager.

Strategy (default): first reachable URI is the PRIMARY database.
The remaining URIs are MIRROR clusters — every write is replayed on them
(best effort). If the primary goes down, the next healthy cluster takes over.

Env:
    MONGODB_URI_1..4        Atlas SRV connection strings
    MONGODB_DB_NAME         database name (default: elite_auth)
    MONGODB_MIRROR_WRITES   1 = mirror writes to backup clusters, 0 = primary only
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable, Optional

from config import MONGODB_URIS, MONGODB_DB_NAME, MONGODB_MIRROR_WRITES

log = logging.getLogger("elite.mongo")

try:
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
except ImportError:  # pragma: no cover
    MongoClient = None
    PyMongoError = Exception


# Collections that must exist with indexes
COLLECTIONS = {
    "platform_users": [("username", True)],
    "applications": [("app_id", True)],
    "auth_credentials": [("application_id", False), ("username", False)],
    "license_keys": [("key_value", True), ("application_id", False)],
    "login_logs": [("created_at", False), ("username", False), ("ip", False)],
    "activity_logs": [("created_at", False), ("application_id", False)],
    "webhooks": [("owner_user_id", False)],
    "files": [("application_id", False)],
    "discord_bot_config": [("owner_user_id", True)],
    "settings": [("key", True)],
}


class MongoManager:
    def __init__(self, uris: Optional[list[str]] = None, db_name: str = MONGODB_DB_NAME):
        self.uris = [u for u in (uris or MONGODB_URIS) if u]
        self.db_name = db_name
        self._clients: dict[str, Any] = {}
        self._primary: Optional[str] = None
        self._lock = threading.Lock()
        self._initialized = False

    # ── connections ──────────────────────────────────────────────────────────
    def _client_for(self, uri: str):
        if MongoClient is None:
            raise RuntimeError("pymongo is not installed. Run: pip install 'pymongo[srv]'")
        client = self._clients.get(uri)
        if client is None:
            client = MongoClient(
                uri,
                serverSelectionTimeoutMS=8000,
                connectTimeoutMS=8000,
                socketTimeoutMS=20000,
                retryWrites=True,
            )
            self._clients[uri] = client
        return client

    def _ping(self, uri: str) -> bool:
        try:
            self._client_for(uri).admin.command("ping")
            return True
        except Exception as exc:  # noqa: BLE001
            log.warning("MongoDB cluster unreachable: %s", exc)
            return False

    def connect(self) -> bool:
        """Pick the first healthy cluster as primary and create indexes."""
        if not self.uris:
            return False
        with self._lock:
            if self._initialized and self._primary:
                return True
            for uri in self.uris:
                if self._ping(uri):
                    self._primary = uri
                    break
            if not self._primary:
                log.error("No MongoDB cluster reachable.")
                return False
            self._ensure_indexes()
            self._initialized = True
            log.info("MongoDB primary selected (db=%s).", self.db_name)
            return True

    def _ensure_indexes(self) -> None:
        for uri in self._healthy_uris():
            db = self._client_for(uri)[self.db_name]
            for name, fields in COLLECTIONS.items():
                for field, unique in fields:
                    try:
                        db[name].create_index([(field, 1)], unique=unique)
                    except Exception as exc:  # noqa: BLE001
                        log.debug("index skip %s.%s: %s", name, field, exc)

    def _healthy_uris(self) -> list[str]:
        if not self._primary:
            return []
        return [self._primary] + [u for u in self.uris if u != self._primary]

    # ── access ───────────────────────────────────────────────────────────────
    @property
    def primary_db(self):
        if not self._initialized and not self.connect():
            raise RuntimeError("MongoDB is not configured or unreachable.")
        return self._client_for(self._primary)[self.db_name]

    def mirror_dbs(self) -> list[Any]:
        if not (self.connect() and MONGODB_MIRROR_WRITES):
            return []
        return [self._client_for(u)[self.db_name] for u in self.uris if u != self._primary]

    def db(self, name: Optional[str] = None):
        """Primary DB, or a named DB inside the primary cluster."""
        if name and name != self.db_name:
            return self._client_for(self._primary)[name]
        return self.primary_db

    # ── mirrored writes ──────────────────────────────────────────────────────
    def write(self, action: Callable[[Any], Any]) -> Any:
        result = action(self.primary_db)
        for mirror in self.mirror_dbs():
            try:
                action(mirror)
            except Exception as exc:  # noqa: BLE001
                log.warning("mirror write failed: %s", exc)
        return result

    def insert_one(self, collection: str, document: dict):
        return self.write(lambda db: db[collection].insert_one(dict(document)))

    def insert_many(self, collection: str, documents: list[dict]):
        docs = [dict(d) for d in documents]
        return self.write(lambda db: db[collection].insert_many([dict(d) for d in docs]))

    def update_one(self, collection: str, flt: dict, update: dict, upsert: bool = False):
        return self.write(lambda db: db[collection].update_one(dict(flt), update, upsert=upsert))

    def update_many(self, collection: str, flt: dict, update: dict, upsert: bool = False):
        return self.write(lambda db: db[collection].update_many(dict(flt), update, upsert=upsert))

    def delete_one(self, collection: str, flt: dict):
        return self.write(lambda db: db[collection].delete_one(dict(flt)))

    def delete_many(self, collection: str, flt: dict):
        return self.write(lambda db: db[collection].delete_many(dict(flt)))

    def find_one(self, collection: str, flt: dict, projection: Optional[dict] = None):
        return self.primary_db[collection].find_one(dict(flt), projection)

    def find(self, collection: str, flt: Optional[dict] = None, **kwargs):
        return self.primary_db[collection].find(flt or {}, **kwargs)

    def count(self, collection: str, flt: Optional[dict] = None) -> int:
        return self.primary_db[collection].count_documents(flt or {})


_manager: Optional[MongoManager] = None
_manager_lock = threading.Lock()


def get_manager() -> MongoManager:
    global _manager
    if _manager is None:
        with _manager_lock:
            if _manager is None:
                _manager = MongoManager()
    return _manager


def db():
    return get_manager().primary_db


def init_mongo() -> bool:
    """Safe to call at startup. Returns False when MongoDB is not configured."""
    return get_manager().connect()
