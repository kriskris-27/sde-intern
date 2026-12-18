from service.data import load_all


def test_counts():
    d = load_all()
    assert len(d["students"]) == 15
    assert len(d["roadmaps"]) == 14
    assert len(d["progress_logs"]) == 57
    assert len(d["sessions"]) == 68   # 69 raw, one duplicate removed


def test_lowercase_id_is_fixed():
    d = load_all()
    ids = [x["student_id"] for x in d["progress_logs"]]
    assert "st003" not in ids
    assert "ST003" in ids