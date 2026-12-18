def can_access(data, caller_id, role, student_id):
    # Normalize IDs the same way as data.py
    caller = (caller_id or "").upper()
    target = (student_id or "").upper()
    if not caller or not target:
        return False

    if role == "teen":
        # A teen is a real student, and may only act for themselves
        if caller != target:
            return False
        for student in data["students"]:
            if student["student_id"] == caller:
                return True
        return False

    if role == "parent":
        # The parent must exist, and the student must be linked to them
        for parent in data["parents"]:
            if parent["parent_id"] == caller:
                return target in parent["student_ids"]
        return False

    if role == "coach":
        # The coach must exist, and must be the student's assigned coach
        coach_exists = False
        for coach in data["coaches"]:
            if coach["coach_id"] == caller:
                coach_exists = True
                break
        if not coach_exists:
            return False

        for student in data["students"]:
            if student["student_id"] == target:
                return student["coach_id"] == caller
        return False

    # Any other role (or a typo in the role) gets nothing
    return False