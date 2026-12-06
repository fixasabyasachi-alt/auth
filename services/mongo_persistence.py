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

from config import MONGODB_URIS, MONGODB_DB_NAME, AUTH_DB_PATH

log = logging.getLogger("elite.mongo_persist")

BUCKET = "db_snapshots"
SNAPSHOT_NAME = "syndex_auth.sqlite3"
KEEP_VERSIONS = 3
_IS_PRODUCTION_HOST = bool(
    os.environ.get("VERCEL")
    or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
    or os.environ.get("RENDER")
    or os.environ.get("SPACE_HOST")
    or os.environ.get("ALLOW_LOCAL_MONGO_SYNC") == "1"
)

_state = {
    "ok": False,
    "last_sync": None,
    "last_error": "",
    "restored": False,
    "uri_count": len(MONGODB_URIS),
    "stats": None,
}
_stop = threading.Event()
_thread: Optional[threading.Thread] = None
_lock = threading.Lock()
_CLIENTS_LOCK = threading.Lock()
_CLIENTS_CACHE: dict = {}
_last_known_stats: dict = {"users": 0, "apps": 0, "creds": 0, "keys": 0, "score": 0}


def _client(uri: str):
    from pymongo import MongoClient
    with _CLIENTS_LOCK:
        cli = _CLIENTS_CACHE.get(uri)
        if cli is not None:
            return cli
        cli = MongoClient(
            uri,
            serverSelectionTimeoutMS=2500,
            connectTimeoutMS=2500,
            socketTimeoutMS=4500,
            maxPoolSize=8,
        )
        _CLIENTS_CACHE[uri] = cli
        return cli


def _drop_client(uri: str) -> None:
    with _CLIENTS_LOCK:
        cli = _CLIENTS_CACHE.pop(uri, None)
    if cli is not None:
        try:
            cli.close()
        except Exception:
            pass


def _bucket(client):
    from gridfs import GridFS
    return GridFS(client[MONGODB_DB_NAME], collection=BUCKET)


def _db_path() -> str:
    return os.path.abspath(AUTH_DB_PATH)


def _inspect_sqlite_file(file_path: str) -> dict:
    """Return non-sensitive row counts for anti-wipe protection & recovery ranking."""
    stats = {"users": 0, "apps": 0, "creds": 0, "keys": 0, "score": 0}
    try:
        con = sqlite3.connect(file_path, timeout=5)
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "platform_users" in tables:
                stats["users"] = int(con.execute("SELECT COUNT(*) FROM platform_users").fetchone()[0])
            if "applications" in tables:
                stats["apps"] = int(con.execute("SELECT COUNT(*) FROM applications").fetchone()[0])
            if "auth_credentials" in tables:
                stats["creds"] = int(con.execute("SELECT COUNT(*) FROM auth_credentials").fetchone()[0])
            if "license_keys" in tables:
                stats["keys"] = int(con.execute("SELECT COUNT(*) FROM license_keys").fetchone()[0])
            stats["score"] = stats["apps"] * 20 + stats["users"] * 10 + stats["creds"] + stats["keys"]
        finally:
            con.close()
    except Exception:
        pass
    return stats


def _inspect_sqlite_bytes(raw: bytes) -> dict:
    if not raw or len(raw) < 100 or not raw.startswith(b"SQLite format 3\x00"):
        return {"users": 0, "apps": 0, "creds": 0, "keys": 0, "score": 0}
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3")
    try:
        tmp.write(raw)
        tmp.close()
        return _inspect_sqlite_file(tmp.name)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def audit_clusters(limit_per_cluster: int = 8) -> list[dict]:
    """Read-only summary of GridFS snapshots & orphan chunks across all configured MongoDB clusters."""
    out = []
    for idx, uri in enumerate(MONGODB_URIS, 1):
        entry = {"cluster": idx, "ok": False, "snapshots": [], "orphans": [], "error": ""}
        try:
            client = _client(uri)
            try:
                db_obj = client[MONGODB_DB_NAME]
                bucket = _bucket(client)
                files_col = db_obj[f"{BUCKET}.files"]
                chunks_col = db_obj[f"{BUCKET}.chunks"]
                live_ids = set()
                for gf in bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).limit(limit_per_cluster):
                    live_ids.add(gf._id)
                    raw = gf.read()
                    st = _inspect_sqlite_bytes(raw)
                    entry["snapshots"].append({
                        "id": str(gf._id),
                        "date": gf.upload_date.isoformat() if gf.upload_date else "",
                        "bytes": len(raw),
                        **st,
                    })
                all_live_ids = {d["_id"] for d in files_col.find({}, {"_id": 1})}
                orphan_groups: dict = {}
                for ch in chunks_col.find({}):
                    fid = ch.get("files_id")
                    if fid not in all_live_ids:
                        orphan_groups.setdefault(fid, []).append(ch)
                for fid, chs in orphan_groups.items():
                    chs.sort(key=lambda x: x.get("n", 0))
                    blob = b"".join(c.get("data", b"") for c in chs)
                    st = _inspect_sqlite_bytes(blob)
                    entry["orphans"].append({
                        "id": str(fid),
                        "bytes": len(blob),
                        **st,
                    })
                entry["ok"] = True
            except Exception:
                _drop_client(uri)
                raise
        except Exception as exc:  # noqa: BLE001
            entry["error"] = str(exc)[:200]
        out.append(entry)
    return out


