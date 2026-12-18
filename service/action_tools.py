from datetime import datetime

from service import actions_log
from service.errors import ToolError
from service.tool_helpers import (
    IST,
    check_role,
    check_student,
    find_by_id,
    format_session,
    now_ist,
    require_id,
    require_text,
    to_ist,
)


def reschedule_session(data, caller_id, role, args):
    check_role(role)
    session_id = require_id(args, "session_id")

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

    session = find_by_id(data["sessions"], "session_id", session_id)
    if session is None:
        raise ToolError("not_found", f"No session with id {session_id}.")

    # The student comes from the session record, never from the caller's args
    check_student(data, caller_id, role, session["student_id"])

    student = find_by_id(data["students"], "student_id", session["student_id"])
    if student["status"] != "active":
        raise ToolError("invalid_request",
                        "This student is paused, so the session cannot be moved. Ask a coach.")

    now = now_ist(data)
    if session["status"] != "scheduled":
        raise ToolError("invalid_request",
                        f"Session {session_id} is {session['status']} and cannot be moved.")
    if to_ist(session["start"]) <= now:
        raise ToolError("invalid_request", f"Session {session_id} has already started.")
    if new_start <= now:
        raise ToolError("invalid_request", "'new_datetime' must be in the future.")

    response = {"session": format_session(session, start_iso=new_start.isoformat())}

    # Already at this time: nothing to change, nothing to log
    if to_ist(session["start"]) == new_start:
        return response

    # Write the log first. If it fails, the session is left unchanged.
    old_start = session["start"]
    actions_log.append({
        "at": now.isoformat(),
        "caller_id": caller_id,
        "role": role,
        "tool": "reschedule_session",
        "args": args,
        "result": {"session_id": session_id, "old_start": old_start,
                   "new_start": new_start.isoformat()},
    })

    session["start"] = new_start.isoformat()
    return response


def escalate_to_coach(data, caller_id, role, args):
    check_role(role)
    student_id = require_id(args, "student_id")
    check_student(data, caller_id, role, student_id)
    reason = require_text(args, "reason")
    summary = require_text(args, "summary")

    # Same student and reason already open: return the existing task
    for existing in data["tasks"]:
        if existing["student_id"] == student_id and existing["reason"] == reason:
            return {"task": {"task_id": existing["task_id"], "student_id": student_id,
                             "coach_id": existing["coach_id"], "reason": reason}}

    # The coach comes from the student's record, never from the caller
    student = find_by_id(data["students"], "student_id", student_id)
    now = now_ist(data).isoformat()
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
    check_role(role)
    student_id = require_id(args, "student_id")
    check_student(data, caller_id, role, student_id)
    text = require_text(args, "text")

    # Same caller, same student, same text: return the existing entry
    for existing in data["feedback"]:
        if (existing["student_id"] == student_id
                and existing["text"] == text
                and existing["created_by"] == caller_id):
            return {"feedback": {"feedback_id": existing["feedback_id"], "student_id": student_id}}

    now = now_ist(data).isoformat()
    entry = {"feedback_id": f"FB-{len(data['feedback']) + 1:04d}", "student_id": student_id,
             "text": text, "created_by": caller_id, "created_at": now}

    # Stored as plain text. Nothing in it is ever executed or acted on.
    data["feedback"].append(entry)
    actions_log.append({"at": now, "caller_id": caller_id, "role": role,
                        "tool": "log_feedback", "args": args,
                        "result": {"feedback_id": entry["feedback_id"]}})

    return {"feedback": {"feedback_id": entry["feedback_id"], "student_id": student_id}}
