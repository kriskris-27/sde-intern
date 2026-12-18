import json
from pathlib import Path

# One JSON object per line. Entries are only ever appended.
LOG_PATH = Path(__file__).resolve().parent.parent / "actions_log.jsonl"


def append(entry):
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def clear():
    # Used by /reset
    if LOG_PATH.exists():
        LOG_PATH.unlink()