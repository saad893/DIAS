"""
DIAS Rules Engine - Rule Definitions
=======================================
Author: Syed Saad
Description:
    Defines the Rule data model and built-in condition/action functions.
    A Rule is an IF-THEN pair:
      - condition: a callable(event) → bool
      - action   : a callable(event) → None
      - trigger  : which EventBus topic this rule listens to

Design Philosophy:
    Rules are plain Python dataclasses, not magic DSL objects.
    This makes them easy to read, write, extend, and serialize to JSON.
    Power users can define rules in Python; casual users use the GUI rule builder.

Rule Example:
    Rule(
        name="Move PDFs to Documents",
        trigger="file.created",
        condition=lambda e: e.payload.get("extension") == "pdf",
        action=lambda e: move_file(e.payload, "/home/user/Documents"),
        enabled=True,
    )
"""

import logging
from dataclasses import dataclass, field
from typing import Callable, Optional, Any
from datetime import datetime

logger = logging.getLogger("DIAS.Rules")


@dataclass
class Rule:
    """
    A single IF-THEN automation rule.

    Fields:
        name        : human-readable rule name
        trigger     : EventBus topic this rule subscribes to (or '*' for all)
        condition   : callable(Event) → bool — the IF check
        action      : callable(Event) → any — the THEN action
        enabled     : if False, rule is skipped without being deleted
        description : optional human-readable description
        created_at  : when this rule was created
        run_count   : how many times this rule has fired
        last_fired  : timestamp of last execution
    """
    name: str
    trigger: str
    condition: Callable
    action: Callable
    enabled: bool = True
    description: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    run_count: int = field(default=0, init=False)
    last_fired: Optional[datetime] = field(default=None, init=False)

    def evaluate(self, event) -> bool:
        """Check if this rule's condition matches the given event."""
        if not self.enabled:
            return False
        try:
            return bool(self.condition(event))
        except Exception as e:
            logger.error(f"Rule '{self.name}' condition error: {e}")
            return False

    def execute(self, event) -> Any:
        """Run the rule's action for the given event."""
        try:
            result = self.action(event)
            self.run_count += 1
            self.last_fired = datetime.now()
            logger.info(f"Rule fired: '{self.name}' (trigger={event.topic})")
            return result
        except Exception as e:
            logger.error(f"Rule '{self.name}' action error: {e}")
            return None

    def to_dict(self) -> dict:
        """Serialize to a JSON-safe dict (conditions/actions stored as strings)."""
        return {
            "name": self.name,
            "trigger": self.trigger,
            "enabled": self.enabled,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "run_count": self.run_count,
            "last_fired": self.last_fired.isoformat() if self.last_fired else None,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Built-in Condition Factories
# These return lambda/closure functions suitable for use as Rule.condition.
# ─────────────────────────────────────────────────────────────────────────────

def condition_file_extension(ext: str) -> Callable:
    """IF file extension == ext"""
    ext = ext.lower().lstrip(".")
    return lambda e: e.payload.get("extension", "").lower() == ext


def condition_cpu_above(threshold: float) -> Callable:
    """IF CPU percent > threshold"""
    return lambda e: e.payload.get("cpu_percent", 0) > threshold


def condition_ram_above(threshold: float) -> Callable:
    """IF RAM percent > threshold"""
    return lambda e: e.payload.get("ram_percent", 0) > threshold


def condition_app_is(app_name: str) -> Callable:
    """IF active app name contains app_name (case-insensitive)"""
    name_lower = app_name.lower()
    return lambda e: name_lower in e.payload.get("current_app", "").lower()


def condition_idle_longer_than(seconds: int) -> Callable:
    """IF idle time exceeds N seconds"""
    return lambda e: e.payload.get("idle_seconds", 0) >= seconds


def condition_file_in_directory(directory: str) -> Callable:
    """IF file's parent directory is `directory`"""
    import os
    return lambda e: os.path.normpath(e.payload.get("directory", "")) == os.path.normpath(directory)


def condition_filename_contains(substr: str) -> Callable:
    """IF filename contains substr (case-insensitive)"""
    return lambda e: substr.lower() in e.payload.get("filename", "").lower()


def condition_always() -> Callable:
    """Always true — useful for 'log everything' rules"""
    return lambda e: True


def condition_and(*conditions: Callable) -> Callable:
    """Combine multiple conditions with logical AND"""
    return lambda e: all(c(e) for c in conditions)


def condition_or(*conditions: Callable) -> Callable:
    """Combine multiple conditions with logical OR"""
    return lambda e: any(c(e) for c in conditions)


# ─────────────────────────────────────────────────────────────────────────────
# Built-in Action Factories
# These return lambda/closure functions suitable for use as Rule.action.
# ─────────────────────────────────────────────────────────────────────────────

def action_move_to(dest_dir: str) -> Callable:
    """Move the file in the event payload to dest_dir."""
    from automation.file_actions import move_file
    return lambda e: move_file(e.payload, dest_dir)


def action_copy_to(dest_dir: str) -> Callable:
    """Copy the file in the event payload to dest_dir."""
    from automation.file_actions import copy_file
    return lambda e: copy_file(e.payload, dest_dir)


def action_log_event(label: str = "RULE") -> Callable:
    """Log the event to the file_events log."""
    from automation.file_actions import log_file_event
    def _log(event):
        payload = dict(event.payload)
        payload["rule_label"] = label
        return log_file_event(payload)
    return _log


def action_organize_by_extension() -> Callable:
    """Move file into a subdirectory named after its extension."""
    from automation.file_actions import organize_by_extension
    return lambda e: organize_by_extension(e.payload)


def action_print_alert(message: str) -> Callable:
    """Print an alert message (useful for debugging rules)."""
    def _alert(event):
        print(f"\n[DIAS ALERT] {message}")
        print(f"  Event: {event.topic} | Payload: {event.payload}")
    return _alert


def action_emit_event(topic: str, extra_payload: dict = None) -> Callable:
    """Emit a new custom event on the bus (for chaining rules)."""
    from core.event_bus import get_bus, Event
    def _emit(event):
        payload = dict(event.payload)
        if extra_payload:
            payload.update(extra_payload)
        get_bus().publish(Event(topic, payload, source="RuleAction"))
    return _emit
