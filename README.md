# 🖥 Desktop Intelligence & Automation System (DIAS)

<div align="center">

![DIAS Banner](https://img.shields.io/badge/DIAS-v1.0.0-blue?style=for-the-badge&logo=python)
![Python](https://img.shields.io/badge/Python-3.9%2B-yellow?style=for-the-badge&logo=python)
![License](https://img.shields.io/badge/License-Proprietary-red?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Windows%20|%20Linux%20|%20macOS-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Production--Ready-brightgreen?style=for-the-badge)

**A real-world, event-driven desktop automation & intelligence platform**

*Built with psutil · watchdog · Textual · SQLite · pure Python*

---

**Author & Owner: Syed Saad**  
*All rights reserved. Original library credits: psutil, watchdog, Textual, durable_rules, pywin32 authors.*

</div>

---

## 📋 Table of Contents

- [What is DIAS?](#-what-is-dias)
- [Feature Overview](#-feature-overview)
- [System Architecture](#-system-architecture)
- [Folder Structure](#-folder-structure)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Module Deep Dives](#-module-deep-dives)
  - [EventBus (Core)](#eventbus--core-communication)
  - [System Monitor](#system-monitor)
  - [Activity Tracker](#activity-tracker)
  - [File Automator](#file-automator)
  - [Rules Engine](#rules-engine)
  - [Storage Manager](#storage-manager)
  - [Dashboard UI](#dashboard-ui)
- [Rule System Guide](#-rule-system-guide)
- [Configuration Reference](#-configuration-reference)
- [Running Modes](#-running-modes)
- [Data & Logs](#-data--logs)
- [Extending DIAS](#-extending-dias)
- [Troubleshooting](#-troubleshooting)

---

## 🎯 What is DIAS?

DIAS is a **production-style desktop automation system** that intelligently monitors your computer, tracks your activity, watches your filesystem, and executes IF-THEN automation rules — all in real time, all offline, all in Python.

It combines five battle-tested libraries into one coherent, event-driven architecture:

| Library | Purpose in DIAS |
|---------|----------------|
| **psutil** | CPU, RAM, disk, process monitoring |
| **watchdog** | File system event detection |
| **Textual** | Rich terminal dashboard UI |
| **pywin32** | Windows active-window detection |
| **durable_rules** *(patterns adapted)* | IF-THEN rule evaluation concepts |

> **This is not a student project.** DIAS demonstrates event-driven system design, modular Python architecture, background threading, persistent storage, and real-time UI updates — the same patterns used in production desktop agents and DevOps monitoring tools.

---

## ✨ Feature Overview

```
📊 Real-time System Monitoring    Track CPU%, RAM%, disk usage, network I/O
⌚ App Activity Tracking          Measure time spent per application, detect idle
📁 File System Automation         Detect file create/modify/delete/move events
⚡ IF-THEN Rule Engine            Trigger actions automatically based on events
🗄  Persistent Storage             SQLite database for all historical data
🖥  Live Terminal Dashboard        Beautiful TUI with live-updating panels
🔄 Event-Driven Architecture      Modules communicate through a pub/sub EventBus
🔌 Extensible Design              Add new engines, rules, and actions easily
```

---

## 🏗 System Architecture

### High-Level Design

```
╔══════════════════════════════════════════════════════════════════════════╗
║              DIAS — Desktop Intelligence & Automation System             ║
║                         by Syed Saad                               ║
╠══════════════════════════════════════════════════════════════════════════╣
║                                                                          ║
║   ┌─────────────────────────────────────────────────────────────────┐   ║
║   │                 DIASDashboard  (Textual TUI)                    │   ║
║   │   CPU/RAM bars │ Active App │ File Events │ Processes │ Log     │   ║
║   └──────────────────────────┬──────────────────────────────────────┘   ║
║                              │  reads EventBus                          ║
║   ╔══════════════════════════╧══════════════════════════════════════╗   ║
║   ║                      E V E N T   B U S                         ║   ║
║   ║         (Singleton pub/sub — all modules communicate here)      ║   ║
║   ╚══╤══════════╤══════════╤══════════╤══════════╤══════════════════╝   ║
║      │          │          │          │          │                       ║
║  ┌───┴────┐ ┌───┴────┐ ┌───┴────┐ ┌───┴────┐ ┌───┴────┐               ║
║  │System  │ │Activity│ │  File  │ │ Rules  │ │Storage │               ║
║  │Monitor │ │Tracker │ │Automtr │ │Engine  │ │Manager │               ║
║  │psutil  │ │win32/  │ │watchdog│ │IF-THEN │ │sqlite3 │               ║
║  │        │ │xdotool │ │        │ │eval    │ │        │               ║
║  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘               ║
║      │                                                                   ║
║  ┌───┴──────────────────────────────────────────────────────────────┐   ║
║  │                    Orchestrator                                  │   ║
║  │         Lifecycle management: start → run → stop                 │   ║
║  └──────────────────────────────────────────────────────────────────┘   ║
╚══════════════════════════════════════════════════════════════════════════╝
```

### Event Flow Diagram

```
SystemMonitor ──────────────── monitor.snapshot ──────────────────►┐
                ────────────── monitor.cpu_high ──────────────────►│
                                                                    │
ActivityTracker ─────────────── activity.app_changed ────────────►│
                ─────────────── activity.idle_start ─────────────►│
                                                                    │
FileAutomator ───────────────── file.created ────────────────────►│
              ───────────────── file.modified ───────────────────►│
              ───────────────── file.deleted ────────────────────►│
                                                                    ▼
                                                          ┌──────────────┐
                                                          │  EventBus    │
                                                          │ (pub/sub hub)│
                                                          └──────┬───────┘
                                        ┌─────────────────┬──────┘
                                        ▼                 ▼
                                  ┌──────────┐    ┌──────────────┐
                                  │ Rules    │    │  Storage     │
                                  │ Engine   │    │  Manager     │
                                  │ ↓        │    │ (SQLite)     │
                                  │ Actions  │    └──────────────┘
                                  └──────────┘
                                        │                 ▲
                                        └────────────────►│
                                          (Dashboard also subscribes)
```

### Thread Architecture

```
Main Thread
│
├── Textual App (event loop + rendering)
│
├── Thread: StorageManager  (flush every 5s → SQLite)
├── Thread: SystemMonitor   (poll every 2s → psutil)
├── Thread: ActivityTracker (poll every 1s → win32/xdotool)
├── Thread: FileAutomator   (watchdog observer thread)
├── Thread: RulesEngine     (event-driven, minimal polling)
│
└── All communicate through the thread-safe EventBus singleton
```

---

## 📁 Folder Structure

```
DIAS/
│
├── main.py                    ← Entry point: python main.py
├── test_dias.py               ← Diagnostic test (run first!)
├── requirements.txt           ← pip dependencies
│
├── core/                      ← System backbone
│   ├── __init__.py
│   ├── event_bus.py           ← Singleton pub/sub EventBus
│   ├── base_engine.py         ← Abstract base for all engines
│   └── orchestrator.py        ← Starts/stops all engines
│
├── monitoring/                ← Data collection
│   ├── __init__.py
│   ├── system_monitor.py      ← CPU/RAM/disk via psutil
│   └── activity_tracker.py   ← Active window & app usage time
│
├── automation/                ← Action execution
│   ├── __init__.py
│   ├── file_automator.py      ← watchdog file event bridge
│   └── file_actions.py        ← move/copy/delete/organize helpers
│
├── rules_engine/              ← IF-THEN logic
│   ├── __init__.py
│   ├── rules.py               ← Rule model + condition/action factories
│   └── engine.py              ← Rule evaluator + default rules
│
├── storage/                   ← Persistence
│   ├── __init__.py
│   └── db_manager.py          ← SQLite write + query API
│
├── ui/                        ← Terminal dashboard
│   ├── __init__.py
│   └── dashboard.py           ← Textual TUI app
│
├── config/                    ← Configuration
│   ├── settings.py            ← Config dataclasses + loader
│   ├── settings.json          ← User-editable settings
│   └── logging_setup.py       ← Rotating log file setup
│
├── logs/                      ← Auto-created
│   └── dias.log               ← Rotating system log
│
└── data/                      ← Auto-created
    ├── dias.db                ← SQLite database
    └── file_events.jsonl      ← File event log (JSONL)
```

---

## 🚀 Installation

### Prerequisites

- Python 3.9 or newer
- pip

### Step 1 — Clone / Download

```bash
# If you have the zip, extract it
unzip DIAS.zip -d DIAS
cd DIAS
```

### Step 2 — Install Dependencies

```bash
pip install -r requirements.txt
```

#### Platform-specific extras

**Windows** — for active window tracking:
```bash
pip install pywin32
```

**Linux** — for active window tracking:
```bash
sudo apt install xdotool          # Ubuntu/Debian
sudo pacman -S xdotool            # Arch
sudo dnf install xdotool          # Fedora
```

**macOS** — works out of the box via AppKit (built into macOS Python).

---

## ⚡ Quick Start

### 1. Run the Diagnostic Test First

```bash
python test_dias.py
```

You should see all 5 engines start, events flowing on the bus, and a clean shutdown. If this works, everything is installed correctly.

**Expected output (abbreviated):**
```
╔════════════════════════════════════════════════════╗
  DIAS Diagnostic Test — by Syed Saad
╚════════════════════════════════════════════════════╝

▶  Starting all engines...
  [BUS] engine.started          ← StorageManager
  [BUS] engine.started          ← SystemMonitor
  [BUS] monitor.snapshot        ← SystemMonitor
  [BUS] activity.app_changed    ← ActivityTracker
  [BUS] rules.rule_added        ← RulesEngine
  ...

✅  Diagnostic complete. DIAS is working correctly.
```

### 2. Launch the Full Dashboard

```bash
python main.py
```

You'll see a live terminal dashboard like this:

```
┌─────────────────────────────────────────────────────────────────────┐
│ 🖥  Desktop Intelligence & Automation System  |  q Quit  r Refresh  │
├──────────────────────┬─────────────────────┬────────────────────────┤
│ 📊 System Metrics    │ ⌚ Activity          │ 📁 File Events         │
│                      │                     │                        │
│ CPU   [████░░░] 42%  │ Active App:         │ 21:05:01  CREATED  ..  │
│ RAM   [██████░] 68%  │ Visual Studio Code  │ 21:04:58  MODIFIED ..  │
│ Disk  [███░░░░] 38%  │                     │ 21:04:52  CREATED  ..  │
│                      │ Today's Usage:      │                        │
│ Cores: 8 | 3400 MHz  │ VSCode       47m   │                        │
│ Used:  11GB / 16GB   │ Chrome       23m   │                        │
│ Free:  234GB / 512GB │ Terminal     12m   │                        │
├──────────────────────┴─────────────────────┴────────────────────────┤
│ 🔄 Top Processes                                                     │
│ PID    Process              CPU%   MEM%   Status                    │
│ 1234   python               12.3   2.1    running                   │
│  891   chrome               8.7    4.5    running                   │
├──────────────────────────────────────────────────────────────────────┤
│ [21:05:01] App: Visual Studio Code                                   │
│ [21:04:58] File MODIFIED: main.py                                    │
│ [21:04:52] Rule fired: Auto-Log All File Creations                   │
└──────────────────────────────────────────────────────────────────────┘
```

### 3. Run Headless (no UI)

```bash
python main.py --no-ui
```

Useful for servers, scheduled tasks, or when you just want the engines running in the background with log output.

---

## 🔬 Module Deep Dives

### EventBus — Core Communication

The **EventBus** is the single most important piece of DIAS. Every module publishes events; every module (that cares) subscribes to them. **No module imports another module directly** — they only talk through the bus.

```python
from core.event_bus import get_bus, Event

bus = get_bus()   # Singleton — same instance everywhere

# Subscribe to CPU alerts
def on_cpu_high(event: Event):
    print(f"CPU is {event.payload['cpu_percent']}%!")

bus.subscribe("monitor.cpu_high", on_cpu_high)

# Publish an event
bus.publish(Event("monitor.cpu_high", {"cpu_percent": 92}, source="MyModule"))
```

**Topic naming convention:**
```
module.event_type
│       └── specific event (snake_case)
└── module name (short, lowercase)

Examples:
  monitor.snapshot       monitor.cpu_high      monitor.ram_high
  activity.app_changed   activity.idle_start   activity.session_update
  file.created           file.modified         file.deleted   file.moved
  rules.rule_added       engine.started        system.stopped
```

---

### System Monitor

Polls `psutil` every 2 seconds (configurable). Publishes a full metrics snapshot and threshold-crossing alerts.

```python
from monitoring.system_monitor import SystemMonitor

monitor = SystemMonitor(
    poll_interval=2.0,
    cpu_threshold=80.0,    # alert when CPU > 80%
    ram_threshold=85.0,    # alert when RAM > 85%
    disk_threshold=90.0,   # alert when disk > 90%
    process_interval=10,   # process list every 10s
)
```

**Events published:**

| Topic | Payload Keys | When |
|-------|-------------|------|
| `monitor.snapshot` | `cpu`, `ram`, `disk`, `network` | Every poll cycle |
| `monitor.cpu_high` | `cpu_percent`, `threshold` | CPU crosses threshold |
| `monitor.ram_high` | `ram_percent`, `threshold` | RAM crosses threshold |
| `monitor.disk_high` | `disk_percent`, `threshold` | Disk crosses threshold |
| `monitor.process_list` | `processes` (list) | Every 10 seconds |

---

### Activity Tracker

Detects the currently focused window and measures time per app.

```python
from monitoring.activity_tracker import ActivityTracker

tracker = ActivityTracker(
    poll_interval=1.0,     # check active window every second
    idle_threshold=300,    # 5 min idle → emit idle_start
    summary_interval=60,   # emit session_update every minute
)
```

**Platform support:**

| OS | Method | Package Needed |
|----|--------|---------------|
| Windows | `win32gui.GetForegroundWindow()` | `pywin32` |
| Linux | `xdotool getactivewindow` | `xdotool` (system) |
| macOS | `NSWorkspace.activeApplication()` | AppKit (built-in) |
| Fallback | psutil highest-CPU process | none |

---

### File Automator

Uses `watchdog` to watch directories for filesystem changes.

```python
from automation.file_automator import FileAutomator

watcher = FileAutomator(
    watch_paths=["/home/user/Downloads", "/home/user/Desktop"],
    recursive=True,
)

# Add a path at runtime
watcher.add_watch_path("/home/user/Projects")
```

**Events published:**

| Topic | When |
|-------|------|
| `file.created` | New file appears |
| `file.modified` | File content changes |
| `file.deleted` | File removed |
| `file.moved` | File renamed or moved |
| `file.dir_created` | New subdirectory created |

All file events include: `path`, `filename`, `extension`, `directory`, `size_bytes`, `watch_path`.

---

### Rules Engine

The IF-THEN automation brain. Evaluates rules against every EventBus event.

```python
from rules_engine.engine import RulesEngine
from rules_engine.rules import Rule, condition_file_extension, action_move_to

engine = RulesEngine()

# Add a custom rule
engine.add_rule(Rule(
    name="Move PDFs to Documents",
    trigger="file.created",
    condition=condition_file_extension("pdf"),
    action=action_move_to("/home/syed_saad/Documents"),
    description="Auto-sort PDFs when they appear in Downloads",
))
```

**Built-in Condition Factories:**

```python
condition_file_extension("pdf")        # IF extension == "pdf"
condition_cpu_above(80)                # IF CPU > 80%
condition_ram_above(85)                # IF RAM > 85%
condition_app_is("Chrome")            # IF active app contains "Chrome"
condition_idle_longer_than(300)        # IF idle > 5 minutes
condition_file_in_directory("/tmp")    # IF file is in /tmp
condition_filename_contains("invoice") # IF filename contains "invoice"
condition_always()                     # always true
condition_and(cond1, cond2)           # logical AND
condition_or(cond1, cond2)            # logical OR
```

**Built-in Action Factories:**

```python
action_move_to("/path/to/dir")         # Move file to directory
action_copy_to("/path/to/dir")         # Copy file to directory
action_log_event("LABEL")             # Log event to JSONL file
action_organize_by_extension()         # Sort into ext-named subfolders
action_print_alert("message")          # Console alert
action_emit_event("custom.topic")      # Chain to another event
```

---

### Storage Manager

Automatically listens to the bus and stores everything in SQLite.

```python
# Query the stored data
from storage.db_manager import StorageManager

db = StorageManager()
db.start()

# Get last 60 CPU readings (for charting)
snapshots = db.get_recent_snapshots(60)

# Today's app usage
usage = db.get_app_usage_today()
# → [{"app_name": "VSCode", "total_seconds": 2820, "switches": 12}, ...]

# Recent file events
files = db.get_recent_file_events(50)

# Recent alerts
alerts = db.get_recent_alerts(20)
```

**Database Tables:**

| Table | What it stores |
|-------|---------------|
| `system_snapshots` | CPU%, RAM%, disk%, network every 2s |
| `app_usage` | App switches + time spent per day |
| `file_events` | Every file create/modify/delete/move |
| `alerts` | CPU/RAM/disk threshold crossings |

---

### Dashboard UI

Built with **Textual** — a modern Python TUI framework. Updates live by subscribing to the EventBus. No polling, no refresh loops — pure reactive event handling.

```
Keyboard shortcuts:
  q   →  Quit DIAS
  r   →  Refresh (log a manual refresh event)
  d   →  Toggle dark/light theme
  Ctrl+C → Clean shutdown
```

---

## 📐 Rule System Guide

### Writing Your Own Rules

Open `rules_engine/engine.py` and add rules in `_load_default_rules()`:

```python
from rules_engine.rules import (
    Rule,
    condition_and,
    condition_file_extension,
    condition_file_in_directory,
    action_move_to,
    action_log_event,
)
import os

home = os.path.expanduser("~")

# Rule: Move ZIPs from Downloads to an Archives folder
self.add_rule(Rule(
    name="Archive ZIP Downloads",
    trigger="file.created",
    condition=condition_and(
        condition_file_extension("zip"),
        condition_file_in_directory(os.path.join(home, "Downloads")),
    ),
    action=action_move_to(os.path.join(home, "Archives")),
    description="Auto-move downloaded ZIPs to ~/Archives",
))

# Rule: Log every time you switch to a video app
self.add_rule(Rule(
    name="Track Video Watching",
    trigger="activity.app_changed",
    condition=condition_app_is("vlc"),
    action=action_log_event("VIDEO_WATCHING"),
))
```

### Rule Examples Reference

```python
# IF any PDF is created THEN move to Documents
Rule(
    name="PDF → Documents",
    trigger="file.created",
    condition=condition_file_extension("pdf"),
    action=action_move_to("~/Documents"),
)

# IF CPU > 90% THEN alert
Rule(
    name="Critical CPU Alert",
    trigger="monitor.cpu_high",
    condition=condition_cpu_above(90),
    action=action_print_alert("CRITICAL: CPU above 90%!"),
)

# IF idle > 10min THEN log break
Rule(
    name="Log Break Time",
    trigger="activity.idle_start",
    condition=condition_idle_longer_than(600),
    action=action_log_event("BREAK"),
)

# IF image file created in Downloads THEN organize by extension
Rule(
    name="Auto-Organize Images",
    trigger="file.created",
    condition=condition_or(
        condition_file_extension("jpg"),
        condition_file_extension("png"),
        condition_file_extension("gif"),
    ),
    action=action_organize_by_extension(),
)
```

---

## ⚙️ Configuration Reference

Edit `config/settings.json`:

```json
{
  "owner": "Syed Saad",
  "version": "1.0.0",
  "log_level": "INFO",

  "monitor": {
    "poll_interval": 2.0,       // seconds between CPU/RAM samples
    "cpu_threshold": 80.0,      // % to trigger cpu_high alert
    "ram_threshold": 85.0,      // % to trigger ram_high alert
    "disk_threshold": 90.0,     // % to trigger disk_high alert
    "process_interval": 10      // seconds between process list updates
  },

  "activity": {
    "poll_interval": 1.0,       // seconds between active window checks
    "idle_threshold": 300,      // seconds before marking as idle
    "summary_interval": 60      // seconds between session_update events
  },

  "files": {
    "watch_paths": [            // leave empty [] for auto-detect home+downloads
      "/home/syed_saad",
      "/home/syed_saad/Downloads"
    ],
    "recursive": true           // watch subdirectories too
  },

  "storage": {
    "db_path": null             // null = use default data/dias.db
  }
}
```

---

## 🎮 Running Modes

```bash
# Full dashboard (default)
python main.py

# Headless — engines only, logs to console
python main.py --no-ui

# Print engine status and exit
python main.py --status

# Override log level
python main.py --log-level DEBUG

# Run diagnostic test
python test_dias.py
```

---

## 🗄 Data & Logs

### SQLite Database

```bash
# Open with any SQLite viewer or the CLI:
sqlite3 data/dias.db

.tables
# → alerts  app_usage  file_events  system_snapshots

# Example queries:
SELECT app_name, SUM(duration_s)/60 as minutes
FROM app_usage
WHERE date = date('now')
GROUP BY app_name
ORDER BY minutes DESC;

SELECT * FROM system_snapshots ORDER BY ts DESC LIMIT 5;

SELECT * FROM file_events ORDER BY ts DESC LIMIT 10;
```

### Log Files

```bash
# Tail the live log
tail -f logs/dias.log

# Filter by module
grep "RulesEngine" logs/dias.log
grep "WARNING" logs/dias.log
```

### File Events JSONL

```bash
# Each line is a JSON record
cat data/file_events.jsonl | python -m json.tool | head -30
```

---

## 🔌 Extending DIAS

### Adding a New Engine

1. Create `monitoring/your_module.py`
2. Inherit from `BaseEngine`
3. Implement `_run()` and call `self.emit(topic, payload)`
4. Register in `main.py`

```python
from core.base_engine import BaseEngine

class BatteryMonitor(BaseEngine):
    def __init__(self):
        super().__init__("BatteryMonitor", poll_interval=30.0)

    def _run(self):
        import psutil
        while self.wait(self.poll_interval):
            battery = psutil.sensors_battery()
            if battery:
                self.emit("battery.update", {
                    "percent": battery.percent,
                    "plugged": battery.power_plugged,
                })
```

### Adding a New Action

Add to `automation/file_actions.py`:

```python
def send_notification(payload: dict, message: str) -> bool:
    """Send a desktop notification (Linux: notify-send)."""
    import subprocess
    subprocess.run(["notify-send", "DIAS", message])
    return True
```

Then wrap it as an action factory in `rules_engine/rules.py`:

```python
def action_notify(message: str) -> Callable:
    from automation.file_actions import send_notification
    return lambda e: send_notification(e.payload, message)
```

---

## 🔧 Troubleshooting

### Active window shows "Unknown" on Linux

Install xdotool:
```bash
sudo apt install xdotool   # Ubuntu/Debian
```

### watchdog not detecting events on macOS

macOS requires **Full Disk Access** for your terminal app. Go to:
`System Preferences → Security & Privacy → Privacy → Full Disk Access`
and add your terminal.

### Dashboard won't open / Textual error

Make sure you have Textual 0.47+:
```bash
pip install --upgrade textual
```

### Database locked error

This means DIAS is already running in another terminal. Only run one instance at a time.

### Windows: pywin32 not found

```bash
pip install pywin32
python pywin32_postinstall.py -install   # may be needed
```

### Test the installation

```bash
python test_dias.py
```

If all 5 engines show `uptime > 0`, your installation is correct.

---

## 📊 Technical Highlights

| Feature | Implementation |
|---------|---------------|
| Inter-module communication | Thread-safe Singleton EventBus (pub/sub) |
| Background processing | Python `threading.Thread` (daemon threads) |
| Clean shutdown | `threading.Event` stop signal + reverse-order teardown |
| File watching | `watchdog.observers.Observer` + custom `FileSystemEventHandler` |
| System metrics | `psutil` cross-platform API |
| Persistence | `sqlite3` stdlib (no ORM needed) |
| Config | Python `dataclasses` + JSON file |
| Logging | `logging.handlers.RotatingFileHandler` |
| UI | `textual` reactive components + EventBus integration |
| Platform detection | `sys.platform` with graceful fallbacks |

---

## 🏆 Ownership & Credits

**DIAS Project Author & Owner: Syed Saad**

This project was architected, designed, and built from scratch as a unified system.

The following open-source libraries are used as dependencies (their original authors retain ownership of those libraries):

- [psutil](https://github.com/giampaolo/psutil) — Giampaolo Rodolà
- [watchdog](https://github.com/gorakhargosh/watchdog) — Gora Khargosh & contributors
- [Textual](https://github.com/Textualize/textual) — Textualize Ltd (Will McGugan)
- [pywin32](https://github.com/mhammond/pywin32) — Mark Hammond
- [durable_rules](https://github.com/jruizgit/rules) — Jesus Ruiz (architecture concepts adapted)

---

<div align="center">

**Built with ❤️ by Syed Saad**

*DIAS — Making your desktop smarter, one event at a time.*

</div>
