"""
DIAS Config - Configuration Manager
======================================
Author: Syed Saad
Description:
    Loads and validates DIAS configuration from config/settings.json.
    Provides a typed config object used by all modules.
    Supports overriding individual values at runtime.
"""

import json
import os
import logging
from dataclasses import dataclass, field, asdict
from typing import List, Optional
from pathlib import Path

logger = logging.getLogger("DIAS.Config")

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config")
CONFIG_FILE = os.path.join(CONFIG_DIR, "settings.json")


@dataclass
class MonitorConfig:
    poll_interval: float = 2.0
    cpu_threshold: float = 80.0
    ram_threshold: float = 85.0
    disk_threshold: float = 90.0
    process_interval: int = 10


@dataclass
class ActivityConfig:
    poll_interval: float = 1.0
    idle_threshold: int = 300
    summary_interval: int = 60


@dataclass
class FileConfig:
    watch_paths: List[str] = field(default_factory=list)
    recursive: bool = True

    def __post_init__(self):
        if not self.watch_paths:
            home = str(Path.home())
            downloads = str(Path.home() / "Downloads")
            self.watch_paths = [p for p in [home, downloads] if os.path.exists(p)]


@dataclass
class StorageConfig:
    db_path: Optional[str] = None  # None = use default


@dataclass
class DIASConfig:
    owner: str = "Syed Saad"
    version: str = "1.0.0"
    monitor: MonitorConfig = field(default_factory=MonitorConfig)
    activity: ActivityConfig = field(default_factory=ActivityConfig)
    files: FileConfig = field(default_factory=FileConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    log_level: str = "INFO"


def load_config() -> DIASConfig:
    """Load config from settings.json, falling back to defaults."""
    cfg = DIASConfig()

    if not os.path.exists(CONFIG_FILE):
        logger.info("No config file found — using defaults")
        save_config(cfg)  # Create default config
        return cfg

    try:
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)

        # Selectively override defaults with file values
        if "monitor" in data:
            for k, v in data["monitor"].items():
                if hasattr(cfg.monitor, k):
                    setattr(cfg.monitor, k, v)

        if "activity" in data:
            for k, v in data["activity"].items():
                if hasattr(cfg.activity, k):
                    setattr(cfg.activity, k, v)

        if "files" in data:
            for k, v in data["files"].items():
                if hasattr(cfg.files, k):
                    setattr(cfg.files, k, v)

        if "storage" in data:
            for k, v in data["storage"].items():
                if hasattr(cfg.storage, k):
                    setattr(cfg.storage, k, v)

        cfg.owner = data.get("owner", cfg.owner)
        cfg.log_level = data.get("log_level", cfg.log_level)
        logger.info(f"Config loaded from {CONFIG_FILE}")

    except Exception as e:
        logger.error(f"Config load error: {e} — using defaults")

    return cfg


def save_config(cfg: DIASConfig) -> None:
    """Save the current config to settings.json."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    data = {
        "owner": cfg.owner,
        "version": cfg.version,
        "log_level": cfg.log_level,
        "monitor": asdict(cfg.monitor),
        "activity": asdict(cfg.activity),
        "files": asdict(cfg.files),
        "storage": asdict(cfg.storage),
    }
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=2)
    logger.debug(f"Config saved to {CONFIG_FILE}")