def _write_restored_bytes(path: str, raw: bytes) -> None:
    import shutil
    tmp_dir = os.path.dirname(path)
    os.makedirs(tmp_dir, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3", dir=tmp_dir)
    tmp.close()
    with open(tmp.name, "wb") as out:
        out.write(raw)
    shutil.move(tmp.name, path)
    for ext in ("-wal", "-shm"):
        wpath = path + ext
        if os.path.exists(wpath):
            try:
                os.unlink(wpath)
            except OSError:
                pass


def restore_if_missing() -> bool:
    """Restore the best valid production snapshot across all configured MongoDB clusters."""
    global _last_remote_upload_date, _last_known_stats
    path = _db_path()
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        _last_known_stats = _inspect_sqlite_file(path)
        _state["stats"] = dict(_last_known_stats)
        return False
    if not MONGODB_URIS:
        return False

    best_latest = None  # (upload_date, stats, raw, cluster_idx)
    best_rich = None    # (score, upload_date, stats, raw, cluster_idx)

    for idx, uri in enumerate(MONGODB_URIS, 1):
        try:
            client = _client(uri)
            try:
                bucket = _bucket(client)
                gf = bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).limit(1)
                latest_list = list(gf)
                if not latest_list:
                    continue
                item = latest_list[0]
                meta = item.metadata or {}
                meta_st = meta.get("stats") if isinstance(meta.get("stats"), dict) else None
                ud = item.upload_date or datetime.min.replace(tzinfo=timezone.utc)
                if meta_st and int(meta_st.get("score") or 0) > 0:
                    # Fast path: trust primary cluster #1 metadata and download ONLY 1 file (<0.4s cold start)
                    raw = item.read()
                    st = _inspect_sqlite_bytes(raw)
                    if st["score"] > 0:
                        best_latest = (ud, st, raw, idx)
                        best_rich = (st["score"], ud, st, raw, idx)
                        break
                # Fallback scan if metadata missing
                for gf2 in bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).limit(3):
                    raw = gf2.read()
                    st = _inspect_sqlite_bytes(raw)
                    if st["score"] <= 0:
                        continue
                    ud2 = gf2.upload_date or datetime.min.replace(tzinfo=timezone.utc)
                    if best_latest is None or ud2 > best_latest[0]:
                        best_latest = (ud2, st, raw, idx)
                    if best_rich is None or (st["score"], ud2) > (best_rich[0], best_rich[1]):
                        best_rich = (st["score"], ud2, st, raw, idx)
            except Exception:
                _drop_client(uri)
                raise
        except Exception as exc:  # noqa: BLE001
            _state["last_error"] = str(exc)[:300]
            log.warning("MongoDB restore scan failed on cluster #%s: %s", idx, exc)

    chosen = None
    recovered_from_richer = False
    if best_latest and best_rich:
        latest_st = best_latest[1]
        rich_st = best_rich[2]
        # Auto-recover if newest snapshot looks like an accidental tiny/empty wipe while another cluster has full prod data
        if latest_st["apps"] <= 2 and latest_st["users"] <= 1 and (rich_st["apps"] >= 4 or rich_st["users"] >= 2):
            chosen = (best_rich[1], rich_st, best_rich[3], best_rich[4])
            recovered_from_richer = True
            log.warning(
                "Detected tiny/wiped latest snapshot (users=%s, apps=%s); auto-recovering richer snapshot from cluster #%s (users=%s, apps=%s, creds=%s).",
                latest_st["users"], latest_st["apps"], best_rich[4], rich_st["users"], rich_st["apps"], rich_st["creds"],
            )
        else:
            chosen = best_latest
    elif best_latest:
        chosen = best_latest

    if not chosen:
        return False

    ud, st, raw, cidx = chosen
    _write_restored_bytes(path, raw)
    _last_remote_upload_date = ud
    _last_known_stats = dict(st)
    _state["restored"] = True
    _state["ok"] = True
    _state["last_error"] = ""
    _state["last_sync"] = datetime.now(timezone.utc).isoformat()
    _state["stats"] = dict(st)
    _state["restored_cluster"] = cidx
    _state["auto_recovered"] = recovered_from_richer
    log.info(
        "Restored database snapshot from MongoDB cluster #%s (%s bytes, users=%s, apps=%s, creds=%s).",
        cidx, os.path.getsize(path), st["users"], st["apps"], st["creds"],
    )
    if recovered_from_richer:
        try:
            sync_now(force=True)
        except Exception:
            pass
    return True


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


