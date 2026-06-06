"""
DIAS - Desktop Intelligence & Automation System
================================================
Author  : Syed Saad
Version : 1.0.0
License : Proprietary — All rights reserved by Syed Saad

Entry Point:
    python main.py           → launch full dashboard
    python main.py --no-ui   → run headless (engines only, logs to console)
    python main.py --status  → print engine status and exit

Architecture Overview:
    ┌─────────────────────────────────────────────────────────────────┐
    │                    DIASDashboard (Textual TUI)                  │
    │                   (reads EventBus, renders UI)                  │
    └──────────────────────────┬──────────────────────────────────────┘
                               │  EventBus (pub/sub)
           ┌────────────────┬──┴──────────────┬────────────────┐
           │                │                 │                │
    ┌──────┴──────┐  ┌──────┴──────┐  ┌──────┴──────┐  ┌──────┴──────┐
    │SystemMonitor│  │ActivityTrack│  │FileAutomator│  │StorageManager│
    │  (psutil)   │  │ (win32/xdo) │  │ (watchdog)  │  │  (sqlite3)  │
    └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
           │                │                 │                │
           └────────────────┴──── EventBus ───┴────────────────┘
                                      │
                               ┌──────┴──────┐
                               │ RulesEngine  │
                               │(IF-THEN eval)│
                               └─────────────┘
"""

import sys
import os
import argparse

# Make sure the DIAS root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.logging_setup import setup_logging
from config.settings import load_config
from core.orchestrator import Orchestrator
from monitoring.system_monitor import SystemMonitor
from monitoring.activity_tracker import ActivityTracker
from automation.file_automator import FileAutomator
from rules_engine.engine import RulesEngine
from storage.db_manager import StorageManager


def build_orchestrator(cfg) -> Orchestrator:
    """Wire up all DIAS engines using the loaded configuration."""
    orch = Orchestrator()

    # 1. Storage first — so it can capture events from all other engines
    orch.register(StorageManager(db_path=cfg.storage.db_path))

    # 2. Monitoring engines
    orch.register(SystemMonitor(
        poll_interval=cfg.monitor.poll_interval,
        cpu_threshold=cfg.monitor.cpu_threshold,
        ram_threshold=cfg.monitor.ram_threshold,
        disk_threshold=cfg.monitor.disk_threshold,
        process_interval=cfg.monitor.process_interval,
    ))
    orch.register(ActivityTracker(
        poll_interval=cfg.activity.poll_interval,
        idle_threshold=cfg.activity.idle_threshold,
        summary_interval=cfg.activity.summary_interval,
    ))

    # 3. File automation
    orch.register(FileAutomator(
        watch_paths=cfg.files.watch_paths,
        recursive=cfg.files.recursive,
    ))

    # 4. Rules engine last — processes events from all other engines
    orch.register(RulesEngine())

    return orch


def run_with_ui(orch: Orchestrator) -> None:
    """Start engines then launch the PySide6 dashboard."""
    from ui.dashboard import launch_dashboard

    orch.start_all()
    # launch_dashboard blocks until the window is closed,
    # then calls orch.stop_all() via closeEvent
    launch_dashboard(orchestrator=orch)


def run_headless(orch: Orchestrator) -> None:
    """Start engines in headless mode — useful for servers or testing."""
    import time
    orch.setup_signal_handlers()
    orch.start_all()
    print("DIAS running in headless mode. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(10)
            status = orch.status()
            running = sum(1 for e in status["engines"] if e.get("running"))
            print(f"[DIAS] Engines: {running}/{status['engine_count']} running")
    except KeyboardInterrupt:
        pass
    finally:
        orch.stop_all()


def print_status(orch: Orchestrator) -> None:
    """Print engine status and exit."""
    import json
    orch.start_all()
    import time; time.sleep(1)
    status = orch.status()
    print(json.dumps(status, indent=2))
    orch.stop_all()


def main():
    parser = argparse.ArgumentParser(
        description="DIAS — Desktop Intelligence & Automation System by Syed Saad"
    )
    parser.add_argument("--no-ui", action="store_true", help="Run without the TUI dashboard")
    parser.add_argument("--status", action="store_true", help="Print engine status and exit")
    parser.add_argument("--log-level", default=None, help="Logging level (DEBUG/INFO/WARNING)")
    args = parser.parse_args()

    # Load configuration
    cfg = load_config()
    log_level = args.log_level or cfg.log_level
    setup_logging(log_level)

    print(f"""
╔══════════════════════════════════════════════════════╗
║   🖥  Desktop Intelligence & Automation System       ║
║              DIAS  v{cfg.version}                        ║
║          by  {cfg.owner:<38}║
╚══════════════════════════════════════════════════════╝
""")

    orch = build_orchestrator(cfg)

    if args.status:
        print_status(orch)
    elif args.no_ui:
        run_headless(orch)
    else:
        run_with_ui(orch)


if __name__ == "__main__":
    main()
