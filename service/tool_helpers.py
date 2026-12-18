from datetime import date, datetime, timedelta, timezone

from service.access import can_access
from service.errors import ToolError

VALID_ROLES = {"teen", "parent", "coach"}
IST = timezone(timedelta(hours=5, minutes=30))
MAX_TEXT = 1000


def check_role(role):
    if role not in VALID_ROLES:
        raise ToolError("invalid_request", f"Unknown role: {role}")


def require_id(args, key):
    # Read a required text argument; normalize IDs to uppercase
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError("invalid_request", f"'{key}' is required.")
    return value.strip().upper()


def find_by_id(records, field, value):
    for record in records:
        if record.get(field) == value:
            return record
    return None


def check_student(data, caller_id, role, student_id):
    # Shared rule for every student-scoped tool.
    # Unknown ID -> not_found. Known but not allowed -> forbidden.
    if find_by_id(data["students"], "student_id", student_id) is None:
        raise ToolError("not_found", f"No student with id {student_id}.")
    if not can_access(data, caller_id, role, student_id):
        raise ToolError("forbidden", "You can only view data for students you are linked to.")


def check_caller(data, caller_id, role):
    # The caller must be a real person with this role.
    # Normalize the ID the same way can_access does.
    caller_id = caller_id.strip().upper()
    table_name, id_field = {
        "teen": ("students", "student_id"),
        "parent": ("parents", "parent_id"),
        "coach": ("coaches", "coach_id"),
    }[role]
    if find_by_id(data[table_name], id_field, caller_id) is None:
        raise ToolError("forbidden", "Caller is not a known " + role + ".")


def now_ist(data):
    return to_ist(data["meta"]["now"])


def to_ist(text):
    # Python reads "Z" as UTC only in newer versions, so replace it explicitly
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(IST)


def parse_day(value, key):
    if value is None:
        return None
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ToolError("invalid_request", f"'{key}' must be a date like 2026-11-01.")
    return value


def require_text(args, key):
    # Required free text with a length limit
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError("invalid_request", f"'{key}' is required.")
    value = value.strip()
    if len(value) > MAX_TEXT:
        raise ToolError("invalid_request", f"'{key}' must be {MAX_TEXT} characters or fewer.")
    return value


def format_session(session, start_iso=None):
    # Only the family-facing summary is returned. internal_note is never copied.
    return {
        "session_id": session["session_id"],
        "student_id": session["student_id"],
        "type": session["type"],
        "mentor_name": session["mentor_name"],
        "start": start_iso if start_iso is not None else session["start"],
        "duration_min": session["duration_min"],
        "status": session["status"],
        "summary": session.get("summary_for_family"),
    }
