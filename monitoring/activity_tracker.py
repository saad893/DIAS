"""
DIAS Monitoring - Activity Tracker
=====================================
Author: Syed Saad
Description:
    Tracks the active window title and application name, measuring how long
    the user spends in each application. Works cross-platform:
      - Windows: uses pywin32 (win32gui.GetForegroundWindow)
      - Linux  : uses xdotool / Xlib (falls back to psutil)
      - macOS  : uses AppKit (NSWorkspace)

Event Topics Published:
    "activity.app_changed"  : when the foreground app changes
    "activity.idle_start"   : when user has been idle > idle_threshold seconds
    "activity.idle_end"     : when user becomes active again
    "activity.session_update": periodic summary of app usage times
"""

import sys
import time
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Optional

from core.base_engine import BaseEngine

logger = logging.getLogger("DIAS.ActivityTracker")

# ── Platform detection ────────────────────────────────────────────────────────

def _get_active_window_title() -> Optional[str]:
    """Return the title of the currently focused window (cross-platform)."""
    if sys.platform == "win32":
        return _get_win32_window()
    elif sys.platform == "linux":
        return _get_linux_window()
    elif sys.platform == "darwin":
        return _get_mac_window()
    return "Unknown"


def _get_win32_window() -> Optional[str]:
    try:
        import win32gui
        hwnd = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(hwnd) or "Desktop"
    except ImportError:
        return _fallback_window_via_psutil()
    except Exception:
        return "Unknown"


def _get_linux_window() -> Optional[str]:
    try:
        import subprocess
        result = subprocess.run(
            ["xdotool", "getactivewindow", "getwindowname"],
            capture_output=True, text=True, timeout=1
        )
        if result.returncode == 0:
            return result.stdout.strip() or "Desktop"
    except Exception:
        pass
    return _fallback_window_via_psutil()


def _get_mac_window() -> Optional[str]:
    try:
        from AppKit import NSWorkspace
        active_app = NSWorkspace.sharedWorkspace().activeApplication()
        return active_app.get("NSApplicationName", "Unknown")
    except ImportError:
        return _fallback_window_via_psutil()
    except Exception:
        return "Unknown"


def _fallback_window_via_psutil() -> str:
    """Last resort: find the process with highest CPU as 'active' app."""
    try:
        import psutil
        procs = []
        for p in psutil.process_iter(["name", "cpu_percent"]):
            try:
                procs.append((p.info["cpu_percent"] or 0, p.info["name"]))
            except Exception:
                continue
        if procs:
            procs.sort(reverse=True)
            return procs[0][1]
    except Exception:
        pass
    return "Unknown"


def _extract_app_name(window_title: str) -> str:
    """
    Extract a short app name from a window title.
    E.g. "document.py - Visual Studio Code" → "Visual Studio Code"
         "YouTube - Google Chrome"           → "Google Chrome"
    """
    if not window_title:
        return "Unknown"
    # Most apps put their name after the last " - "
    parts = window_title.rsplit(" - ", 1)
    return parts[-1].strip() if len(parts) > 1 else window_title.strip()


# ── Engine ─────────────────────────────────────────────────────────────────

class ActivityTracker(BaseEngine):
    """
    Polls the active window every `poll_interval` seconds.
    Accumulates per-app time and emits usage events.

    Config:
        poll_interval   : seconds between polls (default 1)
        idle_threshold  : seconds with no window change = idle (default 300)
        summary_interval: seconds between session_update events (default 60)
    """

    def __init__(
        self,
        poll_interval: float = 1.0,
        idle_threshold: int = 300,
        summary_interval: int = 60,
    ):
        super().__init__("ActivityTracker", poll_interval)
        self.idle_threshold = idle_threshold
        self.summary_interval = summary_interval

        # State
        self._current_app: str = ""
        self._current_title: str = ""
        self._app_start_time: datetime = datetime.now()
        self._session_start: datetime = datetime.now()
        self._last_change_time: datetime = datetime.now()
        self._last_summary_time: float = time.time()
        self._is_idle: bool = False

        # Accumulated usage: {app_name: seconds_spent}
        self.usage_log: dict = defaultdict(float)

    def _run(self):
        """Poll active window, detect changes, track idle state."""
        while self.wait(self.poll_interval):
            try:
                title = _get_active_window_title() or "Unknown"
                app = _extract_app_name(title)
                now = datetime.now()

                # Detect app change
                if app != self._current_app:
                    # Credit time to previous app
                    if self._current_app:
                        elapsed = (now - self._app_start_time).total_seconds()
                        self.usage_log[self._current_app] += elapsed

                    self.emit("activity.app_changed", {
                        "previous_app": self._current_app,
                        "current_app": app,
                        "window_title": title,
                        "time_spent_seconds": (now - self._app_start_time).total_seconds()
                        if self._current_app else 0,
                    })

                    self._current_app = app
                    self._current_title = title
                    self._app_start_time = now
                    self._last_change_time = now

                    # Reset idle on activity
                    if self._is_idle:
                        self._is_idle = False
                        self.emit("activity.idle_end", {"app": app})

                # Check idle
                idle_seconds = (now - self._last_change_time).total_seconds()
                if idle_seconds >= self.idle_threshold and not self._is_idle:
                    self._is_idle = True
                    self.emit("activity.idle_start", {
                        "idle_seconds": idle_seconds,
                        "last_app": self._current_app,
                    })

                # Periodic session summary
                if time.time() - self._last_summary_time >= self.summary_interval:
                    self._emit_summary()
                    self._last_summary_time = time.time()

            except Exception as e:
                logger.error(f"ActivityTracker error: {e}")

    def _emit_summary(self):
        """Emit the current session usage summary."""
        # Add time for currently active app
        current_session = dict(self.usage_log)
        if self._current_app:
            elapsed = (datetime.now() - self._app_start_time).total_seconds()
            current_session[self._current_app] = current_session.get(self._current_app, 0) + elapsed

        self.emit("activity.session_update", {
            "session_start": self._session_start.isoformat(),
            "usage": current_session,
            "top_app": max(current_session, key=current_session.get) if current_session else None,
            "total_tracked_seconds": sum(current_session.values()),
            "is_idle": self._is_idle,
        })

    def get_usage_summary(self) -> dict:
        """Public API: return current session app usage."""
        summary = dict(self.usage_log)
        if self._current_app:
            elapsed = (datetime.now() - self._app_start_time).total_seconds()
            summary[self._current_app] = summary.get(self._current_app, 0) + elapsed
        return summary

    def get_current_app(self) -> str:
        return self._current_app

    def status(self) -> dict:
        s = super().status()
        s["current_app"] = self._current_app
        s["is_idle"] = self._is_idle
        s["tracked_apps"] = len(self.usage_log)
        return s
