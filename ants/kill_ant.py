"""
Utility script to delete ant files safely.

Usage:
    python kill_ant.py ANT_ID path\to\ant_file [current_location]
"""
import os
import sys
import time
import json

LOG_FILE = "ant_deletion_log.jsonl"


def log_deletion(entry: dict) -> None:
    """Append deletion metadata to the log file."""
    entry["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(entry) + "\n")


def delete_ant_file(ant_id: str, ant_file: str, current_location: str | None = None) -> None:
    """Delete the ant script file and log the action."""
    entry = {
        "ant_id": ant_id,
        "ant_file": ant_file,
        "current_location": current_location or "",
        "status": "pending"
    }

    try:
        if os.path.exists(ant_file):
            os.remove(ant_file)
            entry["status"] = "deleted"
        else:
            entry["status"] = "file_not_found"
    except Exception as exc:
        entry["status"] = f"error: {exc}"

    log_deletion(entry)


def main():
    if len(sys.argv) < 3:
        print("Usage: python kill_ant.py ANT_ID path\\to\\ant_file [current_location]")
        sys.exit(1)

    ant_id = sys.argv[1]
    ant_file = sys.argv[2]
    location = sys.argv[3] if len(sys.argv) > 3 else ""

    delete_ant_file(ant_id, ant_file, location)


if __name__ == "__main__":
    main()

