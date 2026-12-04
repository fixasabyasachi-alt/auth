"""
MongoDB persistence for the auth database.

The app keeps using SQLite for fast local queries; this service keeps a
consistent snapshot of the whole database in MongoDB GridFS on the primary
cluster and mirrors it to the backup clusters. On startup, if the local
database is missing (fresh Render instance), the newest snapshot is restored.

This makes MongoDB the durable data store without rewriting every SQL query.
"""

from __future__ import annotations

import logging
import os
import sqlite3
import tempfile
import threading
from datetime import datetime, timezone
from typing import Optional

from config import MONGODB_URIS, MONGODB_DB_NAME, AUTH_DB_PATH, IS_VERCEL

log = logging.getLogger("elite.mongo_persist")

BUCKET = "db_snapshots"
SNAPSHOT_NAME = "syndex_auth.sqlite3"
KEEP_VERSIONS = 3

_state = {
    "ok": False,
    "last_sync": None,
    "last_error": "",
    "restored": False,
    "uri_count": len(MONGODB_URIS),
}
_stop = threading.Event()
_thread: Optional[threading.Thread] = None
_lock = threading.Lock()
_last_loaded_upload_date = None
_last_fresh_check_ts = 0.0
_serverless_dirty = False


def _client(uri: str):
    from pymongo import MongoClient
    return MongoClient(uri, serverSelectionTimeoutMS=4000, connectTimeoutMS=4000)


def _bucket(client):
    from gridfs import GridFS
    return GridFS(client[MONGODB_DB_NAME], collection=BUCKET)


def _db_path() -> str:
    return os.path.abspath(AUTH_DB_PATH)


def restore_if_missing() -> bool:
    """Restore the latest snapshot when the local DB does not exist yet."""
    path = _db_path()
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return False
    if not MONGODB_URIS:
        return False

    for uri in MONGODB_URIS:
        try:
            client = _client(uri)
            bucket = _bucket(client)
            found = list(bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).limit(1))
            if not found:
                client.close()
                continue
            tmp_dir = os.path.dirname(path)
            os.makedirs(tmp_dir, exist_ok=True)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3", dir=tmp_dir)
            tmp.close()
            with open(tmp.name, "wb") as out:
                out.write(found[0].read())
            import shutil
            shutil.move(tmp.name, path)
            for ext in ("-wal", "-shm"):
                wpath = path + ext
                if os.path.exists(wpath):
                    try:
                        os.unlink(wpath)
                    except OSError:
                        pass
            client.close()
            _state["restored"] = True
            _state["ok"] = True
            _state["last_error"] = ""
            _state["last_sync"] = datetime.now(timezone.utc).isoformat()
            global _last_loaded_upload_date, _last_fresh_check_ts
            import time as _t
            _last_loaded_upload_date = getattr(found[0], "upload_date", None)
            _last_fresh_check_ts = _t.monotonic()
            log.info("Restored database snapshot from MongoDB (%s bytes).", os.path.getsize(path))
            return True
        except Exception as exc:  # noqa: BLE001
            _state["last_error"] = str(exc)[:300]
            log.warning("MongoDB restore failed: %s", exc)
    return False


def _make_consistent_copy(vacuum_copy: bool = False) -> str:
    """Use SQLite's online backup API for a consistent snapshot without blocking live requests."""
    src_path = _db_path()
    tmp_dir = os.path.dirname(src_path)
    os.makedirs(tmp_dir, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3", dir=tmp_dir)
    tmp.close()
    src = sqlite3.connect(src_path, timeout=30)
    try:
        src.execute("PRAGMA wal_checkpoint(PASSIVE);")
    except Exception:
        pass
    dst = sqlite3.connect(tmp.name)
    try:
        src.backup(dst, pages=50, sleep=0.005)
        if vacuum_copy:
            dst.execute("VACUUM;")
    finally:
        dst.close()
        src.close()
    return tmp.name


def _upload_one(uri: str, data: bytes, *, keep_versions: int = KEEP_VERSIONS, purge_orphans: bool = False) -> int:
    client = _client(uri)
    deleted_old = 0
    try:
        db_obj = client[MONGODB_DB_NAME]
        bucket = _bucket(client)
        bucket.put(
            data,
            filename=SNAPSHOT_NAME,
            metadata={
                "source": "elite-auth",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "bytes": len(data),
            },
        )
        # Keep only the newest N versions (keep_versions=1 purges all older snapshots immediately)
        old = list(bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).skip(max(1, int(keep_versions))))
        for item in old:
            try:
                bucket.delete(item._id)
                deleted_old += 1
            except Exception:  # noqa: BLE001
                pass
        if purge_orphans:
            try:
                files_col = db_obj[f"{BUCKET}.files"]
                chunks_col = db_obj[f"{BUCKET}.chunks"]
                valid_ids = [doc["_id"] for doc in files_col.find({}, {"_id": 1})]
                if valid_ids:
                    chunks_col.delete_many({"files_id": {"$nin": valid_ids}})
                else:
                    chunks_col.delete_many({})
            except Exception:
                pass
    finally:
        client.close()
    return deleted_old


