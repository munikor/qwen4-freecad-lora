#!/usr/bin/env python3
"""One-shot test: complex part generation from the served cad-lora-27b, then execute in FreeCAD via MCP."""
import subprocess, json

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
BRIDGE = "/home/mikean501/.zcode/mcp/freecad/bridge.py"

SYSTEM = """You write FreeCAD Python scripts. Rules:
- Geometry classes live in Part, NOT Sketcher: Part.LineSegment(v1,v2), Part.Circle(center, normal, radius), Part.ArcOfCircle(circle, start, end).
- Sketch geometry: sketch.addGeometry(Part.LineSegment(...)).
- Extrude a sketch: first doc.recompute() so the sketch has a shape, then shape = doc.addObject('Part::Feature','Extrude'); shape.Shape = sketch.Shape.extrude(FreeCAD.Vector(0,0,N)). There is NO 'Part::Extrude' document object type.
- Boolean ops: Part.makeBox(l,w,h), Part.makeCylinder(r,h), a.fuse(b), a.cut(b).
- Always: import FreeCAD, import Part; doc = FreeCAD.newDocument(); doc.recompute() before extruding and at the end.
- Prefer Part primitives + fuse/cut over complex sketches for multi-feature parts.
Output only the code."""

PROMPT = """Write a FreeCAD Python script that builds a complex part: a mounting flange consisting of
- a circular base plate 120mm diameter, 8mm thick
- a central cylindrical hub 40mm outer radius, 40mm tall on top of the plate
- a through-hole 20mm radius down the center of hub and plate
- 4 bolt holes of 5mm radius, evenly spaced at 50mm radius from the center, through the plate
Use Part primitives and boolean operations. Output only the code."""


def main():
    body = json.dumps({
        "model": "cad-lora-27b",
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": PROMPT}],
        "max_tokens": 2500, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "300", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    d = json.loads(p.stdout)
    code = d["choices"][0]["message"]["content"]
    print("finish:", d["choices"][0]["finish_reason"], "| len:", len(code))
    print("=== GENERATED CODE ===")
    print(code)

    init = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "test", "version": "1.0"}}})
    notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
    call = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": "execute_python", "arguments": {"code": code}}})
    p2 = subprocess.run(["python3", BRIDGE], input=init + "\n" + notif + "\n" + call + "\n",
                        capture_output=True, text=True, timeout=120)
    out = None
    for line in p2.stdout.split("\n"):
        if '"id":2' in line:
            out = json.loads(line)["result"]["content"][0]["text"]
            break
    if out is None:
        print("NO MCP RESPONSE; stderr:", p2.stderr[:400])
        return
    failed = ("Traceback" in out) or ("Error" in out)
    print("=== EXEC:", "FAIL" if failed else "PASS", "===")
    print(out[:1500])


if __name__ == "__main__":
    main()
