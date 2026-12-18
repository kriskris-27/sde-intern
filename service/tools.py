from datetime import date, datetime, timedelta, timezone

from service.access import can_access
from service.errors import ToolError
from service import faq
from service import actions_log

VALID_ROLES = {"teen", "parent", "coach"}
IST = timezone(timedelta(hours=5, minutes=30))


def _check_role(role):
    if role not in VALID_ROLES:
        raise ToolError("invalid_request", f"Unknown role: {role}")


def _require(args, key):
    # Read a required text argument; normalize IDs to uppercase
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError("invalid_request", f"'{key}' is required.")
    return value.strip().upper()


def _check_student(data, caller_id, role, student_id):
    # Shared rule for every student-scoped tool.
    # Unknown ID -> not_found. Known but not allowed -> forbidden.
    if not any(s["student_id"] == student_id for s in data["students"]):
        raise ToolError("not_found", f"No student with id {student_id}.")
    if not can_access(data, caller_id, role, student_id):
        raise ToolError("forbidden", "You can only view data for students you are linked to.")


def _now(data):
    return _ist(data["meta"]["now"])


def _ist(text):
    # Python reads "Z" as UTC only in newer versions, so replace it explicitly
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(IST)


def _parse_day(value, key):
    if value is None:
        return None
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ToolError("invalid_request", f"'{key}' must be a date like 2026-11-01.")
    return value


def list_students(data, caller_id, role, args):
    _check_role(role)
    name = args.get("name")
    if name is not None and not isinstance(name, str):
        raise ToolError("invalid_request", "'name' must be text.")

    # Only students this caller may act for
    visible = [s for s in data["students"]
               if can_access(data, caller_id, role, s["student_id"])]
    if name and name.strip():
        visible = [s for s in visible
                   if name.strip().lower() in s["name"].lower()]

    return {"students": [
        {"student_id": s["student_id"], "name": s["name"], "grade": s["grade"],
         "coach_id": s["coach_id"], "status": s["status"]}
        for s in visible
    ]}


def get_roadmap(data, caller_id, role, args):
    _check_role(role)
    student_id = _require(args, "student_id")
    _check_student(data, caller_id, role, student_id)

    roadmap = next((r for r in data["roadmaps"] if r["student_id"] == student_id), None)
    if roadmap is None:
        return {"student_id": student_id, "updated_at": None, "goals": [],
                "note": "No roadmap has been set up for this student yet."}
    return {"student_id": student_id, "updated_at": roadmap["updated_at"],
            "goals": roadmap["goals"]}


def list_sessions(data, caller_id, role, args):
    _check_role(role)
    student_id = _require(args, "student_id")
    _check_student(data, caller_id, role, student_id)

    status = args.get("status")
    if status not in (None, "upcoming", "past"):
        raise ToolError("invalid_request", "'status' must be 'upcoming', 'past' or omitted.")

    now = _now(data)
    rows = [s for s in data["sessions"] if s["student_id"] == student_id]
    if status == "upcoming":
        rows = [s for s in rows if _ist(s["start"]) > now]
    elif status == "past":
        rows = [s for s in rows if _ist(s["start"]) <= now]
    rows.sort(key=lambda s: _ist(s["start"]))

    # Only the family-facing summary is returned. internal_note is never copied.
    return {"sessions": [
        {"session_id": s["session_id"], "student_id": s["student_id"],
         "type": s["type"], "mentor_name": s["mentor_name"],
         "start": _ist(s["start"]).isoformat(), "duration_min": s["duration_min"],
         "status": s["status"], "summary": s.get("summary_for_family")}
        for s in rows
    ]}


def get_progress(data, caller_id, role, args):
    _check_role(role)
    student_id = _require(args, "student_id")
    _check_student(data, caller_id, role, student_id)

    start = _parse_day(args.get("from"), "from")
    end = _parse_day(args.get("to"), "to")
    if start and end and start > end:
        raise ToolError("invalid_request", "'from' must be on or before 'to'.")

    rows = [e for e in data["progress_logs"] if e["student_id"] == student_id]
    if start:
        rows = [e for e in rows if e["date"] >= start]
    if end:
        rows = [e for e in rows if e["date"] <= end]  # both ends inclusive
    rows.sort(key=lambda e: e["date"])

    return {"entries": [
        {"log_id": e["log_id"], "student_id": e["student_id"],
         "date": e["date"], "text": e["text"]}
        for e in rows
    ]}


def _check_caller(data, caller_id, role):
    # The caller must be a real person with this role.
    # Needed for FAQs, where role alone decides visibility.
    table = {"teen": ("students", "student_id"),
             "parent": ("parents", "parent_id"),
             "coach": ("coaches", "coach_id")}[role]
    if not any(r[table[1]] == caller_id for r in data[table[0]]):
        raise ToolError("forbidden", "Caller is not a known " + role + ".")