def sync_now(*, keep_versions: int = KEEP_VERSIONS, vacuum_copy: bool = False, purge_orphans: bool = False) -> dict:
    """Snapshot the SQLite DB and upload it to primary + mirror clusters in parallel."""
    from concurrent.futures import ThreadPoolExecutor

    if not MONGODB_URIS:
        _state["ok"] = False
        _state["last_error"] = "No MongoDB URIs configured"
        return dict(_state)
    if not os.path.isfile(_db_path()) or os.path.getsize(_db_path()) == 0:
        _state["ok"] = False
        _state["last_error"] = "Local database missing"
        return dict(_state)

    with _lock:
        tmp = _make_consistent_copy(vacuum_copy=vacuum_copy)
        try:
            with open(tmp, "rb") as f:
                data = f.read()
            sent = 0
            total_deleted = 0
            last_error = ""

            def _worker(u):
                return _upload_one(u, data, keep_versions=keep_versions, purge_orphans=purge_orphans)

            with ThreadPoolExecutor(max_workers=max(1, min(6, len(MONGODB_URIS)))) as pool:
                futs = {pool.submit(_worker, uri): uri for uri in MONGODB_URIS}
                for fut in futs:
                    try:
                        total_deleted += int(fut.result() or 0)
                        sent += 1
                    except Exception as exc:  # noqa: BLE001
                        last_error = str(exc)[:300]
                        log.warning("MongoDB snapshot upload failed: %s", exc)

            _state["ok"] = sent > 0
            _state["last_error"] = "" if _state["ok"] else last_error
            _state["last_sync"] = datetime.now(timezone.utc).isoformat()
            _state["clusters_synced"] = sent
            _state["old_snapshots_deleted"] = total_deleted
            _state["snapshot_kb"] = round(len(data) / 1024.0, 1)
            if _state["ok"]:
                log.info(
                    "Database snapshot (%s KB) uploaded to %s/%s MongoDB clusters (purged %s old snapshots).",
                    _state["snapshot_kb"], sent, len(MONGODB_URIS), total_deleted,
                )
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return dict(_state)


def purge_and_compact_all_clusters() -> dict:
    """Reclaim SQLite free pages via VACUUM and purge ALL old bloated GridFS snapshots across every MongoDB cluster."""
    try:
        from database import db as _local_db
        _local_db.vacuum_database()
    except Exception:
        pass
    return sync_now(keep_versions=1, vacuum_copy=True, purge_orphans=True)


_pending_sync = False
_sync_thread_lock = threading.Lock()


def trigger_sync_async() -> None:
    """Trigger an immediate background snapshot and upload to MongoDB (or mark dirty on Vercel)."""
    global _pending_sync, _serverless_dirty
    if not MONGODB_URIS:
        return
    if IS_VERCEL:
        _serverless_dirty = True
        return

    _pending_sync = True

    def _debounced_worker():
        global _pending_sync
        with _sync_thread_lock:
            while _pending_sync:
                _pending_sync = False
                try:
                    sync_now()
                except Exception as exc:  # noqa: BLE001
                    log.warning("Debounced MongoDB sync error: %s", exc)

    if _sync_thread_lock.acquire(blocking=False):
        _sync_thread_lock.release()
        threading.Thread(target=_debounced_worker, daemon=True, name="mongo-instant-sync").start()


def flush_if_dirty_sync() -> None:
    """On Vercel serverless, flush any SQLite writes synchronously before returning HTTP response."""
    global _serverless_dirty, _last_loaded_upload_date, _last_fresh_check_ts
    if not IS_VERCEL or not _serverless_dirty or not MONGODB_URIS:
        return
    _serverless_dirty = False
    try:
        res = sync_now()
        if res.get("ok"):
            import time as _t
            _last_loaded_upload_date = datetime.now(timezone.utc)
            _last_fresh_check_ts = _t.monotonic()
    except Exception as exc:
        log.warning("Serverless MongoDB flush failed: %s", exc)


