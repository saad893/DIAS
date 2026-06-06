"""
DIAS Core - System Orchestrator
================================
Author: Syed Saad
Description:
    The top-level controller that wires together every DIAS engine.
    Acts as the single entry point: start all → run → shutdown cleanly.

    All engines register themselves here. The orchestrator owns the
    startup/shutdown order and exposes a unified status API for the UI.
"""

import logging
import signal
import sys
from typing import List, Dict, Any

from core.base_engine import BaseEngine
from core.event_bus import get_bus, Event

logger = logging.getLogger("DIAS.Orchestrator")


class Orchestrator:
    """
    Manages the full lifecycle of all DIAS engines.

    Usage:
        orch = Orchestrator()
        orch.register(SystemMonitor())
        orch.register(ActivityTracker())
        orch.register(FileAutomator())
        orch.register(RulesEngine())
        orch.start_all()
        # ... UI takes over ...
        orch.stop_all()
    """

    def __init__(self):
        self._engines: List[BaseEngine] = []
        self.bus = get_bus()
        self._running = False

        # Subscribe to critical events for logging
        self.bus.subscribe("engine.started", self._on_engine_event)
        self.bus.subscribe("engine.stopped", self._on_engine_event)

    def register(self, engine: BaseEngine) -> "Orchestrator":
        """Add an engine to the managed pool. Returns self for chaining."""
        self._engines.append(engine)
        logger.info(f"Registered engine: {engine.name}")
        return self

    def start_all(self) -> None:
        """Start every registered engine in registration order."""
        logger.info(f"Starting {len(self._engines)} DIAS engines...")
        self._running = True
        for engine in self._engines:
            try:
                engine.start()
            except Exception as e:
                logger.error(f"Failed to start {engine.name}: {e}")
        self.bus.publish(Event("system.started", {"engine_count": len(self._engines)}, source="Orchestrator"))
        logger.info("All DIAS engines started")

    def stop_all(self) -> None:
        """Stop every engine in reverse order (cleanest shutdown)."""
        logger.info("Shutting down DIAS...")
        self._running = False
        for engine in reversed(self._engines):
            try:
                engine.stop()
            except Exception as e:
                logger.error(f"Error stopping {engine.name}: {e}")
        self.bus.publish(Event("system.stopped", {}, source="Orchestrator"))
        logger.info("DIAS shutdown complete")

    def status(self) -> Dict[str, Any]:
        """Return status of every registered engine."""
        return {
            "running": self._running,
            "engine_count": len(self._engines),
            "engines": [e.status() for e in self._engines],
        }

    def get_engine(self, name: str) -> BaseEngine:
        """Look up an engine by name."""
        for e in self._engines:
            if e.name == name:
                return e
        return None

    def _on_engine_event(self, event: Event) -> None:
        logger.debug(f"Engine event: {event}")

    def setup_signal_handlers(self) -> None:
        """Register OS signal handlers for clean shutdown on Ctrl+C / SIGTERM."""
        def _handler(sig, frame):
            print("\n[DIAS] Shutdown signal received. Stopping...")
            self.stop_all()
            sys.exit(0)

        signal.signal(signal.SIGINT, _handler)
        signal.signal(signal.SIGTERM, _handler)
