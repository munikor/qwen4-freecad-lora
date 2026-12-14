#!/usr/bin/env python3
"""Audit the current FreeCAD document after a generated build."""
import subprocess, json

BRIDGE = "/home/mikean501/.zcode/mcp/freecad/bridge.py"
CODE = """
import FreeCAD
doc = FreeCAD.ActiveDocument
print("DOC", doc.Name, "OBJECTS", len(doc.Objects))
for o in doc.Objects:
    s = getattr(o, "Shape", None)
    if s is None:
        print(o.Name, "NO_SHAPE")
    else:
        print(o.Name, "valid=", s.isValid(), "solids=", len(s.Solids), "vol=", round(s.Volume, 1))
"""

init = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                              "clientInfo": {"name": "audit", "version": "1.0"}}})
notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
call = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                   "params": {"name": "execute_python", "arguments": {"code": CODE}}})
p = subprocess.run(["python3", BRIDGE], input=init + "\n" + notif + "\n" + call + "\n",
                   capture_output=True, text=True, timeout=300)
for line in p.stdout.split("\n"):
    if '"id":2' in line:
        r = json.loads(line)
        text = r["result"]["content"][0]["text"] if "result" in r else json.dumps(r.get("error"))
        try:
            obj = json.loads(text)
            if isinstance(obj, dict) and "page" in obj:
                text = "".join(pg.get("text", "") for pg in obj["page"])
        except Exception:
            pass
        print(text[:8000])
