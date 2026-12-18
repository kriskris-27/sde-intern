from fastapi.testclient import TestClient

from service.app import app, TOOLS
from service.tool_specs import SPECS

client = TestClient(app)


def test_every_tool_has_a_spec():
    assert {s["name"] for s in SPECS} == set(TOOLS)


def test_every_spec_has_a_real_description():
    for s in SPECS:
        assert len(s["description"]) > 80, s["name"]


def test_required_args_match_schema():
    # Each required field in the schema must be a declared property
    for s in SPECS:
        p = s["parameters"]
        for field in p["required"]:
            assert field in p["properties"], f"{s['name']} requires undeclared {field}"


def test_action_tools_warn_the_model():
    actions = {s["name"]: s["description"] for s in SPECS
               if s["name"] in ("reschedule_session", "escalate_to_coach", "log_feedback")}
    for name, text in actions.items():
        assert "ACTION" in text, name


def test_get_tools_endpoint_returns_all_eight():
    r = client.get("/tools").json()
    assert len(r["tools"]) == 8
    assert all("parameters" in t for t in r["tools"])
