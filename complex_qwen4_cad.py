#!/usr/bin/env python3
"""Generate a very complex CAD assembly through 175 and execute it in FreeCAD via MCP."""
import subprocess, json

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
MODEL = "cad-qwen4"
BRIDGE = "/home/mikean501/.zcode/mcp/freecad/bridge.py"

SYSTEM = """You write FreeCAD Python scripts. Rules:
- Geometry classes live in Part, NOT Sketcher: Part.LineSegment(v1,v2), Part.Circle(center, normal, radius), Part.ArcOfCircle(circle, start, end) with start/end in radians 0..2*pi.
- Extrude a sketch: doc.recompute() first, then shape = sketch.Shape.extrude(FreeCAD.Vector(0,0,N)); make a Part::Feature and set its Shape. There is NO 'Part::Extrude' document object type.
- Booleans: Part.makeBox(l,w,h), Part.makeCylinder(r,h), Part.makeCone(r1,r2,h), a.fuse(b), a.cut(b), shape.makeFillet(radius, edges).
- Always: import FreeCAD, import Part; doc = FreeCAD.newDocument(); doc.recompute() at the end.
- Build many separate named Part::Feature objects so the assembly has distinct parts.
- Output only raw Python code. No markdown fences, no prose."""

PROMPT = """Write a FreeCAD Python script for a very complex mechanical assembly: a planetary gearbox reducer.
Requirements:
1. A circular base plate 220mm diameter, 12mm thick, with a 20mm radius center bore and 8 bolt holes of 6mm radius on a 90mm bolt circle.
2. A ring gear: outer radius 90mm, inner radius 72mm, 18mm tall, sitting on the base plate, with 24 rectangular internal teeth cut into the inner bore (use repeated box cuts in a loop).
3. A sun gear: outer radius 28mm, 18mm tall, centered, with 8 rectangular external teeth (use repeated boxes fused in a loop), and a 12mm radius center bore.
4. Three planet gears, each with outer radius 20mm, 18mm tall, 6 teeth each, placed at 55mm radius from the center at 120 degree spacing, each with an 8mm radius center bore.
5. A carrier plate 170mm diameter, 8mm thick, 30mm above the base plate, with three 10mm radius holes at the planet centers and a 14mm radius center hole.
6. An output shaft: 14mm radius, 70mm tall, rising from the carrier center, with a 4mm wide keyway slot cut near its top.
7. A cylindrical housing wall: outer radius 100mm, inner radius 92mm, 48mm tall, sitting on the base plate, with 8 cooling fins (thin radial boxes) fused around the outside and 8 bolt holes.
8. A top cover 210mm diameter, 10mm thick, at the top of the housing, with a 16mm center hole and 8 bolt holes matching the base.
Use Part primitives and boolean operations, loops for repeated features, and create a separate named Part::Feature for each logical part. Output only the code."""


def gen():
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": PROMPT}],
        "max_tokens": 6000, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "400", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    d = json.loads(p.stdout)
    code = d["choices"][0]["message"].get("content") or d["choices"][0]["message"].get("reasoning") or ""
    code = code.replace("```python", "").replace("```", "")
    print("finish:", d["choices"][0].get("finish_reason"), "len:", len(code))
    return code


def freecad(code):
    init = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "qwen4complex", "version": "1.0"}}})
    notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
    call = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": "execute_python", "arguments": {"code": code}}})
    p = subprocess.run(["python3", BRIDGE], input=init + "\n" + notif + "\n" + call + "\n",
                       capture_output=True, text=True, timeout=600)
    for line in p.stdout.split("\n"):
        if '"id":2' in line:
            r = json.loads(line)
            return r["result"]["content"][0]["text"] if "result" in r else json.dumps(r.get("error"))
    return "no response; stderr=" + p.stderr[:500]


code = gen()
print("=== GENERATED CODE ===")
print(code[:12000])
print("=== EXEC ===")
out = freecad(code)
print(out[:6000])
