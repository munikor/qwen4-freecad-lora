#!/usr/bin/env python3
"""Drive the installed FreeCAD MCP bridge as a one-shot stdio MCP client.

ZCode connects MCP servers only at app startup, and FreeCAD was not running
when this session began, so the native mcp__freecad__* tools are absent here.
This script speaks the identical MCP protocol (through the same bridge.py) to
call execute_python with the apple-building script.

The whole conversation (initialize, notifications/initialized, tools/call)
is fed to the bridge on stdin in one pass; the bridge blocks on the remote
until FreeCAD answers, then exits at EOF. If the remote returns a job_token
(approval did not arrive in time), the script follows up with get_output_page
calls in the same way.

Security notes:
  * The bridge command is a fixed list of string literals with shell=False;
    nothing user-controlled reaches it.
  * The payload travels as JSON-RPC on stdin, never as command text.
  * The only file read is the apple script next to this file, at a fixed path.
"""
import json
import os
import subprocess
import sys

# Fixed payload path: the apple script sitting next to this file.
PAYLOAD_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "apple_script.py")
)
BRIDGE_TIMEOUT_SECONDS = 930
INIT_PARAMS = {
    "protocolVersion": "2025-11-25",
    "capabilities": {},
    "clientInfo": {"name": "zcode-apple-driver", "version": "1.0"},
}


def run_bridge(messages: list[dict]) -> subprocess.CompletedProcess:
    """Feed JSON-RPC messages to the bridge on stdin and collect its output."""
    stdin_text = "".join(
        json.dumps(m, separators=(",", ":")) + "\n" for m in messages
    )
    env = dict(os.environ)
    env["FREECAD_MCP_TIMEOUT"] = "900"
    env["FREECAD_MCP_DEBUG"] = "1"
    # Fixed argument list of string literals, never routed through a shell.
    return subprocess.run(
        ["/usr/bin/python3", "/home/mikean501/.zcode/mcp/freecad/bridge.py"],
        shell=False,
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=BRIDGE_TIMEOUT_SECONDS,
        env=env,
    )


def parse_stdout(stdout: str) -> dict[int, dict]:
    by_id: dict[int, dict] = {}
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(f"[driver] non-JSON stdout line: {line[:200]}", flush=True)
            continue
        if isinstance(msg, dict) and "id" in msg:
            by_id[msg["id"]] = msg
    return by_id


def collect_text(result: dict | None) -> str:
    texts = []
    for item in (result or {}).get("content", []):
        if item.get("type") == "text":
            texts.append(item.get("text", ""))
    return "\n".join(texts)


def main() -> int:
    with open(PAYLOAD_PATH, "r", encoding="utf-8") as fh:
        code = fh.read()

    print("[driver] calling execute_python (watch FreeCAD for an approval dialog)...", flush=True)
    completed = run_bridge(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": INIT_PARAMS},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "execute_python", "arguments": {"code": code}},
            },
        ]
    )

    for line in completed.stderr.splitlines():
        print(f"[bridge] {line}", flush=True)

    replies = parse_stdout(completed.stdout)
    init_msg = replies.get(1)
    if init_msg is not None:
        server = (init_msg.get("result") or {}).get("serverInfo", {})
        print(
            f"[driver] connected to {server.get('name')} v{server.get('version')}",
            flush=True,
        )

    call_msg = replies.get(2)
    if call_msg is None:
        print("[driver] FATAL: no response to tools/call", flush=True)
        return 1
    if call_msg.get("error"):
        print("[driver] tools/call error:", json.dumps(call_msg["error"], indent=2), flush=True)
        return 1

    result = call_msg.get("result") or {}
    text = collect_text(result)
    job_token = result.get("job_token")
    if not job_token:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                job_token = parsed.get("job_token")
        except (json.JSONDecodeError, TypeError):
            pass

    rc = 1 if result.get("isError") else 0

    if job_token:
        print("[driver] job token returned (approval timeout?); polling output pages...", flush=True)
        page = 0
        while page < 20:
            poll = run_bridge(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": INIT_PARAMS},
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "get_output_page",
                            "arguments": {"job_token": job_token, "page_no": page},
                        },
                    },
                ]
            )
            for line in poll.stderr.splitlines():
                print(f"[bridge] {line}", flush=True)
            poll_replies = parse_stdout(poll.stdout)
            poll_msg = poll_replies.get(2)
            if poll_msg is None or poll_msg.get("error"):
                print("[driver] polling failed:", json.dumps(poll_msg, indent=2), flush=True)
                print("[driver] approve the dialog in FreeCAD if one is waiting", flush=True)
                rc = 1
                break
            pres = poll_msg.get("result") or {}
            ptext = collect_text(pres)
            print(f"[driver] --- page {page} ---", flush=True)
            print(ptext, flush=True)
            has_more = bool(pres.get("has_more"))
            if not has_more:
                try:
                    parsed = json.loads(ptext)
                    if isinstance(parsed, dict) and "has_more" in parsed:
                        has_more = bool(parsed["has_more"])
                except (json.JSONDecodeError, TypeError):
                    pass
            if not has_more:
                break
            page += 1
    else:
        print(f"[driver] isError={result.get('isError')}", flush=True)
        print(text, flush=True)

    print(f"[driver] DRIVER_DONE rc={rc}", flush=True)
    return rc


if __name__ == "__main__":
    sys.exit(main())