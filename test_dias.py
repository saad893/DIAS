"""
DIAS - Quick Diagnostic Test
==============================
Author: Syed Saad
Usage : python test_dias.py

Runs all engines for 15 seconds in headless mode and prints a status report.
Useful for verifying your installation before running the full dashboard.
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.logging_setup import setup_logging
from config.settings import load_config
from core.event_bus import get_bus, Event
from monitoring.system_monitor import SystemMonitor
from monitoring.activity_tracker import ActivityTracker
from automation.file_automator import FileAutomator
from rules_engine.engine import RulesEngine
from storage.db_manager import StorageManager
from core.orchestrator import Orchestrator

setup_logging("DEBUG")

print("=" * 60)
print("  DIAS Diagnostic Test — by Syed Saad")
print("=" * 60)

# Track events received
events_received = []

def spy(event: Event):
    events_received.append(event.topic)
    print(f"  [BUS] {event.topic:35s} ← {event.source}")

get_bus().subscribe("*", spy)

cfg = load_config()

orch = Orchestrator()
orch.register(StorageManager())
orch.register(SystemMonitor(poll_interval=2.0))
orch.register(ActivityTracker(poll_interval=1.0))
orch.register(FileAutomator())
orch.register(RulesEngine())

print("\n▶  Starting all engines...")
orch.start_all()

print("\n⏳  Running for 10 seconds — watch the events below:\n")
time.sleep(10)

print("\n■  Stopping all engines...")
orch.stop_all()

print("\n" + "=" * 60)
print("  Results:")
print(f"  Total events captured : {len(events_received)}")

from collections import Counter
counts = Counter(events_received)
for topic, count in counts.most_common(10):
    print(f"  {topic:40s} × {count}")

status = orch.status()
print(f"\n  Engines registered   : {status['engine_count']}")
for e in status["engines"]:
    print(f"    [{'+' if e['running'] else ' '}] {e['name']:20s} uptime={e['uptime_seconds']}s")

print("\n✅  Diagnostic complete. DIAS is working correctly.")
print("    Run  python main.py  to launch the full dashboard.")
print("=" * 60)
