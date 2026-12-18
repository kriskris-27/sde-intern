import json

import pytest

from service import actions_log
from service.data import load_all
from service.errors import ToolError
from service.tools import reschedule_session, list_sessions

NEW = "2026-12-25T18:00:00+05:30"  # after meta now (21 Dec 10:00 IST)


@pytest.fixture
def d(monkeypatch, tmp_path):
    # Fresh data and a temporary log for every test
    monkeypatch.setattr(actions_log, "LOG_PATH", tmp_path / "log.jsonl")
    return load_all()


def session(d, sid):
    return next(s for s in d["sessions"] if s["session_id"] == sid)


def refused(fn, code):
    try:
        fn()
    except ToolError as e:
        assert e.code == code
        return
    raise AssertionError(f"expected {code}")


def test_teen_reschedules_own_session(d):
    r = reschedule_session(d, "ST001", "teen", {"session_id": "S001", "new_datetime": NEW})
    assert r["session"]["start"] == NEW
    assert r["session"]["status"] == "scheduled"


def test_change_is_visible_to_later_calls(d):
    reschedule_session(d, "ST001", "teen", {"session_id": "S001", "new_datetime": NEW})
    r = list_sessions(d, "ST001", "teen", {"student_id": "ST001", "status": "upcoming"})
    assert r["sessions"][0]["start"] == NEW


def test_parent_reschedules_linked_child(d):
    r = reschedule_session(d, "P001", "parent", {"session_id": "S001", "new_datetime": NEW})
    assert r["session"]["session_id"] == "S001"


def test_teen_cannot_move_other_students_session(d):
    refused(lambda: reschedule_session(d, "ST002", "teen",
            {"session_id": "S001", "new_datetime": NEW}), "forbidden")


def test_coach_not_assigned_is_refused(d):
    # ST001 is assigned to C01, not C02
    refused(lambda: reschedule_session(d, "C02", "coach",
            {"session_id": "S001", "new_datetime": NEW}), "forbidden")


def test_fake_parent_is_refused(d):
    refused(lambda: reschedule_session(d, "X999", "parent",
            {"session_id": "S001", "new_datetime": NEW}), "forbidden")


def test_unknown_session_is_not_found(d):
    refused(lambda: reschedule_session(d, "P001", "parent",
            {"session_id": "S999", "new_datetime": NEW}), "not_found")


def test_completed_session_cannot_move(d):
    # S008 belongs to ST010 and is completed
    refused(lambda: reschedule_session(d, "ST010", "teen",
            {"session_id": "S008", "new_datetime": NEW}), "invalid_request")


def test_cancelled_session_cannot_move(d):
    # S009 belongs to ST004 (not ST009) and is cancelled.
    # Use the student's own login so the access check passes
    # and the status check is what refuses it.
    refused(lambda: reschedule_session(d, "ST004", "teen",
            {"session_id": "S009", "new_datetime": NEW}), "invalid_request")


def test_session_owner_is_read_from_record(d):
    # P009 is not linked to S009's student, so the caller must be refused
    # even though P009 is a real parent
    assert session(d, "S009")["student_id"] == "ST004"
    refused(lambda: reschedule_session(d, "P009", "parent",
            {"session_id": "S009", "new_datetime": NEW}), "forbidden")


def test_new_time_in_past_is_refused(d):
    refused(lambda: reschedule_session(d, "P001", "parent",
            {"session_id": "S001", "new_datetime": "2026-12-01T10:00:00+05:30"}), "invalid_request")


def test_new_time_without_offset_is_refused(d):
    refused(lambda: reschedule_session(d, "P001", "parent",
            {"session_id": "S001", "new_datetime": "2026-12-25T18:00:00"}), "invalid_request")


def test_refused_call_changes_nothing_and_logs_nothing(d, tmp_path):
    before = session(d, "S001")["start"]
    refused(lambda: reschedule_session(d, "ST002", "teen",
            {"session_id": "S001", "new_datetime": NEW}), "forbidden")
    assert session(d, "S001")["start"] == before
    assert not actions_log.LOG_PATH.exists()


def test_success_writes_one_log_line(d):
    reschedule_session(d, "ST001", "teen", {"session_id": "S001", "new_datetime": NEW})
    lines = actions_log.LOG_PATH.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["tool"] == "reschedule_session"
    assert entry["caller_id"] == "ST001"
    assert entry["result"]["new_start"] == NEW


def test_lowercase_session_id_accepted(d):
    r = reschedule_session(d, "ST001", "teen", {"session_id": "s001", "new_datetime": NEW})
    assert r["session"]["session_id"] == "S001"


def test_same_reschedule_twice_logs_once(d):
    args = {"session_id": "S001", "new_datetime": NEW}
    reschedule_session(d, "ST001", "teen", args)
    reschedule_session(d, "ST001", "teen", args)
    lines = actions_log.LOG_PATH.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1


def test_paused_student_session_cannot_move(d):
    d["students"][0]["status"] = "paused"  # ST001 is first in the list
    refused(lambda: reschedule_session(d, "ST001", "teen",
            {"session_id": "S001", "new_datetime": NEW}), "invalid_request")


def test_log_failure_leaves_session_unchanged(d, monkeypatch):
    def broken(entry):
        raise OSError("disk full")
    monkeypatch.setattr(actions_log, "append", broken)
    before = session(d, "S001")["start"]
    try:
        reschedule_session(d, "ST001", "teen", {"session_id": "S001", "new_datetime": NEW})
    except OSError:
        pass
    assert session(d, "S001")["start"] == before