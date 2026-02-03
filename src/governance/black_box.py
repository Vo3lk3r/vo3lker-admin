"""
Phase 110: Ecosystem Black Box Recorder.
Provides tamper-proof logging of system decisions and state transitions using cryptographic hashing.
"""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from src.config import get_settings

logger = logging.getLogger("BlackBoxRecorder")


class BlackBoxRecorder:
    """
    Forensic recorder that creates a linked chain of hashed events.
    """

    def __init__(self, log_path: Path | None = None):
        settings = get_settings()
        self.log_path = log_path or Path(settings.repo_root) / "logs" / "black_box.jsonl"
        self._last_hash = "0" * 64  # Genesis hash
        self._load_last_hash()

    def _load_last_hash(self):
        """Loads the last hash from the existing log file to continue the chain."""
        if self.log_path.exists():
            try:
                # Read last line
                with open(self.log_path, "rb") as f:
                    f.seek(-2, 2)
                    while f.read(1) != b"\n":
                        f.seek(-2, 1)
                    last_line = f.readline().decode()
                    data = json.loads(last_line)
                    self._last_hash = data.get("current_hash", self._last_hash)
            except Exception:
                pass  # Start fresh if failed

    def record_event(self, event_type: str, agent_name: str, details: dict[str, Any]):
        """
        Records an event, hashes it, and links it to the previous event.
        """
        timestamp = datetime.now().isoformat()

        # Prepare event data for hashing
        event_payload = {
            "timestamp": timestamp,
            "event_type": event_type,
            "agent_name": agent_name,
            "details": details,
            "previous_hash": self._last_hash,
        }

        # Create hash of the current event
        payload_str = json.dumps(event_payload, sort_keys=True, default=str)
        current_hash = hashlib.sha256(payload_str.encode()).hexdigest()

        # Add hash to the record
        event_payload["current_hash"] = current_hash
        self._last_hash = current_hash

        # Persist to JSONL
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event_payload) + "\n")

            logger.debug(f"PHASE 110: Black Box event recorded: {event_type} (Hash: {current_hash[:8]})")
        except Exception as e:
            logger.error(f"Failed to record Black Box event: {e}")

    def get_chain(self) -> list[dict[str, Any]]:
        """Returns the full chain of events from the log file."""
        events = []
        if self.log_path.exists():
            try:
                with open(self.log_path, encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            events.append(json.loads(line))
            except Exception as e:
                logger.error(f"Failed to read Black Box chain: {e}")
        return events


# Singleton
_black_box = None


def get_black_box():
    global _black_box
    if _black_box is None:
        _black_box = BlackBoxRecorder()
    return _black_box


def reset_black_box_singleton():
    """Resets the BlackBoxRecorder singleton instance."""
    global _black_box
    _black_box = None