def _upload_one(uri: str, data: bytes, *, keep_versions: int = KEEP_VERSIONS, purge_orphans: bool = False, stats: Optional[dict] = None) -> int:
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
                "stats": stats or {},
            },
        )
        # Keep newest N versions (default 25) so accidental overwrites are always recoverable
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
    except Exception:
        _drop_client(uri)
        raise
    return deleted_old


def sync_now(*, keep_versions: int = KEEP_VERSIONS, vacuum_copy: bool = False, purge_orphans: bool = False, force: bool = False) -> dict:
    """Snapshot the SQLite DB and upload it to primary + mirror clusters in parallel (with Anti-Wipe Guard)."""
    from concurrent.futures import ThreadPoolExecutor
    global _last_known_stats

    if not MONGODB_URIS:
        _state["ok"] = False
        _state["last_error"] = "No MongoDB URIs configured"
        return dict(_state)
    if not force and not _IS_PRODUCTION_HOST:
        _state["last_error"] = "Local dev sync blocked (set ALLOW_LOCAL_MONGO_SYNC=1 or force=True to push to production MongoDB)"
        return dict(_state)
    if not os.path.isfile(_db_path()) or os.path.getsize(_db_path()) == 0:
        _state["ok"] = False
        _state["last_error"] = "Local database missing"
        return dict(_state)

    with _lock:
        tmp = _make_consistent_copy(vacuum_copy=vacuum_copy)
        try:
            new_stats = _inspect_sqlite_file(tmp)
            # Anti-Wipe / Anti-Shrink Guard: refuse to overwrite rich production DB with a fresh/tiny DB
            if not force and _last_known_stats.get("score", 0) > 0:
                prev_apps = _last_known_stats.get("apps", 0)
                prev_users = _last_known_stats.get("users", 0)
                if (prev_apps >= 4 and new_stats["apps"] <= 2) or (prev_users >= 3 and new_stats["users"] <= 1):
                    msg = (
                        f"Anti-Wipe Guard blocked sync: refusing to shrink MongoDB from "
                        f"(users={prev_users}, apps={prev_apps}) to (users={new_stats['users']}, apps={new_stats['apps']})."
                    )
                    log.error(msg)
                    _state["last_error"] = msg
                    return dict(_state)

            with open(tmp, "rb") as f:
                data = f.read()
            sent = 0
            total_deleted = 0
            last_error = ""

            def _worker(u):
                return _upload_one(u, data, keep_versions=keep_versions, purge_orphans=purge_orphans, stats=new_stats)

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
            _state["stats"] = dict(new_stats)
            if _state["ok"]:
                _last_known_stats = dict(new_stats)
                log.info(
                    "Database snapshot (%s KB, users=%s, apps=%s) uploaded to %s/%s MongoDB clusters.",
                    _state["snapshot_kb"], new_stats["users"], new_stats["apps"], sent, len(MONGODB_URIS),
                )
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return dict(_state)


def purge_and_compact_all_clusters(*, force: bool = False) -> dict:
    """Reclaim SQLite free pages via VACUUM and purge ALL old GridFS snapshots/backups across every MongoDB cluster."""
    import time as _time
    global _pending_sync, _last_local_epoch
    _pending_sync = False
    try:
        from database import db as _local_db
        _local_db.vacuum_database()
    except Exception:
        pass
    res = sync_now(keep_versions=1, vacuum_copy=True, purge_orphans=True, force=force)
    _last_local_epoch = _time.time()
    if res.get("ok") and MONGODB_URIS and (force or _IS_PRODUCTION_HOST):
        try:
            set_runtime_config({"min_db_epoch": str(_last_local_epoch)})
        except Exception:
            pass
    return res


