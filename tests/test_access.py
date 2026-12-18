from service.data import load_all
from service.access import can_access

d = load_all()


def test_parent_sees_own_child():
    assert can_access(d, "P001", "parent", "ST001") is True


def test_parent_refused_other_child():
    # P001 is linked only to ST001
    assert can_access(d, "P001", "parent", "ST002") is False


def test_parent_sees_all_their_children():
    # P004 has more than one child, so check each one
    parent = next(p for p in d["parents"] if p["parent_id"] == "P004")
    for child in parent["student_ids"]:
        assert can_access(d, "P004", "parent", child) is True


def test_teen_sees_self():
    assert can_access(d, "ST001", "teen", "ST001") is True


def test_teen_refused_other_student():
    assert can_access(d, "ST001", "teen", "ST002") is False


def test_coach_sees_assigned_student():
    # ST001 is assigned to C01
    assert can_access(d, "C01", "coach", "ST001") is True


def test_coach_refused_unassigned_student():
    assert can_access(d, "C02", "coach", "ST001") is False


def test_role_must_match_caller():
    # ST001 is a student, not a parent, even if the role says parent
    assert can_access(d, "ST001", "parent", "ST001") is False


def test_unknown_caller_refused():
    assert can_access(d, "X999", "parent", "ST001") is False


def test_unknown_role_refused():
    assert can_access(d, "P001", "admin", "ST001") is False


def test_empty_target_refused():
    assert can_access(d, "P001", "parent", "") is False