"""
DIAS Automation - File Automator
===================================
Author: Syed Saad
Description:
    Watches specified directories for file system events using the watchdog
    library. Translates raw watchdog events into DIAS EventBus events so
    the Rules Engine can act on them.

Watchdog Integration:
    watchdog.observers.Observer → runs in its own thread
    watchdog.events.FileSystemEventHandler → our bridge to the EventBus

Event Topics Published:
    "file.created"   : a new file appeared in a watched directory
    "file.modified"  : an existing file was changed
    "file.deleted"   : a file was removed
    "file.moved"     : a file was renamed/moved
    "file.dir_created": a new subdirectory was created
"""

import os
import logging
from pathlib import Path
from typing import List

from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
    DirCreatedEvent,
)

from core.base_engine import BaseEngine
from core.event_bus import get_bus, Event

logger = logging.getLogger("DIAS.FileAutomator")


class _DIASFileHandler(FileSystemEventHandler):
    """
    Bridges watchdog events → DIAS EventBus events.
    One handler instance is shared across all watched paths.
    """

    def __init__(self, bus, watch_path: str):
        super().__init__()
        self.bus = bus
        self.watch_path = watch_path

    def _build_payload(self, event) -> dict:
        """Extract common file metadata from a watchdog event."""
        path = Path(event.src_path)
        return {
            "path": str(path),
            "filename": path.name,
            "extension": path.suffix.lower().lstrip("."),
            "directory": str(path.parent),
            "watch_path": self.watch_path,
            "is_directory": event.is_directory,
            "size_bytes": path.stat().st_size if path.exists() else 0,
        }

    def on_created(self, event):
        payload = self._build_payload(event)
        topic = "file.dir_created" if event.is_directory else "file.created"
        self.bus.publish(Event(topic, payload, source="FileAutomator"))
        logger.debug(f"File created: {event.src_path}")

    def on_modified(self, event):
        if not event.is_directory:
            payload = self._build_payload(event)
            self.bus.publish(Event("file.modified", payload, source="FileAutomator"))

    def on_deleted(self, event):
        path = Path(event.src_path)
        payload = {
            "path": str(path),
            "filename": path.name,
            "extension": path.suffix.lower().lstrip("."),
            "directory": str(path.parent),
            "watch_path": self.watch_path,
            "is_directory": event.is_directory,
            "size_bytes": 0,
        }
        self.bus.publish(Event("file.deleted", payload, source="FileAutomator"))

    def on_moved(self, event):
        src = Path(event.src_path)
        dest = Path(event.dest_path)
        payload = {
            "path": str(src),
            "dest_path": str(dest),
            "filename": src.name,
            "dest_filename": dest.name,
            "extension": dest.suffix.lower().lstrip("."),
            "directory": str(src.parent),
            "dest_directory": str(dest.parent),
            "watch_path": self.watch_path,
            "is_directory": event.is_directory,
        }
        self.bus.publish(Event("file.moved", payload, source="FileAutomator"))


class FileAutomator(BaseEngine):
    """
    Manages watchdog observers for one or more directories.
    New watch paths can be added at runtime.

    Config:
        watch_paths : list of directory paths to watch (default: user home + downloads)
        recursive   : whether to watch subdirectories (default: True)
    """

    def __init__(self, watch_paths: List[str] = None, recursive: bool = True):
        super().__init__("FileAutomator", poll_interval=1.0)
        self.recursive = recursive

        # Default watch paths: home dir and downloads
        if watch_paths is None:
            home = str(Path.home())
            downloads = str(Path.home() / "Downloads")
            watch_paths = [p for p in [home, downloads] if os.path.exists(p)]

        self.watch_paths = watch_paths
        self._observer: Observer = None
        self._watched_paths = []

    def _setup(self):
        self._observer = Observer()
        for path in self.watch_paths:
            self._add_watch(path)
        self._observer.start()
        logger.info(f"Watchdog observer started on {len(self._watched_paths)} paths")

    def _add_watch(self, path: str) -> bool:
        """Add a directory to the watchdog observer."""
        if not os.path.isdir(path):
            logger.warning(f"Watch path does not exist, skipping: {path}")
            return False
        handler = _DIASFileHandler(self.bus, watch_path=path)
        self._observer.schedule(handler, path, recursive=self.recursive)
        self._watched_paths.append(path)
        logger.info(f"Watching: {path} (recursive={self.recursive})")
        return True

    def add_watch_path(self, path: str) -> bool:
        """
        Dynamically add a new path to watch at runtime.
        Returns True if successfully added.
        """
        if self._observer and os.path.isdir(path):
            result = self._add_watch(path)
            self.emit("file.watch_added", {"path": path, "success": result})
            return result
        return False

    def _run(self):
        """Keep the engine alive while watchdog observer runs in its own thread."""
        while self.wait(1.0):
            if self._observer and not self._observer.is_alive():
                logger.error("Watchdog observer died unexpectedly — restarting")
                self._observer = Observer()
                for path in self.watch_paths:
                    self._add_watch(path)
                self._observer.start()

    def _teardown(self):
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=3)
            logger.info("Watchdog observer stopped")

    def status(self) -> dict:
        s = super().status()
        s["watched_paths"] = self._watched_paths
        s["observer_alive"] = self._observer.is_alive() if self._observer else False
        return s
