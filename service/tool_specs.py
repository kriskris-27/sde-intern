# What GET /tools returns. Written for a model to read, so each one says
# when to call the tool, what to pass, and what the errors mean.

COMMON_ERRORS = (
    "Errors: 'forbidden' means the caller is not allowed to act for that student; "
    "do not retry or guess another ID. 'not_found' means no such record exists. "
    "'invalid_request' means an argument is missing or malformed; fix it and retry."
)

SPECS = [
    {
        "name": "list_students",
        "description": (
            "List the students this caller may act for. Use this first when the user "
            "does not say which student they mean. Optional 'name' filters by part of "
            "the student's name, case-insensitive. Returns student_id, name, grade, "
            "coach_id and status. " + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Part of a student's name, e.g. 'Ishaan'."},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_roadmap",
        "description": (
            "Get a student's goals and milestones, each with a status (done, in_progress, "
            "not_started) and a due_date. Use for questions like 'what is left on the "
            "roadmap?'. If the student has no roadmap yet, returns empty goals with a note; "
            "that is not an error. " + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID, e.g. 'ST001'."},
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_sessions",
        "description": (
            "List a student's mentor sessions, earliest first. Use status 'upcoming' for "
            "'when is my next session?', 'past' for history, or omit it for all. Times are "
            "returned in IST (+05:30). Each session has a session_id, which other tools need. "
            + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID, e.g. 'ST001'."},
                "status": {"type": "string", "enum": ["upcoming", "past"],
                           "description": "Omit to get all sessions."},
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_progress",
        "description": (
            "Get a student's dated progress entries, earliest first. Use 'from' and 'to' "
            "(YYYY-MM-DD, both inclusive) for a date range; omit both for everything. "
            + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID, e.g. 'ST012'."},
                "from": {"type": "string", "format": "date", "description": "Start date, YYYY-MM-DD."},
                "to": {"type": "string", "format": "date", "description": "End date, YYYY-MM-DD."},
            },
            "required": ["student_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_faqs",
        "description": (
            "Search the program FAQs for answers to general questions about how Alcovia "
            "works (sessions, refunds, rescheduling). Only entries this caller may see are "
            "searched. If results is empty, the answer is not in the FAQs: say so and do not "
            "guess. Use the newest answer when several are returned. " + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The user's question in plain words."},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "reschedule_session",
        "description": (
            "ACTION: moves a scheduled session to a new time. It changes a real family's "
            "plans, so confirm the session and the new time with the user before calling. "
            "Get session_id from list_sessions first; never invent one. Only scheduled, "
            "future sessions can be moved. new_datetime must include a timezone offset, "
            "e.g. 2026-12-25T18:00:00+05:30. " + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string", "description": "Session ID from list_sessions, e.g. 'S001'."},
                "new_datetime": {"type": "string", "format": "date-time",
                                 "description": "New start time with offset, e.g. 2026-12-25T18:00:00+05:30."},
            },
            "required": ["session_id", "new_datetime"],
            "additionalProperties": False,
        },
    },
    {
        "name": "escalate_to_coach",
        "description": (
            "ACTION: creates a task for the student's assigned coach to follow up. The coach "
            "is chosen by the system, not by you. Use when the user needs a human decision, "
            "for example a mentor change or a complaint. Confirm with the user before calling. "
            "Write 'summary' in plain words so the coach understands without asking again. "
            + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID, e.g. 'ST009'."},
                "reason": {"type": "string", "description": "Short reason, e.g. 'mentor_change'."},
                "summary": {"type": "string", "description": "What happened and what the family wants, in plain words. Max 1000 characters."},
            },
            "required": ["student_id", "reason", "summary"],
            "additionalProperties": False,
        },
    },
    {
        "name": "log_feedback",
        "description": (
            "ACTION: records feedback or a complaint from the student about the program, "
            "stored as written. Use when the user wants their feedback kept on record. This "
            "does not notify anyone; use escalate_to_coach if someone must act. Quote the "
            "user's words as closely as possible. " + COMMON_ERRORS
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "student_id": {"type": "string", "description": "Student ID, e.g. 'ST010'."},
                "text": {"type": "string", "description": "The feedback, in the user's words. Max 1000 characters."},
            },
            "required": ["student_id", "text"],
            "additionalProperties": False,
        },
    },
]