def search_faqs(data, caller_id, role, args):
    _check_role(role)
    _check_caller(data, caller_id, role)

    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ToolError("invalid_request", "'query' is required.")

    hits = faq.search(data["faqs"], role, query)
    results = [{"faq_id": f["faq_id"], "question": f["question"],
                "answer": f["answer"], "updated_at": f["updated_at"]}
               for f in hits]
    note = None if results else "No FAQ answers this question."
    return {"results": results, "note": note}

def reschedule_session(data, caller_id, role, args):
    _check_role(role)
    session_id = _require(args, "session_id")

    raw = args.get("new_datetime")
    if not isinstance(raw, str) or not raw.strip():
        raise ToolError("invalid_request", "'new_datetime' is required.")
    try:
        new_start = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise ToolError("invalid_request",
                        "'new_datetime' must look like 2026-12-28T17:30:00+05:30.")
    if new_start.tzinfo is None:
        raise ToolError("invalid_request", "'new_datetime' must include a timezone offset.")
    new_start = new_start.astimezone(IST)

    session = next((s for s in data["sessions"] if s["session_id"] == session_id), None)
    if session is None:
        raise ToolError("not_found", f"No session with id {session_id}.")

    # The student comes from the session record, never from the caller's args
    _check_student(data, caller_id, role, session["student_id"])

    now = _now(data)
    if session["status"] != "scheduled":
        raise ToolError("invalid_request",
                        f"Session {session_id} is {session['status']} and cannot be moved.")
    if _ist(session["start"]) <= now:
        raise ToolError("invalid_request", f"Session {session_id} has already started.")
    if new_start <= now:
        raise ToolError("invalid_request", "'new_datetime' must be in the future.")

    # Every check has passed. Only now change the record and log it.
    old_start = session["start"]
    session["start"] = new_start.isoformat()

    actions_log.append({
        "at": now.isoformat(),
        "caller_id": caller_id,
        "role": role,
        "tool": "reschedule_session",
        "args": args,
        "result": {"session_id": session_id, "old_start": old_start,
                   "new_start": session["start"]},
    })

    return {"session": {
        "session_id": session["session_id"], "student_id": session["student_id"],
        "type": session["type"], "mentor_name": session["mentor_name"],
        "start": session["start"], "duration_min": session["duration_min"],
        "status": session["status"], "summary": session.get("summary_for_family"),
    }}

MAX_TEXT = 1000


def _text(args, key):
    # Required free text with a length limit
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError("invalid_request", f"'{key}' is required.")
    value = value.strip()
    if len(value) > MAX_TEXT:
        raise ToolError("invalid_request", f"'{key}' must be {MAX_TEXT} characters or fewer.")
    return value


def escalate_to_coach(data, caller_id, role, args):
    _check_role(role)
    student_id = _require(args, "student_id")
    _check_student(data, caller_id, role, student_id)
    reason = _text(args, "reason")
    summary = _text(args, "summary")

    # The coach comes from the student's record, never from the caller
    student = next(s for s in data["students"] if s["student_id"] == student_id)
    now = _now(data).isoformat()
    task = {"task_id": f"T-{len(data['tasks']) + 1:04d}", "student_id": student_id,
            "coach_id": student["coach_id"], "reason": reason, "summary": summary,
            "created_by": caller_id, "created_at": now}

    # Every check has passed. Store the task, then log it.
    data["tasks"].append(task)
    actions_log.append({"at": now, "caller_id": caller_id, "role": role,
                        "tool": "escalate_to_coach", "args": args,
                        "result": {"task_id": task["task_id"], "coach_id": task["coach_id"]}})

    return {"task": {"task_id": task["task_id"], "student_id": student_id,
                     "coach_id": task["coach_id"], "reason": reason}}


def log_feedback(data, caller_id, role, args):
    _check_role(role)
    student_id = _require(args, "student_id")
    _check_student(data, caller_id, role, student_id)
    text = _text(args, "text")

    now = _now(data).isoformat()
    entry = {"feedback_id": f"FB-{len(data['feedback']) + 1:04d}", "student_id": student_id,
             "text": text, "created_by": caller_id, "created_at": now}

    # Stored as plain text. Nothing in it is ever executed or acted on.
    data["feedback"].append(entry)
    actions_log.append({"at": now, "caller_id": caller_id, "role": role,
                        "tool": "log_feedback", "args": args,
                        "result": {"feedback_id": entry["feedback_id"]}})

    return {"feedback": {"feedback_id": entry["feedback_id"], "student_id": student_id}}