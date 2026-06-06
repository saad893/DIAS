"""
DIAS Core - Base Engine
========================
Author: Syed Saad
Description:
    Abstract base class for all DIAS subsystem engines.
    Each engine (monitoring, automation, rules) inherits from this.
    Provides lifecycle management: start → run → stop.
"""

import threading
import logging
from abc import ABC, abstractmethod
from datetime import datetime

from core.event_bus import get_bus, Event


class BaseEngine(ABC):
    """
    Abstract base for all DIAS engines.

    Lifecycle:
        engine.start()  →  spins up background thread calling _run()
        engine.stop()   →  signals _run() to exit cleanly

    Subclasses must implement:
        _run()     : the main loop (called in background thread)
        _setup()   : one-time initialization before the loop starts
        _teardown(): cleanup after the loop exits
    """

    def __init__(self, name: str, poll_interval: float = 1.0):
        self.name = name
        self.poll_interval = poll_interval
        self._running = False
        self._thread: threading.Thread = None
        self._stop_event = threading.Event()
        self.bus = get_bus()
        self.logger = logging.getLogger(f"DIAS.{name}")
        self.started_at: datetime = None

    def start(self) -> None:
        """Start the engine in a background daemon thread."""
        if self._running:
            self.logger.warning(f"{self.name} is already running")
            return
        self._stop_event.clear()
        self._running = True
        self.started_at = datetime.now()
        self._setup()
        self._thread = threading.Thread(
            target=self._safe_run, name=f"DIAS-{self.name}", daemon=True
        )
        self._thread.start()
        self.logger.info(f"{self.name} started")
        self.bus.publish(Event(f"engine.started", {"engine": self.name}, source=self.name))

    def stop(self) -> None:
        """Signal the engine to stop and wait for it to exit."""
        if not self._running:
            return
        self._running = False
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        self._teardown()
        self.logger.info(f"{self.name} stopped")
        self.bus.publish(Event(f"engine.stopped", {"engine": self.name}, source=self.name))

    def _safe_run(self) -> None:
        """Wrapper that catches unhandled exceptions so the thread doesn't die silently."""
        try:
            self._run()
        except Exception as e:
            self.logger.critical(f"Unhandled exception in {self.name}: {e}", exc_info=True)
            self._running = False

    def emit(self, topic: str, payload: dict) -> None:
        """Convenience method: publish an event from this engine."""
        self.bus.publish(Event(topic, payload, source=self.name))

    def wait(self, seconds: float) -> bool:
        """
        Sleep for `seconds` seconds, but wake up immediately if stop() is called.
        Returns True if we should continue, False if stopped.
        """
        return not self._stop_event.wait(timeout=seconds)

    @abstractmethod
    def _run(self) -> None:
        """Main engine loop. Must check self._running or use self.wait()."""

    def _setup(self) -> None:
        """Optional: one-time init before the engine loop starts."""

    def _teardown(self) -> None:
        """Optional: cleanup after the engine loop exits."""

    @property
    def uptime(self) -> float:
        """Seconds since this engine started."""
        if not self.started_at:
            return 0.0
        return (datetime.now() - self.started_at).total_seconds()

    def status(self) -> dict:
        """Return a dict describing this engine's current state."""
        return {
            "name": self.name,
            "running": self._running,
            "uptime_seconds": round(self.uptime, 1),
        }