_pending_sync = False
_sync_thread_lock = threading.Lock()
_IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))
_last_remote_upload_date = None
_last_fresh_check_ts = 0.0
_last_local_epoch = 0.0


def is_dirty() -> bool:
    return bool(_pending_sync)


def flush_if_dirty() -> None:
    """Synchronously flush dirty SQLite writes to MongoDB before a serverless response exits."""
    global _pending_sync
    if not _pending_sync or not MONGODB_URIS:
        return
    _pending_sync = False
    try:
        sync_now()
    except Exception as exc:  # noqa: BLE001
        log.warning("Serverless MongoDB flush error: %s", exc)


def refresh_from_mongo_if_newer(min_interval_sec: float = 12.0) -> bool:
    """On Vercel warm containers, pull a newer snapshot if another lambda wrote or purged MongoDB."""
    import time as _time
    global _last_remote_upload_date, _last_fresh_check_ts, _last_local_epoch
    if not _IS_VERCEL or not MONGODB_URIS or _pending_sync:
        return False
    now = _time.monotonic()
    # Respect purge/delete invalidations immediately across containers via runtime_config
    force_pull = False
    try:
        rc = get_runtime_config()
        min_ep = float(rc.get("min_db_epoch") or 0)
        if min_ep > _last_local_epoch:
            force_pull = True
    except Exception:
        pass
    if not force_pull and (now - _last_fresh_check_ts) < min_interval_sec:
        return False
    _last_fresh_check_ts = now
    try:
        client = _client(MONGODB_URIS[0])
        try:
            bucket = _bucket(client)
            found = list(bucket.find({"filename": SNAPSHOT_NAME}).sort("uploadDate", -1).limit(1))
            if not found:
                return False
            latest = found[0]
            if not force_pull and _last_remote_upload_date is not None and latest.upload_date <= _last_remote_upload_date:
                return False
            path = _db_path()
            tmp_dir = os.path.dirname(path)
            os.makedirs(tmp_dir, exist_ok=True)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3", dir=tmp_dir)
            tmp.close()
            with open(tmp.name, "wb") as out:
                out.write(latest.read())
            import shutil
            with _lock:
                shutil.move(tmp.name, path)
                for ext in ("-wal", "-shm"):
                    wpath = path + ext
                    if os.path.exists(wpath):
                        try:
                            os.unlink(wpath)
                        except OSError:
                            pass
            _last_remote_upload_date = latest.upload_date
            _last_local_epoch = _time.time()
            return True
        except Exception:
            _drop_client(MONGODB_URIS[0])
            raise
    except Exception as exc:  # noqa: BLE001
        log.warning("MongoDB freshness check skipped: %s", exc)
        return False


def trigger_sync_async() -> None:
    """Trigger snapshot upload (async thread on persistent hosts; deferred sync flush on Vercel)."""
    global _pending_sync
    if not MONGODB_URIS or not _IS_PRODUCTION_HOST:
        return

    _pending_sync = True
    if _IS_VERCEL:
        # Vercel freezes background threads after HTTP response; flushed cleanly in after_request!
        return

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
    """Fetch live OAuth/SMTP/Maintenance runtime config from MongoDB (10s in-memory cache)."""
    import time as _time
    global _rc_cache, _rc_cache_ts
    now = _time.monotonic()
    with _rc_lock:
        if not force_refresh and _rc_cache and (now - _rc_cache_ts) < 10.0:
            return dict(_rc_cache)

    if not MONGODB_URIS:
        return dict(_rc_cache)

    for uri in MONGODB_URIS:
        try:
            client = _client(uri)
            doc = client[MONGODB_DB_NAME][_RC_COLLECTION].find_one({"_id": _RC_DOC_ID})
            if doc:
                clean = {k: v for k, v in doc.items() if k != "_id"}
                with _rc_lock:
                    _rc_cache = clean
                    _rc_cache_ts = _time.monotonic()
                return dict(clean)
        except Exception as exc:  # noqa: BLE001
            _drop_client(uri)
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
            sent += 1
        except Exception as exc:  # noqa: BLE001
            _drop_client(uri)
            last_err = str(exc)[:300]
            log.warning("MongoDB runtime_config write failed: %s", exc)
    if sent > 0:
        with _rc_lock:
            _rc_cache.update(payload)
            _rc_cache_ts = _time.monotonic()
    return {"ok": sent > 0, "clusters_updated": sent, "total_clusters": len(MONGODB_URIS), "error": last_err}
