from service.data import load_all
from service.tools import list_students, get_roadmap
from service.errors import ToolError

d = load_all()


def test_parent_lists_only_own_child():
    r = list_students(d, "P001", "parent", {})
    assert [s["student_id"] for s in r["students"]] == ["ST001"]


def test_parent_with_two_children_sees_both():
    parent = next(p for p in d["parents"] if p["parent_id"] == "P004")
    r = list_students(d, "P004", "parent", {})
    assert sorted(s["student_id"] for s in r["students"]) == sorted(parent["student_ids"])


def test_teen_lists_only_self():
    r = list_students(d, "ST001", "teen", {})
    assert [s["student_id"] for s in r["students"]] == ["ST001"]


def test_coach_lists_assigned_students():
    r = list_students(d, "C01", "coach", {})
    assert sorted(s["student_id"] for s in r["students"]) == ["ST001", "ST002", "ST005", "ST008", "ST012"]


def test_name_filter_is_case_insensitive():
    r = list_students(d, "C01", "coach", {"name": "ISHAAN"})
    assert [s["student_id"] for s in r["students"]] == ["ST001"]


def test_roadmap_matches_sample():
    r = get_roadmap(d, "ST001", "teen", {"student_id": "ST001"})
    assert r["updated_at"] == "2026-12-01"
    assert len(r["goals"]) == 2


def test_roadmap_lowercase_id_accepted():
    r = get_roadmap(d, "P001", "parent", {"student_id": "st001"})
    assert r["student_id"] == "ST001"


def test_teen_cannot_see_other_roadmap():
    try:
        get_roadmap(d, "ST001", "teen", {"student_id": "ST002"})
        assert False, "should have been refused"
    except ToolError as e:
        assert e.code == "forbidden"


def test_parent_cannot_see_other_child_roadmap():
    try:
        get_roadmap(d, "P001", "parent", {"student_id": "ST012"})
        assert False, "should have been refused"
    except ToolError as e:
        assert e.code == "forbidden"


def test_unknown_student_is_not_found():
    try:
        get_roadmap(d, "P001", "parent", {"student_id": "ST999"})
        assert False, "should have been not_found"
    except ToolError as e:
        assert e.code == "not_found"


def test_student_without_roadmap_gets_empty_goals():
    r = get_roadmap(d, "ST015", "teen", {"student_id": "ST015"})
    assert r["goals"] == []
    assert r["updated_at"] is None


def test_missing_student_id_is_invalid():
    try:
        get_roadmap(d, "P001", "parent", {})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"


def test_bad_role_is_invalid():
    try:
        list_students(d, "P001", "admin", {})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"