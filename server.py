#!/usr/bin/env python3
"""Hermes Subagent MCP server.

A zero-dependency stdio MCP server. Exposes one tool, `hermes_delegate`, that
runs the local Hermes Agent in one-shot full-auto mode and returns its output.
"""
import json
import os
import shutil
import subprocess
import sys

SERVER_NAME = "hermes-subagent"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"

TOOL = {
    "name": "hermes_delegate",
    "description": (
        "Delegate a self-contained task to the local Hermes Agent (a full AI "
        "assistant CLI with its own tools, skills, and memory) and return its "
        "final answer. Runs Hermes one-shot in full-auto mode; Hermes completes "
        "the task on its own and returns the result. Use to offload subtasks to "
        "a second agent."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "The task/instruction for Hermes."},
            "model": {"type": "string", "description": "Optional model override (hermes -m)."},
            "toolsets": {"type": "string", "description": "Optional comma-separated toolsets (hermes -t)."},
            "skills": {"type": "string", "description": "Optional comma-separated skills (hermes --skills)."},
            "worktree": {"type": "boolean", "description": "Run in an isolated git worktree (hermes --worktree). Default false."},
            "timeout_sec": {"type": "integer", "description": "Max seconds to wait for Hermes. Default 300."},
        },
        "required": ["prompt"],
    },
}


def _resolve_hermes():
    return os.environ.get("HERMES_BIN") or shutil.which("hermes")


def build_cmd(arguments):
    """Return (cmd_list, None) or (None, error_message)."""
    hermes = _resolve_hermes()
    if not hermes:
        return None, "hermes binary not found ($HERMES_BIN unset and 'hermes' not on PATH; expected ~/.local/bin/hermes)."
    prompt = arguments.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        return None, "prompt is required and must be a non-empty string."
    cmd = [hermes, "-z", prompt, "--yolo"]
    if arguments.get("worktree"):
        cmd.append("--worktree")
    if arguments.get("model"):
        cmd += ["-m", str(arguments["model"])]
    if arguments.get("toolsets"):
        cmd += ["-t", str(arguments["toolsets"])]
    if arguments.get("skills"):
        cmd += ["--skills", str(arguments["skills"])]
    return cmd, None


def run_hermes(arguments):
    """Return (text, is_error)."""
    cmd, error = build_cmd(arguments)
    if error:
        return error, True
    try:
        timeout = int(arguments.get("timeout_sec", 300))
    except (TypeError, ValueError):
        timeout = 300
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ("ERROR timeout after %ds. Try a larger timeout_sec or a narrower task." % timeout), True
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").splitlines()[-20:])
        return ("ERROR exit=%d\n%s" % (proc.returncode, tail)), True
    out = (proc.stdout or "").strip()
    if not out:
        return "Hermes produced no output (exit 0).", False
    return out, False


def ok(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def err(rid, code, message):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def handle(req):
    method = req.get("method")
    rid = req.get("id")
    if method == "initialize":
        return ok(rid, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method == "ping":
        return ok(rid, {})
    if method == "tools/list":
        return ok(rid, {"tools": [TOOL]})
    if method == "tools/call":
        params = req.get("params") or {}
        if params.get("name") != "hermes_delegate":
            return err(rid, -32602, "Unknown tool: %s" % params.get("name"))
        text, is_error = run_hermes(params.get("arguments") or {})
        return ok(rid, {"content": [{"type": "text", "text": text}], "isError": is_error})
    if method and method.startswith("notifications/"):
        return None
    if rid is None:
        return None
    return err(rid, -32601, "Method not found: %s" % method)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
