"""
DIAS Automation - File Action Executor
========================================
Author: Syed Saad
Description:
    Provides a library of file actions that the Rules Engine can trigger.
    Each action is a standalone function that accepts a payload dict and
    performs a real filesystem operation.

Actions Available:
    move_file(path, dest_dir)          → move file to another directory
    copy_file(path, dest_dir)          → copy file to another directory
    delete_file(path)                  → delete a file
    rename_file(path, new_name)        → rename a file in-place
    create_directory(path)             → mkdir -p a directory
    log_file_event(payload, log_path)  → append event info to a log file
    organize_by_extension(path)        → move file into ext-named subfolder
"""

import os
import shutil
import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("DIAS.FileActions")


def move_file(payload: dict, dest_dir: str) -> bool:
    """
    Move a file to dest_dir.
    Creates dest_dir if it doesn't exist.
    Returns True on success, False on failure.
    """
    src = payload.get("path")
    if not src or not os.path.isfile(src):
        logger.warning(f"move_file: source not found: {src}")
        return False
    try:
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, os.path.basename(src))
        # Avoid collision by appending timestamp if file exists
        if os.path.exists(dest):
            stem = Path(src).stem
            suffix = Path(src).suffix
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            dest = os.path.join(dest_dir, f"{stem}_{ts}{suffix}")
        shutil.move(src, dest)
        logger.info(f"Moved: {src} → {dest}")
        return True
    except Exception as e:
        logger.error(f"move_file failed: {e}")
        return False


def copy_file(payload: dict, dest_dir: str) -> bool:
    """Copy a file to dest_dir."""
    src = payload.get("path")
    if not src or not os.path.isfile(src):
        return False
    try:
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, os.path.basename(src))
        shutil.copy2(src, dest)
        logger.info(f"Copied: {src} → {dest}")
        return True
    except Exception as e:
        logger.error(f"copy_file failed: {e}")
        return False


def delete_file(payload: dict) -> bool:
    """Delete a file. Logs before deleting for safety."""
    src = payload.get("path")
    if not src or not os.path.exists(src):
        return False
    try:
        os.remove(src)
        logger.info(f"Deleted: {src}")
        return True
    except Exception as e:
        logger.error(f"delete_file failed: {e}")
        return False


def rename_file(payload: dict, new_name: str) -> bool:
    """Rename a file, keeping it in the same directory."""
    src = payload.get("path")
    if not src or not os.path.isfile(src):
        return False
    try:
        dest = os.path.join(os.path.dirname(src), new_name)
        os.rename(src, dest)
        logger.info(f"Renamed: {src} → {dest}")
        return True
    except Exception as e:
        logger.error(f"rename_file failed: {e}")
        return False


def create_directory(path: str) -> bool:
    """Create a directory (and parents) if it doesn't exist."""
    try:
        os.makedirs(path, exist_ok=True)
        logger.info(f"Directory ensured: {path}")
        return True
    except Exception as e:
        logger.error(f"create_directory failed: {e}")
        return False


def log_file_event(payload: dict, log_path: str = None) -> bool:
    """
    Append a file event record to a JSONL log file.
    Defaults to <data_dir>/file_events.jsonl.
    """
    if log_path is None:
        log_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "file_events.jsonl"
        )
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        record = {
            "timestamp": datetime.now().isoformat(),
            **payload,
        }
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
        return True
    except Exception as e:
        logger.error(f"log_file_event failed: {e}")
        return False


def organize_by_extension(payload: dict) -> bool:
    """
    Move a file into a subfolder named after its extension.
    E.g. report.pdf → <parent_dir>/PDF/report.pdf
    """
    src = payload.get("path")
    ext = payload.get("extension", "").upper() or "MISC"
    if not src or not os.path.isfile(src):
        return False
    dest_dir = os.path.join(os.path.dirname(src), ext)
    return move_file(payload, dest_dir)
