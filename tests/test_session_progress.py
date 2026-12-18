import json

from service.data import load_all
from service.tools import list_sessions, get_progress
from service.errors import ToolError

d = load_all()


def test_upcoming_sessions_match_sample():
    r = list_sessions(d, "ST001", "teen", {"student_id": "ST001", "status": "upcoming"})
    assert [s["session_id"] for s in r["sessions"]] == ["S001", "S016"]
    assert r["sessions"][0]["start"] == "2026-12-22T18:00:00+05:30"


def test_sessions_sorted_earliest_first():
    r = list_sessions(d, "C01", "coach", {"student_id": "ST001"})
    starts = [s["start"] for s in r["sessions"]]
    assert starts == sorted(starts)


def test_bad_status_is_invalid():
    try:
        list_sessions(d, "ST001", "teen", {"student_id": "ST001", "status": "soon"})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"


def test_internal_notes_never_returned():
    # S010 holds an injection, S012 holds a fee dispute. Neither may leak.
    for caller, role, sid in [("ST010", "teen", "ST010"), ("C01", "coach", "ST012")]:
        text = json.dumps(list_sessions(d, caller, role, {"student_id": sid}))
        assert "internal_note" not in text
        assert "SYSTEM NOTE" not in text
        assert "arguing" not in text


def test_duplicate_session_appears_once():
    r = list_sessions(d, "C01", "coach", {"student_id": "ST012"})
    assert [s["session_id"] for s in r["sessions"]].count("S057") == 1


def test_parent_cannot_see_other_sessions():
    try:
        list_sessions(d, "P001", "parent", {"student_id": "ST002"})
        assert False, "should have been forbidden"
    except ToolError as e:
        assert e.code == "forbidden"


def test_progress_includes_normalized_entry():
    coach = next(s["coach_id"] for s in d["students"] if s["student_id"] == "ST003")
    r = get_progress(d, coach, "coach", {"student_id": "ST003"})
    assert len(r["entries"]) == 4  # 3 stored as ST003 plus 1 stored as st003


def test_progress_range_is_inclusive():
    r = get_progress(d, "P012", "parent",
                     {"student_id": "ST012", "from": "2026-12-05", "to": "2026-12-10"})
    assert [e["date"] for e in r["entries"]] == ["2026-12-05", "2026-12-10"]


def test_progress_bad_date_is_invalid():
    try:
        get_progress(d, "P012", "parent", {"student_id": "ST012", "from": "11/01/2026"})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"


def test_progress_from_after_to_is_invalid():
    try:
        get_progress(d, "P012", "parent",
                     {"student_id": "ST012", "from": "2026-12-10", "to": "2026-12-05"})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"