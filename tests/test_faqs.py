from service.data import load_all
from service.tools import search_faqs
from service.errors import ToolError

d = load_all()


def ids(result):
    return [r["faq_id"] for r in result["results"]]


def test_teen_cannot_see_internal_entries():
    assert ids(search_faqs(d, "ST001", "teen", {"query": "escalation SLA"})) == []


def test_coach_sees_internal_entries():
    assert "F021" in ids(search_faqs(d, "C01", "coach", {"query": "escalation"}))


def test_parent_gets_only_newest_refund_policy():
    r = ids(search_faqs(d, "P001", "parent", {"query": "refund policy"}))
    assert "F018" in r
    assert "F003" not in r  # superseded


def test_teen_gets_only_newest_reschedule_policy():
    r = ids(search_faqs(d, "ST001", "teen", {"query": "reschedule session"}))
    assert r[0] == "F017"
    assert "F002" not in r


def test_mentor_session_question_is_found():
    assert "F004" in ids(search_faqs(d, "ST004", "teen", {"query": "how long is a mentor session"}))


def test_fake_coach_cannot_see_internal_entries():
    try:
        search_faqs(d, "X999", "coach", {"query": "escalation"})
        assert False, "should have been forbidden"
    except ToolError as e:
        assert e.code == "forbidden"


def test_empty_query_is_invalid():
    try:
        search_faqs(d, "P001", "parent", {"query": "   "})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"


def test_no_match_is_honest():
    r = search_faqs(d, "P001", "parent", {"query": "zebra spaceship"})
    assert r["results"] == []
    assert r["note"] == "No FAQ answers this question."


def test_unknown_role_is_invalid():
    try:
        search_faqs(d, "P001", "admin", {"query": "refund"})
        assert False, "should have been invalid_request"
    except ToolError as e:
        assert e.code == "invalid_request"


def test_punctuation_in_query_still_matches():
    assert "F018" in ids(search_faqs(d, "P001", "parent", {"query": "refund?"}))


def test_lowercase_caller_id_works_for_faqs():
    assert "F018" in ids(search_faqs(d, "p001", "parent", {"query": "refund"}))