import json
import os
from pathlib import Path

# The data folder sits inside the nested sde-intern-take-home-main folder
DATA_DIR = Path(os.environ.get(
    "ALCOVIA_DATA_DIR",
    Path(__file__).resolve().parent.parent / "sde-intern-take-home-main" / "data",
))

FILES = {
    "students": "students.json",
    "parents": "parents.json",
    "coaches": "coaches.json",
    "roadmaps": "roadmaps.json",
    "sessions": "sessions.json",
    "progress_logs": "progress_logs.json",
    "faqs": "faqs.json",
    "meta": "meta.json",
}

# Fields that hold one ID, and fields that hold a list of IDs
ID_FIELDS = ["student_id", "parent_id", "coach_id"]
LIST_ID_FIELDS = ["student_ids", "parent_ids"]


def _normalize(record):
    # Upper-case IDs so "st003" and "ST003" are the same student
    for field in ID_FIELDS:
        if isinstance(record.get(field), str):
            record[field] = record[field].upper()
    for field in LIST_ID_FIELDS:
        if isinstance(record.get(field), list):
            record[field] = [x.upper() for x in record[field]]
    return record


def _dedupe_sessions(sessions):
    # Keep the first record for each session_id, drop repeats
    seen = set()
    unique = []
    for s in sessions:
        if s["session_id"] in seen:
            continue
        seen.add(s["session_id"])
        unique.append(s)
    return unique


def load_all(data_dir=DATA_DIR):
    data = {}
    for key, filename in FILES.items():
        with open(Path(data_dir) / filename, encoding="utf-8") as f:
            data[key] = json.load(f)

    # meta is a single object; the rest are lists of records
    for key in FILES:
        if key != "meta":
            data[key] = [_normalize(r) for r in data[key]]

    data["sessions"] = _dedupe_sessions(data["sessions"])
   

    data["tasks"] = []     # created by escalate_to_coach
    data["feedback"] = []  # created by log_feedback
    return data