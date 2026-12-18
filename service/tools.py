from service.access import can_access
from service.errors import ToolError

VALID_ROLES = {"teen", "parent", "coach"}


def _check_role(role):
    if role not in VALID_ROLES:
        raise ToolError("invalid_request", f"Unknown role: {role}")


def _require(args, key):
    # Read a required text argument; normalize IDs to uppercase
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ToolError("invalid_request", f"'{key}' is required.")
    return value.strip().upper()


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

    # Unknown ID is not_found; a known student the caller can't see is forbidden
    if not any(s["student_id"] == student_id for s in data["students"]):
        raise ToolError("not_found", f"No student with id {student_id}.")
    if not can_access(data, caller_id, role, student_id):
        raise ToolError("forbidden", "You can only view roadmaps for students you are linked to.")

    roadmap = next((r for r in data["roadmaps"] if r["student_id"] == student_id), None)
    if roadmap is None:
        return {"student_id": student_id, "updated_at": None, "goals": [],
                "note": "No roadmap has been set up for this student yet."}
    return {"student_id": student_id, "updated_at": roadmap["updated_at"],
            "goals": roadmap["goals"]}