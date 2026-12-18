from service import faq
from service.access import can_access
from service.errors import ToolError
from service.tool_helpers import (
    check_caller,
    check_role,
    check_student,
    find_by_id,
    format_session,
    now_ist,
    parse_day,
    require_id,
    to_ist,
)


def list_students(data, caller_id, role, args):
    check_role(role)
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
    check_role(role)
    student_id = require_id(args, "student_id")
    check_student(data, caller_id, role, student_id)

    roadmap = find_by_id(data["roadmaps"], "student_id", student_id)
    if roadmap is None:
        return {"student_id": student_id, "updated_at": None, "goals": [],
                "note": "No roadmap has been set up for this student yet."}
    return {"student_id": student_id, "updated_at": roadmap["updated_at"],
            "goals": roadmap["goals"]}


def list_sessions(data, caller_id, role, args):
    check_role(role)
    student_id = require_id(args, "student_id")
    check_student(data, caller_id, role, student_id)

    status = args.get("status")
    if status not in (None, "upcoming", "past"):
        raise ToolError("invalid_request", "'status' must be 'upcoming', 'past' or omitted.")

    now = now_ist(data)
    rows = [s for s in data["sessions"] if s["student_id"] == student_id]
    if status == "upcoming":
        rows = [s for s in rows if to_ist(s["start"]) > now]
    elif status == "past":
        rows = [s for s in rows if to_ist(s["start"]) <= now]
    rows.sort(key=lambda s: to_ist(s["start"]))

    return {"sessions": [
        format_session(s, start_iso=to_ist(s["start"]).isoformat())
        for s in rows
    ]}


def get_progress(data, caller_id, role, args):
    check_role(role)
    student_id = require_id(args, "student_id")
    check_student(data, caller_id, role, student_id)

    start = parse_day(args.get("from"), "from")
    end = parse_day(args.get("to"), "to")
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


def search_faqs(data, caller_id, role, args):
    check_role(role)
    check_caller(data, caller_id, role)

    query = args.get("query")
    if not isinstance(query, str) or not query.strip():
        raise ToolError("invalid_request", "'query' is required.")

    hits = faq.search(data["faqs"], role, query)
    results = [{"faq_id": f["faq_id"], "question": f["question"],
                "answer": f["answer"], "updated_at": f["updated_at"]}
               for f in hits]
    note = None if results else "No FAQ answers this question."
    return {"results": results, "note": note}
