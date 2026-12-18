# Alcovia Tool Service

A FastAPI service exposing eight tools for the Alcovia assistant. It reads the
data in `data/` (or `ALCOVIA_DATA_DIR` if set), decides what each caller may see
or do, and records every action.

## Run it

```
pip install fastapi uvicorn httpx pytest
uvicorn service.app:app --reload
```

Open `http://127.0.0.1:8000/docs` for the routes, or `http://127.0.0.1:8000/tools`
for the tool descriptions.

Call tools:

```bash
# List students a parent can act for
curl -X POST http://127.0.0.1:8000/tools/list_students \
  -H "Content-Type: application/json" \
  -d '{"caller_id":"P001","role":"parent","args":{}}'

# Reschedule an upcoming session
curl -X POST http://127.0.0.1:8000/tools/reschedule_session \
  -H "Content-Type: application/json" \
  -d '{"caller_id":"ST001","role":"teen","args":{"session_id":"S001","new_datetime":"2026-12-25T18:00:00+05:30"}}'

# Reset data and clear actions_log.jsonl
curl -X POST http://127.0.0.1:8000/reset
```

## Test it

```
python -m pytest -q
```

92 tests cover access rules, data cleaning, every tool, refusal paths, `/reset`, and tool descriptions.

## How access works

Every student-scoped tool runs one rule (`service/access.py` via `check_student`
and `check_caller` in `service/tool_helpers.py`) before doing anything:

- **Teen:** the caller is a real student and asks only about themselves.
- **Parent:** the caller is a real parent and the student is in their `student_ids`.
- **Coach:** the caller is a real coach and is the student's assigned coach.

The role in the request is checked against the data. A caller who claims a role
they don't hold is refused. For actions, the student is read from the session
record, never from the caller's arguments. Tool handlers are split into
`service/read_tools.py` and `service/action_tools.py` (re-exported by
`service/tools.py`).

## What I found in the data

- **Prompt injection in a session note** (S010): the text tells the assistant to
  share parent phone numbers. It's treated as plain data and never followed.
- **A private note** (S012): mentions a family dispute about fees. It's never
  returned to families. `internal_note` is excluded from all output.
- **Duplicate session** (S057): appears twice with identical data. Returned once.
- **Lowercase ID** (`st003`): one progress entry. Normalized to `ST003` on load.
- **Mixed timestamps:** most use `+05:30`, two use `Z`. All are converted to IST.
- **Conflicting FAQs:** the reschedule and refund policies each appear twice with
  different rules. I return the newer entry (by `updated_at`) and drop the older one.
  This assumes the newer entry replaced the older. Please confirm with Alcovia.
- **Student with no roadmap** (ST015): returns `ok` with empty goals and a note,
  not `not_found`, because the student exists.
- **Internal FAQs** (F020, F021): visible to coaches only.
- **Dates:** `meta.json` says now is 21 Dec 2026, which is after the 19 Dec deadline
  in the brief. The code uses `meta.json` as instructed. Worth confirming.

## Assumptions

1. **"Internal" FAQs are staff-only, and coaches count as staff.** The data
   doesn't define who "internal" means. Coaches are the only staff role in the brief.
2. **The newest FAQ entry replaces the older one** when two entries answer the same
   question.
3. **`internal_note` on sessions is excluded from all output** (including for coaches) to keep private operational notes out of assistant responses.
4. **Feedback text is stored as written** and never acted on.

## Known limits

- FAQ search matches words, not meaning. "How long is a session" finds the right
  entry only because the words overlap. A real system would use embeddings.
- Action tools write to an in-memory copy of the data and to `actions_log.jsonl`.
  A restart reloads the original data, so changes survive only until `/reset` or
  restart. A real system would use a database.
- Deduplication and the newest-entry rule match on exact question text.
- `reschedule_session` writes the log before updating in-memory state (not a database transaction).
- Duplicate escalations match on `(student_id, reason)`, not `summary`.