def refresh_if_stale_on_serverless(max_age_sec: float = 8.0) -> bool:
    """On Vercel serverless, hot-swap local /tmp SQLite if another instance uploaded a newer snapshot."""
    global _last_loaded_upload_date, _last_fresh_check_ts
    if not IS_VERCEL or not MONGODB_URIS:
        return False
    import time as _t
    now_m = _t.monotonic()
    path = _db_path()
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return restore_if_missing()
    if (now_m - _last_fresh_check_ts) < max_age_sec:
        return False
    _last_fresh_check_ts = now_m
    try:
        client = _client(MONGODB_URIS[0])
        try:
            files_col = client[MONGODB_DB_NAME][f"{BUCKET}.files"]
            latest = files_col.find_one({"filename": SNAPSHOT_NAME}, sort=[("uploadDate", -1)], projection={"uploadDate": 1})
            if not latest:
                return False
            remote_dt = latest.get("uploadDate")
            if _last_loaded_upload_date is not None and remote_dt is not None:
                r_naive = remote_dt.replace(tzinfo=None) if getattr(remote_dt, "tzinfo", None) else remote_dt
                l_naive = _last_loaded_upload_date.replace(tzinfo=None) if getattr(_last_loaded_upload_date, "tzinfo", None) else _last_loaded_upload_date
                if r_naive <= l_naive:
                    return False
            bucket = _bucket(client)
            grid_out = bucket.get(latest["_id"])
            tmp_dir = os.path.dirname(path)
            os.makedirs(tmp_dir, exist_ok=True)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3", dir=tmp_dir)
            tmp.close()
            with open(tmp.name, "wb") as out:
                out.write(grid_out.read())
            import shutil
            with _lock:
                shutil.move(tmp.name, path)
                for ext in ("-wal", "-shm"):
                    wp = path + ext
                    if os.path.exists(wp):
                        try:
                            os.unlink(wp)
                        except OSError:
                            pass
            _last_loaded_upload_date = remote_dt
            return True
        finally:
            client.close()
    except Exception as exc:
        log.warning("Serverless freshness check failed: %s", exc)
        return False


def _loop(interval: int) -> None:
    # small delay so the app finishes booting first
    _stop.wait(5)
    while not _stop.is_set():
        try:
            sync_now()
        except Exception as exc:  # noqa: BLE001
            _state["last_error"] = str(exc)[:300]
        _stop.wait(interval)


def start_background_sync(interval: int = 60) -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    if not MONGODB_URIS:
        log.info("MongoDB persistence disabled (no URIs).")
        return
    _thread = threading.Thread(target=_loop, args=(interval,), daemon=True, name="mongo-db-sync")
    _thread.start()


def stop_background_sync() -> None:
    _stop.set()


def status() -> dict:
    return dict(_state)


# ── Runtime Config Collection (independent of SQLite GridFS snapshots) ───────

_rc_cache: dict = {}
_rc_cache_ts: float = 0.0
_rc_lock = threading.Lock()
_RC_COLLECTION = "runtime_config"
_RC_DOC_ID = "app_config"


def get_runtime_config(force_refresh: bool = False) -> dict:
    """Fetch live OAuth/SMTP runtime config from MongoDB (60s in-memory cache)."""
    import time as _time
    global _rc_cache, _rc_cache_ts
    now = _time.monotonic()
    with _rc_lock:
        if not force_refresh and _rc_cache and (now - _rc_cache_ts) < 60.0:
            return dict(_rc_cache)

    if not MONGODB_URIS:
        return dict(_rc_cache)

    for uri in MONGODB_URIS:
        try:
            client = _client(uri)
            doc = client[MONGODB_DB_NAME][_RC_COLLECTION].find_one({"_id": _RC_DOC_ID})
            client.close()
            if doc:
                clean = {k: v for k, v in doc.items() if k != "_id"}
                with _rc_lock:
                    _rc_cache = clean
                    _rc_cache_ts = _time.monotonic()
                return dict(clean)
        except Exception as exc:  # noqa: BLE001
            log.warning("MongoDB runtime_config read failed: %s", exc)
    return dict(_rc_cache)


def set_runtime_config(updates: dict) -> dict:
    """Upsert runtime_config keys across all configured MongoDB clusters."""
    import time as _time
    global _rc_cache, _rc_cache_ts
    if not MONGODB_URIS:
        return {"ok": False, "error": "No MongoDB URIs configured", "updated": 0}
    sent = 0
    last_err = ""
    payload = {str(k): str(v) for k, v in (updates or {}).items()}
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    for uri in MONGODB_URIS:
        try:
            client = _client(uri)
            client[MONGODB_DB_NAME][_RC_COLLECTION].update_one(
                {"_id": _RC_DOC_ID},
                {"$set": payload},
                upsert=True,
            )
            client.close()
            sent += 1
        except Exception as exc:  # noqa: BLE001
            last_err = str(exc)[:300]
            log.warning("MongoDB runtime_config write failed: %s", exc)
    if sent > 0:
        with _rc_lock:
            _rc_cache.update(payload)
            _rc_cache_ts = _time.monotonic()
    return {"ok": sent > 0, "clusters_updated": sent, "total_clusters": len(MONGODB_URIS), "error": last_err}
