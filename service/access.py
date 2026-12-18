def can_access(data, caller_id, role, student_id):
    # Normalize IDs the same way as data.py
    caller = (caller_id or "").upper()
    target = (student_id or "").upper()
    if not caller or not target:
        return False

    if role == "teen":
        # A teen is a real student, and may only act for themselves
        is_student = any(s["student_id"] == caller for s in data["students"])
        return is_student and caller == target

    if role == "parent":
        # The parent must exist, and the student must be linked to them
        parent = next((p for p in data["parents"] if p["parent_id"] == caller), None)
        return parent is not None and target in parent["student_ids"]

    if role == "coach":
        # The coach must exist, and must be the student's assigned coach
        is_coach = any(c["coach_id"] == caller for c in data["coaches"])
        student = next((s for s in data["students"] if s["student_id"] == target), None)
        return is_coach and student is not None and student["coach_id"] == caller

    # Any other role (or a typo in the role) gets nothing
    return False