from fastapi.testclient import TestClient

from service import actions_log
from service.app import app, TOOLS, ToolError

client = TestClient(app)
BODY = {"caller_id": "P001", "role": "parent", "args": {}}


def test_unknown_tool():
    r = client.post("/tools/nope", json=BODY)
    assert r.json()["error"]["code"] == "not_found"


def test_bad_json():
    r = client.post("/tools/nope", content=b"{not json",
                    headers={"content-type": "application/json"})
    assert r.json()["error"]["code"] == "invalid_request"


def test_missing_caller_id():
    r = client.post("/tools/nope", json={"role": "parent", "args": {}})
    assert r.json()["error"]["code"] == "invalid_request"


def test_success_envelope(monkeypatch):
    monkeypatch.setitem(TOOLS, "echo", lambda data, c, r, a: {"said": a})
    r = client.post("/tools/echo", json={**BODY, "args": {"x": 1}})
    assert r.json() == {"ok": True, "data": {"said": {"x": 1}}}


def test_tool_error_becomes_envelope(monkeypatch):
    def refuse(data, caller_id, role, args):
        raise ToolError("forbidden", "Not allowed.")
    monkeypatch.setitem(TOOLS, "refuse", refuse)
    r = client.post("/tools/refuse", json=BODY)
    assert r.json() == {"ok": False, "error": {"code": "forbidden", "message": "Not allowed."}}


def test_reset_ok():
    r = client.post("/reset")
    assert r.json() == {"ok": True, "data": {"reset": True}}


def test_blank_caller_is_invalid():
    r = client.post("/tools/search_faqs",
                    json={"caller_id": "   ", "role": "parent", "args": {"query": "refund"}})
    assert r.json()["error"]["code"] == "invalid_request"


def test_reset_restores_session_and_clears_log(tmp_path, monkeypatch):
    monkeypatch.setattr(actions_log, "LOG_PATH", tmp_path / "log.jsonl")
    client.post("/reset")

    client.post("/tools/reschedule_session", json={
        "caller_id": "ST001", "role": "teen",
        "args": {"session_id": "S001", "new_datetime": "2026-12-25T18:00:00+05:30"}})
    assert actions_log.LOG_PATH.exists()

    client.post("/reset")
    assert not actions_log.LOG_PATH.exists()

    r = client.post("/tools/list_sessions", json={
        "caller_id": "ST001", "role": "teen",
        "args": {"student_id": "ST001", "status": "upcoming"}})
    assert r.json()["data"]["sessions"][0]["start"] == "2026-12-22T18:00:00+05:30"