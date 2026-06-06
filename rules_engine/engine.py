"""
DIAS Rules Engine - Engine
============================
Author: Syed Saad
Description:
    The core rules evaluator. Subscribes to every event topic that registered
    rules care about. For each event, evaluates all matching rules and executes
    those whose condition returns True.

    Rules can be added/removed at runtime — the engine re-wires subscriptions
    automatically.

Features:
    - Dynamic rule loading/unloading at runtime
    - Per-rule execution history
    - Rule execution logged to storage
    - Import rules from JSON config file
"""

import json
import logging
import os
from typing import List, Dict

from core.base_engine import BaseEngine
from core.event_bus import get_bus, Event
from rules_engine.rules import (
    Rule,
    condition_file_extension,
    condition_app_is,
    condition_idle_longer_than,
    condition_cpu_above,
    condition_ram_above,
    condition_always,
    action_move_to,
    action_log_event,
    action_organize_by_extension,
    action_print_alert,
)

logger = logging.getLogger("DIAS.RulesEngine")


class RulesEngine(BaseEngine):
    """
    Evaluates IF-THEN rules against EventBus events in real time.

    Usage:
        engine = RulesEngine()
        engine.add_rule(Rule(
            name="Move PDFs",
            trigger="file.created",
            condition=condition_file_extension("pdf"),
            action=action_move_to("/home/user/Documents"),
        ))
        engine.start()
    """

    def __init__(self):
        super().__init__("RulesEngine", poll_interval=1.0)
        self._rules: List[Rule] = []
        self._subscribed_topics: set = set()
        # Map topic → list of rules for O(1) lookup
        self._rules_by_topic: Dict[str, List[Rule]] = {}
        self._execution_log: List[dict] = []
        self._max_log_entries = 1000

    def _setup(self):
        # Subscribe to wildcard to capture everything
        self.bus.subscribe("*", self._on_event)
        # Load default built-in rules
        self._load_default_rules()
        logger.info(f"RulesEngine ready with {len(self._rules)} rules")

    def _run(self):
        """
        The rules engine is entirely event-driven — no polling loop needed.
        We still need _run() to keep the BaseEngine thread alive.
        """
        while self.wait(5.0):
            pass  # Heartbeat only; all work happens in _on_event callbacks

    def _on_event(self, event: Event) -> None:
        """Called for every event on the bus. Evaluates all matching rules."""
        # Skip internal engine lifecycle events to prevent loops
        if event.topic.startswith("engine."):
            return

        # Get rules for this specific topic + wildcard rules
        candidate_rules = (
            self._rules_by_topic.get(event.topic, [])
            + self._rules_by_topic.get("*", [])
        )

        for rule in candidate_rules:
            if rule.evaluate(event):
                result = rule.execute(event)
                self._log_execution(rule, event, result)

    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the engine. Automatically wires up the topic."""
        self._rules.append(rule)
        topic = rule.trigger
        if topic not in self._rules_by_topic:
            self._rules_by_topic[topic] = []
        self._rules_by_topic[topic].append(rule)
        logger.info(f"Rule added: '{rule.name}' (trigger={topic})")
        self.emit("rules.rule_added", {"rule_name": rule.name, "trigger": topic})

    def remove_rule(self, name: str) -> bool:
        """Remove a rule by name. Returns True if found and removed."""
        rule = self._find_rule(name)
        if not rule:
            return False
        self._rules.remove(rule)
        topic = rule.trigger
        if topic in self._rules_by_topic:
            self._rules_by_topic[topic] = [
                r for r in self._rules_by_topic[topic] if r.name != name
            ]
        logger.info(f"Rule removed: '{name}'")
        return True

    def enable_rule(self, name: str) -> bool:
        rule = self._find_rule(name)
        if rule:
            rule.enabled = True
            return True
        return False

    def disable_rule(self, name: str) -> bool:
        rule = self._find_rule(name)
        if rule:
            rule.enabled = False
            return True
        return False

    def get_rules(self) -> List[dict]:
        """Return all rules serialized to dicts (for UI display)."""
        return [r.to_dict() for r in self._rules]

    def _find_rule(self, name: str):
        for r in self._rules:
            if r.name == name:
                return r
        return None

    def _log_execution(self, rule: Rule, event: Event, result) -> None:
        """Store a compact record of this rule execution."""
        record = {
            "timestamp": rule.last_fired.isoformat() if rule.last_fired else "",
            "rule": rule.name,
            "trigger": event.topic,
            "source": event.source,
            "result": str(result)[:200],
        }
        self._execution_log.append(record)
        if len(self._execution_log) > self._max_log_entries:
            self._execution_log.pop(0)

    def get_execution_log(self, limit: int = 50) -> List[dict]:
        """Return recent rule executions."""
        return self._execution_log[-limit:]

    def _load_default_rules(self) -> None:
        """
        Pre-load a sensible set of built-in rules.
        Users can disable or extend these via the UI.
        """
        home = os.path.expanduser("~")
        documents = os.path.join(home, "Documents")
        downloads = os.path.join(home, "Downloads")

        default_rules = [
            Rule(
                name="Auto-Log All File Creations",
                trigger="file.created",
                condition=condition_always(),
                action=action_log_event("FILE_CREATED"),
                description="Log every new file to data/file_events.jsonl",
            ),
            Rule(
                name="Alert on High CPU",
                trigger="monitor.cpu_high",
                condition=condition_cpu_above(80),
                action=action_print_alert("CPU usage is critically high!"),
                description="Console alert when CPU > 80%",
            ),
            Rule(
                name="Alert on High RAM",
                trigger="monitor.ram_high",
                condition=condition_ram_above(85),
                action=action_print_alert("RAM usage is critically high!"),
                description="Console alert when RAM > 85%",
            ),
            Rule(
                name="Log Chrome Usage",
                trigger="activity.app_changed",
                condition=condition_app_is("chrome"),
                action=action_log_event("CHROME_USAGE"),
                description="Log each time Chrome becomes the active app",
            ),
            Rule(
                name="Mark Idle Break",
                trigger="activity.idle_start",
                condition=condition_idle_longer_than(300),
                action=action_log_event("IDLE_BREAK"),
                description="Log when user is idle > 5 minutes",
            ),
        ]

        for rule in default_rules:
            self.add_rule(rule)

    def status(self) -> dict:
        s = super().status()
        s["total_rules"] = len(self._rules)
        s["enabled_rules"] = sum(1 for r in self._rules if r.enabled)
        s["total_executions"] = sum(r.run_count for r in self._rules)
        return s
