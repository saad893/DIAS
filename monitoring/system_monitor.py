"""
DIAS Monitoring - System Monitor
==================================
Author: Syed Saad
Description:
    Continuously polls CPU, RAM, disk, and process metrics using psutil.
    Publishes events on the EventBus when thresholds are crossed.

Event Topics Published:
    "monitor.snapshot"    : every poll cycle with full system metrics
    "monitor.cpu_high"    : when CPU > threshold
    "monitor.ram_high"    : when RAM > threshold
    "monitor.disk_high"   : when disk usage > threshold
    "monitor.process_list": updated process list every N seconds
"""

import psutil
import time
import logging
from datetime import datetime

from core.base_engine import BaseEngine

logger = logging.getLogger("DIAS.SystemMonitor")


class SystemMonitor(BaseEngine):
    """
    Polls system resources using psutil and emits structured events.

    Config:
        poll_interval   : seconds between each sample (default 2)
        cpu_threshold   : emit cpu_high if CPU% exceeds this (default 80)
        ram_threshold   : emit ram_high if RAM% exceeds this (default 85)
        disk_threshold  : emit disk_high if disk% exceeds this (default 90)
        process_interval: how often to sample process list in seconds (default 10)
    """

    def __init__(
        self,
        poll_interval: float = 2.0,
        cpu_threshold: float = 80.0,
        ram_threshold: float = 85.0,
        disk_threshold: float = 90.0,
        process_interval: int = 10,
    ):
        super().__init__("SystemMonitor", poll_interval)
        self.cpu_threshold = cpu_threshold
        self.ram_threshold = ram_threshold
        self.disk_threshold = disk_threshold
        self.process_interval = process_interval
        self._last_process_poll = 0
        # Track previous alert states to avoid spamming
        self._cpu_alert_active = False
        self._ram_alert_active = False
        self._disk_alert_active = False

    def _setup(self):
        # Warm up psutil's CPU percent measurement (first call returns 0)
        psutil.cpu_percent(interval=None)
        logger.info("SystemMonitor ready — warming up CPU counter")

    def _run(self):
        """Main polling loop. Runs every poll_interval seconds."""
        while self.wait(self.poll_interval):
            try:
                snapshot = self._collect_snapshot()
                self.emit("monitor.snapshot", snapshot)
                self._check_thresholds(snapshot)

                # Process list is expensive — sample less frequently
                now = time.time()
                if now - self._last_process_poll >= self.process_interval:
                    processes = self._collect_processes()
                    self.emit("monitor.process_list", {"processes": processes})
                    self._last_process_poll = now

            except Exception as e:
                logger.error(f"Error collecting metrics: {e}")

    def _collect_snapshot(self) -> dict:
        """Collect a single snapshot of all system metrics."""
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        # Network IO (bytes sent/recv since boot)
        net = psutil.net_io_counters()

        return {
            "timestamp": datetime.now().isoformat(),
            "cpu": {
                "percent": cpu,
                "count_logical": psutil.cpu_count(logical=True),
                "count_physical": psutil.cpu_count(logical=False),
                "freq_mhz": round(psutil.cpu_freq().current, 1) if psutil.cpu_freq() else 0,
            },
            "ram": {
                "percent": ram.percent,
                "used_gb": round(ram.used / 1e9, 2),
                "total_gb": round(ram.total / 1e9, 2),
                "available_gb": round(ram.available / 1e9, 2),
            },
            "disk": {
                "percent": disk.percent,
                "used_gb": round(disk.used / 1e9, 2),
                "total_gb": round(disk.total / 1e9, 2),
                "free_gb": round(disk.free / 1e9, 2),
                "path": "/",
            },
            "network": {
                "bytes_sent": net.bytes_sent,
                "bytes_recv": net.bytes_recv,
                "packets_sent": net.packets_sent,
                "packets_recv": net.packets_recv,
            },
        }

    def _collect_processes(self) -> list:
        """Return top 15 processes by CPU usage."""
        procs = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
            try:
                info = p.info
                procs.append({
                    "pid": info["pid"],
                    "name": info["name"],
                    "cpu": round(info["cpu_percent"] or 0, 1),
                    "mem": round(info["memory_percent"] or 0, 2),
                    "status": info["status"],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        # Sort by CPU descending, top 15
        return sorted(procs, key=lambda x: x["cpu"], reverse=True)[:15]

    def _check_thresholds(self, snapshot: dict) -> None:
        """Emit alert events when metrics cross configured thresholds."""
        cpu = snapshot["cpu"]["percent"]
        ram = snapshot["ram"]["percent"]
        disk = snapshot["disk"]["percent"]

        # CPU alerts (edge-triggered: only emit on state change)
        if cpu >= self.cpu_threshold and not self._cpu_alert_active:
            self.emit("monitor.cpu_high", {"cpu_percent": cpu, "threshold": self.cpu_threshold})
            self._cpu_alert_active = True
            logger.warning(f"CPU high alert: {cpu}%")
        elif cpu < self.cpu_threshold:
            self._cpu_alert_active = False

        # RAM alerts
        if ram >= self.ram_threshold and not self._ram_alert_active:
            self.emit("monitor.ram_high", {"ram_percent": ram, "threshold": self.ram_threshold})
            self._ram_alert_active = True
            logger.warning(f"RAM high alert: {ram}%")
        elif ram < self.ram_threshold:
            self._ram_alert_active = False

        # Disk alerts
        if disk >= self.disk_threshold and not self._disk_alert_active:
            self.emit("monitor.disk_high", {"disk_percent": disk, "threshold": self.disk_threshold})
            self._disk_alert_active = True
            logger.warning(f"Disk high alert: {disk}%")
        elif disk < self.disk_threshold:
            self._disk_alert_active = False

    def get_current_snapshot(self) -> dict:
        """Public API: get a fresh snapshot immediately (blocking call)."""
        return self._collect_snapshot()
