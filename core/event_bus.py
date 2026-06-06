"""
DIAS Core - Event Bus
=====================
Author: Syed Saad
Description:
    Central publish/subscribe event system that decouples all DIAS modules.
    Every module communicates ONLY through the EventBus — no direct imports.

Architecture Pattern: Observer / Pub-Sub
    - Publishers emit events with a topic string and payload dict
    - Subscribers register callbacks for specific topics
    - EventBus dispatches events synchronously in the same thread
    - Thread-safe: uses threading.Lock for subscriber registry
"""

import threading
import logging
from datetime import datetime
from typing import Callable, Dict, List, Any

logger = logging.getLogger("DIAS.EventBus")


class Event:
    """
    Represents a single event flowing through the system.

    Attributes:
        topic   : string identifier like "system.cpu_high" or "file.created"
        payload : dict of arbitrary data attached to the event
        timestamp: when this event was created
        source  : which module emitted this event
    """

    def __init__(self, topic: str, payload: Dict[str, Any], source: str = "unknown"):
        self.topic = topic
        self.payload = payload
        self.source = source
        self.timestamp = datetime.now()

    def __repr__(self):
        return f"<Event topic='{self.topic}' source='{self.source}' at {self.timestamp.strftime('%H:%M:%S')}>"


class EventBus:
    """
    Singleton event bus for inter-module communication.

    Usage:
        bus = EventBus()
        bus.subscribe("system.cpu_high", my_callback)
        bus.publish(Event("system.cpu_high", {"cpu": 95}, source="monitor"))
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._subscribers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()
        self._history: List[Event] = []
        self._max_history = 500
        self._initialized = True
        logger.info("EventBus initialized (singleton)")

    def subscribe(self, topic: str, callback: Callable[[Event], None]) -> None:
        """Register a callback for a topic. Wildcard '*' matches all topics."""
        with self._lock:
            if topic not in self._subscribers:
                self._subscribers[topic] = []
            self._subscribers[topic].append(callback)
        logger.debug(f"Subscribed '{callback.__name__}' to topic '{topic}'")

    def unsubscribe(self, topic: str, callback: Callable) -> None:
        """Remove a previously registered callback."""
        with self._lock:
            if topic in self._subscribers:
                self._subscribers[topic] = [
                    cb for cb in self._subscribers[topic] if cb != callback
                ]

    def publish(self, event: Event) -> int:
        """
        Dispatch an event to all matching subscribers.
        Returns the number of subscribers that received the event.
        Thread-safe dispatch with error isolation per subscriber.
        """
        # Store in history
        with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history.pop(0)
            # Collect callbacks (copy list to avoid lock during dispatch)
            callbacks = list(self._subscribers.get(event.topic, []))
            callbacks += list(self._subscribers.get("*", []))

        count = 0
        for callback in callbacks:
            try:
                callback(event)
                count += 1
            except Exception as e:
                logger.error(
                    f"Error in subscriber '{callback.__name__}' for topic '{event.topic}': {e}"
                )
        return count

    def get_history(self, topic: str = None, limit: int = 100) -> List[Event]:
        """Retrieve recent events, optionally filtered by topic."""
        with self._lock:
            events = self._history[-limit:]
        if topic:
            events = [e for e in events if e.topic == topic]
        return events

    def get_topics(self) -> List[str]:
        """Return all registered topics."""
        with self._lock:
            return list(self._subscribers.keys())


# ── Singleton accessor ──────────────────────────────────────────────────────
def get_bus() -> EventBus:
    """Global accessor for the EventBus singleton."""
    return EventBus()
