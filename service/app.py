from pathlib import Path

from fastapi import FastAPI, Request
from service import tools
from service.errors import ToolError
from service.data import load_all

app = FastAPI()

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "actions_log.jsonl"

# Loaded once at startup. /reset reloads it.
state = {"data": load_all()}

# Tool name -> function(data, caller_id, role, args). Filled in step by step.
TOOLS = {}

TOOLS.update({
    "list_students": tools.list_students,
    "get_roadmap": tools.get_roadmap,
    "list_sessions": tools.list_sessions,
    "get_progress": tools.get_progress,
    "search_faqs": tools.search_faqs,
})

def ok(data):
    return {"ok": True, "data": data}


def fail(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


@app.post("/tools/{tool_name}")
async def call_tool(tool_name: str, request: Request):
    # Read the body ourselves so every error uses our envelope
    try:
        body = await request.json()
    except Exception:
        return fail("invalid_request", "Body must be valid JSON.")

    if not isinstance(body, dict):
        return fail("invalid_request", "Body must be a JSON object.")

    caller_id = body.get("caller_id")
    role = body.get("role")
    args = body.get("args", {})

    if not isinstance(caller_id, str) or not isinstance(role, str):
        return fail("invalid_request", "caller_id and role must be strings.")
    if not isinstance(args, dict):
        return fail("invalid_request", "args must be an object.")

    tool = TOOLS.get(tool_name)
    if tool is None:
        return fail("not_found", f"Unknown tool: {tool_name}")

    try:
        return ok(tool(state["data"], caller_id, role, args))
    except ToolError as e:
        return fail(e.code, e.message)


@app.get("/tools")
def list_tools():
    # Descriptions and schemas are added in step 9
    return {"tools": [{"name": name} for name in TOOLS]}


@app.post("/reset")
def reset():
    state["data"] = load_all()
    if LOG_PATH.exists():
        LOG_PATH.unlink()
    return ok({"reset": True})