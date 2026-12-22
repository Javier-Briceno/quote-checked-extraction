"""Ask a language model to fill the fields from the text of one page."""
import json
import subprocess
import tempfile
from pathlib import Path

PROMPT = Path(__file__).with_name("prompt.md").read_text(encoding="utf-8")
FIELDS = ("address", "opening_hours", "ebike_repair", "pickup_service")

_field = {
    "type": "object",
    "properties": {"value": {"type": ["string", "null"]}, "quote": {"type": ["string", "null"]}},
    "required": ["value", "quote"],
    "additionalProperties": False,
}
SCHEMA = {
    "type": "object",
    "properties": {f: _field for f in FIELDS},
    "required": list(FIELDS),
    "additionalProperties": False,
}


def extract(text, model="sonnet"):
    """One call of the Claude Code command line tool (`claude -p`) for one page."""
    cmd = [
        "claude", "-p",
        "--output-format", "json",
        "--json-schema", json.dumps(SCHEMA),
        "--model", model,
        "--tools", "",  # the model gets no tools: page text is untrusted
        "--setting-sources", "project",  # leave out the user's global settings
        "--no-session-persistence",
        "--system-prompt", "You extract facts from website text and answer only in the requested JSON.",
    ]
    # An empty directory, so that no project settings or instruction files are picked up.
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run(cmd, input=f"{PROMPT}\n{text}", capture_output=True, text=True,
                             encoding="utf-8", timeout=300, cwd=tmp)
    if run.returncode != 0:
        raise RuntimeError(run.stderr or run.stdout)
    out = json.loads(run.stdout)
    fields = out.get("structured_output")
    return json.loads(out["result"]) if fields is None else fields
