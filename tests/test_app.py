from fastapi.testclient import TestClient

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