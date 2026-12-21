#!/usr/bin/env python3
"""Ariadne as an MCP server, for use with no app open: `ariadne mcp`, over stdio. Standard library only.

Read and draft only. A client can look at what's waiting, find where things went, and draft a plan. Approving, moving and undoing stay
with you, in the Ariadne app or the `ariadne` command, because nothing moves without your yes (RULES.md, rule 1).
"""
import sys

sys.dont_write_bytecode = True  # the app bundle must stay exactly as it was signed

import csv
import json
import os
import subprocess
from pathlib import Path

CLI = Path(__file__).resolve().parent / "cli.py"
PROTOCOL = "2025-06-18"
VERSION = "1"  # this server's own interface, not the app's version
PATHS = {"type": "array", "items": {"type": "string"}, "description": "Folders to look in, like ~/Downloads. Leave out for your watched folders."}
PLAN = {"type": "string", "description": "A plan's file name, as `plans` lists it."}


def tool(name, description, properties=None, required=()):
    return {"name": name, "description": description, "annotations": {"readOnlyHint": name != "draft_plan"},
            "inputSchema": {"type": "object", "properties": properties or {}, "required": list(required), "additionalProperties": False}}


TOOLS = [
    tool("count", "How many files and notes are waiting to be filed in your watched folders."),
    tool("scan", "A read-only list of what's in folders, with what Ariadne would skip.", {"paths": PATHS, "deep": {"type": "boolean", "description": "Include subfolders."}}),
    tool("dupes", "Duplicate files.", {"paths": PATHS, "hash": {"type": "boolean", "description": "Compare contents, not just names and sizes. Slower."}}),
    tool("where", "Where a filed file or note went.", {"name": {"type": "string", "description": "Part of its name."}}, ["name"]),
    tool("secrets", "Files that look like they hold passwords or keys. Names only: the values are never read out.", {"paths": PATHS}),
    tool("plans", "Your filing plans."),
    tool("show", "A plan's rows and which are approved.", {"plan": PLAN}, ["plan"]),
    tool("check", "Dry run of a plan: missing files, clashes, protected paths. Moves nothing.", {"plan": PLAN}, ["plan"]),
    tool("history", "Past batches of moves, each of which can be undone in the app or with `ariadne undo`."),
    tool("doctor", "What's working and which macOS permission is missing."),
    tool("notes_folders", "Your Apple Notes folders and how many notes each holds."),
    tool("notes_find", "Notes whose title matches.", {"query": {"type": "string"}}, ["query"]),
    tool("draft_plan", "Draft a filing plan. Every row starts unapproved: you review and approve it in the Ariadne app or with `ariadne approve`, "
         "then it moves. Returns the plan's name and its dry-run check.",
         {"name": {"type": "string", "description": "A short name, like downloads-december."},
          "rows": {"type": "array", "minItems": 1, "maxItems": 2000, "items": {"type": "object", "additionalProperties": False, "required": ["current_path", "proposed_path"],
                   "properties": {"current_path": {"type": "string"}, "proposed_path": {"type": "string", "description": "Including the new name."},
                                  "reason": {"type": "string"}}}}},
         ["name", "rows"]),
]


def cli(*args):
    """The same command you'd type, so the MCP server can't do anything the command can't."""
    p = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600, env=os.environ)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout).strip()[-2000:] or f"ariadne {args[0]} failed")
    return p.stdout.strip()


def paths(a):
    return [x for p in a.get("paths") or [] for x in ("--path", str(p))]


def draft_plan(a):
    made = json.loads(cli("new-plan", "--name", str(a["name"])))
    plan = Path(os.path.expanduser(made["plan"]))
    with open(plan, "a", newline="") as f:
        w = csv.writer(f)
        for r in a["rows"]:
            w.writerow(["", str(r["current_path"]), str(r["proposed_path"]), str(r.get("reason", ""))])  # approve stays blank
    return json.dumps({"plan": plan.name, "rows": len(a["rows"]), "approved": 0, "check": json.loads(cli("check", "--plan", plan.name)),
                       "next": "Show the plan to the user. They approve it in the Ariadne app or with `ariadne approve`, then it moves."}, ensure_ascii=False)


CALLS = {
    "count": lambda a: cli("count"),
    "scan": lambda a: cli("scan", *paths(a), *(["--deep"] if a.get("deep") else [])),
    "dupes": lambda a: cli("dupes", *paths(a), *(["--hash"] if a.get("hash") else [])),
    "where": lambda a: cli("where", str(a["name"]), "--text"),
    "secrets": lambda a: cli("secrets", *paths(a)),
    "plans": lambda a: cli("plans"),
    "show": lambda a: cli("show", "--plan", str(a["plan"])),
    "check": lambda a: cli("check", "--plan", str(a["plan"])),
    "history": lambda a: cli("history"),
    "doctor": lambda a: cli("doctor"),
    "notes_folders": lambda a: cli("notes", "folders"),
    "notes_find": lambda a: cli("notes", "find", "--query", str(a["query"])),
    "draft_plan": draft_plan,
}


def answer(msg):
    """The reply to one JSON-RPC message, or None for a notification."""
    method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion") or PROTOCOL, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "ariadne", "version": VERSION},
                  "instructions": "Ariadne files the user's files and Apple Notes. Read and draft only: nothing moves until the user approves a plan "
                                  "in the Ariadne app or with the `ariadne` command. Never put a secret's value in a plan or a reply."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        spec = next((t for t in TOOLS if t["name"] == name), None)
        if spec is None:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"No tool called {name}"}}
        missing = [k for k in spec["inputSchema"]["required"] if k not in args]
        unknown = [k for k in args if k not in spec["inputSchema"]["properties"]]
        if missing or unknown:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"missing {missing}, unknown {unknown}"}}
        try:
            result = {"content": [{"type": "text", "text": CALLS[name](args)}]}
        except (RuntimeError, ValueError, KeyError, OSError, subprocess.TimeoutExpired) as e:
            result = {"content": [{"type": "text", "text": str(e)}], "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown method {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            reply = answer(msg) if isinstance(msg, dict) else {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
