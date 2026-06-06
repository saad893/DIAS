"""
DIAS Storage - Database Manager
==================================
Author: Syed Saad
Description:
    Persistent storage layer using SQLite via Python's stdlib sqlite3.
    Subscribes to key EventBus events and writes records automatically.
    Also provides query APIs for the UI dashboard.

Database Schema:
    system_snapshots  : CPU/RAM/disk readings over time
    app_usage         : time spent per application per day
    file_events       : file creation/modification/deletion events
    rule_executions   : which rules fired and when
    alerts            : high-threshold alerts history

Design Notes:
    - Single SQLite file in data/dias.db
    - All writes are batched with a short flush interval (5s) to avoid I/O storms
    - Thread-safe: uses a single connection with check_same_thread=False
      and a write lock
"""

import sqlite3
import threading
import logging
import json
import os
from datetime import datetime, date
from typing import List, Dict, Any, Optional

from core.base_engine import BaseEngine
from core.event_bus import get_bus, Event

logger = logging.getLogger("DIAS.Storage")

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "dias.db")


class StorageManager(BaseEngine):
    """
    Listens to EventBus and persists events to SQLite.
    Provides query methods for the UI.
    """

    def __init__(self, db_path: str = None):
        super().__init__("StorageManager", poll_interval=5.0)
        self.db_path = db_path or DB_PATH
        self._conn: sqlite3.Connection = None
        self._write_lock = threading.Lock()
        self._pending_snapshots: List[dict] = []
        self._pending_file_events: List[dict] = []
        self._pending_rule_execs: List[dict] = []
        self._pending_app_usage: List[dict] = []

    def _setup(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._create_tables()

        # Subscribe to events we want to persist
        self.bus.subscribe("monitor.snapshot", self._on_snapshot)
        self.bus.subscribe("file.created", self._on_file_event)
        self.bus.subscribe("file.modified", self._on_file_event)
        self.bus.subscribe("file.deleted", self._on_file_event)
        self.bus.subscribe("file.moved", self._on_file_event)
        self.bus.subscribe("activity.app_changed", self._on_app_changed)
        self.bus.subscribe("monitor.cpu_high", self._on_alert)
        self.bus.subscribe("monitor.ram_high", self._on_alert)
        self.bus.subscribe("monitor.disk_high", self._on_alert)
        logger.info(f"StorageManager connected to DB: {self.db_path}")

    def _create_tables(self):
        """Create all tables if they don't exist."""
        cursor = self._conn.cursor()
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS system_snapshots (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ts        TEXT NOT NULL,
                cpu       REAL,
                ram       REAL,
                disk      REAL,
                ram_used  REAL,
                disk_free REAL
            );

            CREATE TABLE IF NOT EXISTS app_usage (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                ts         TEXT NOT NULL,
                date       TEXT NOT NULL,
                app_name   TEXT NOT NULL,
                from_app   TEXT,
                window_title TEXT,
                duration_s REAL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS file_events (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ts        TEXT NOT NULL,
                event_type TEXT NOT NULL,
                path      TEXT,
                filename  TEXT,
                extension TEXT,
                directory TEXT,
                size_bytes INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS alerts (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ts        TEXT NOT NULL,
                alert_type TEXT NOT NULL,
                value     REAL,
                threshold REAL
            );

            CREATE INDEX IF NOT EXISTS idx_snapshots_ts ON system_snapshots(ts);
            CREATE INDEX IF NOT EXISTS idx_file_events_ts ON file_events(ts);
            CREATE INDEX IF NOT EXISTS idx_app_usage_date ON app_usage(date);
        """)
        self._conn.commit()

    def _run(self):
        """Periodically flush pending writes to disk."""
        while self.wait(self.poll_interval):
            self._flush()

    def _flush(self):
        """Batch-write all pending records in a single transaction."""
        with self._write_lock:
            snapshots = self._pending_snapshots[:]
            file_events = self._pending_file_events[:]
            app_usage = self._pending_app_usage[:]
            self._pending_snapshots.clear()
            self._pending_file_events.clear()
            self._pending_app_usage.clear()

        try:
            cursor = self._conn.cursor()
            if snapshots:
                cursor.executemany(
                    "INSERT INTO system_snapshots (ts, cpu, ram, disk, ram_used, disk_free) VALUES (?,?,?,?,?,?)",
                    snapshots,
                )
            if file_events:
                cursor.executemany(
                    "INSERT INTO file_events (ts, event_type, path, filename, extension, directory, size_bytes) VALUES (?,?,?,?,?,?,?)",
                    file_events,
                )
            if app_usage:
                cursor.executemany(
                    "INSERT INTO app_usage (ts, date, app_name, from_app, window_title, duration_s) VALUES (?,?,?,?,?,?)",
                    app_usage,
                )
            self._conn.commit()
        except Exception as e:
            logger.error(f"DB flush error: {e}")

    # ── Event Handlers ─────────────────────────────────────────────────────────

    def _on_snapshot(self, event: Event):
        p = event.payload
        row = (
            p.get("timestamp", datetime.now().isoformat()),
            p["cpu"]["percent"],
            p["ram"]["percent"],
            p["disk"]["percent"],
            p["ram"]["used_gb"],
            p["disk"]["free_gb"],
        )
        with self._write_lock:
            self._pending_snapshots.append(row)

    def _on_file_event(self, event: Event):
        p = event.payload
        row = (
            datetime.now().isoformat(),
            event.topic.split(".")[-1],   # "created", "modified", etc.
            p.get("path", ""),
            p.get("filename", ""),
            p.get("extension", ""),
            p.get("directory", ""),
            p.get("size_bytes", 0),
        )
        with self._write_lock:
            self._pending_file_events.append(row)

    def _on_app_changed(self, event: Event):
        p = event.payload
        row = (
            datetime.now().isoformat(),
            date.today().isoformat(),
            p.get("current_app", ""),
            p.get("previous_app", ""),
            p.get("window_title", ""),
            p.get("time_spent_seconds", 0),
        )
        with self._write_lock:
            self._pending_app_usage.append(row)

    def _on_alert(self, event: Event):
        p = event.payload
        cursor = self._conn.cursor()
        cursor.execute(
            "INSERT INTO alerts (ts, alert_type, value, threshold) VALUES (?,?,?,?)",
            (
                datetime.now().isoformat(),
                event.topic,
                p.get("cpu_percent") or p.get("ram_percent") or p.get("disk_percent", 0),
                p.get("threshold", 0),
            ),
        )
        self._conn.commit()

    # ── Query API (for UI) ─────────────────────────────────────────────────────

    def get_recent_snapshots(self, limit: int = 60) -> List[dict]:
        """Get the N most recent system snapshots."""
        cursor = self._conn.cursor()
        rows = cursor.execute(
            "SELECT * FROM system_snapshots ORDER BY ts DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def get_app_usage_today(self) -> List[dict]:
        """Return aggregated app usage for today."""
        cursor = self._conn.cursor()
        rows = cursor.execute(
            """
            SELECT app_name, SUM(duration_s) as total_seconds, COUNT(*) as switches
            FROM app_usage
            WHERE date = ?
            GROUP BY app_name
            ORDER BY total_seconds DESC
            """,
            (date.today().isoformat(),),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_recent_file_events(self, limit: int = 50) -> List[dict]:
        """Get the N most recent file events."""
        cursor = self._conn.cursor()
        rows = cursor.execute(
            "SELECT * FROM file_events ORDER BY ts DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_recent_alerts(self, limit: int = 20) -> List[dict]:
        cursor = self._conn.cursor()
        rows = cursor.execute(
            "SELECT * FROM alerts ORDER BY ts DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_cpu_history(self, limit: int = 60) -> List[float]:
        rows = self.get_recent_snapshots(limit)
        return [r["cpu"] for r in rows]

    def _teardown(self):
        self._flush()  # Final flush before closing
        if self._conn:
            self._conn.close()
        logger.info("StorageManager: DB connection closed")
