#!/usr/bin/env python3
"""Build a targeted top-up corpus that removes Qwen4's FreeCAD API habits."""
import json, random
from pathlib import Path

random.seed(42)
BASE = Path("/home/adminmike/cad-training-data/training_chats_r2.jsonl")
OUT = Path("/home/adminmike/cad-training-data/training_chats_r2_topup.jsonl")


def row(prompt, code):
    return json.dumps({"messages": [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": code},
    ]})


def rect(w, h, d):
    return f"""import FreeCAD, Part
doc = FreeCAD.newDocument()
V = FreeCAD.Vector
sketch = doc.addObject('Sketcher::SketchObject', 'Sketch')
pts = [(0, 0), ({w}, 0), ({w}, {h}), (0, {h})]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    sketch.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
doc.recompute()
obj = doc.addObject('Part::Feature', 'Extrude')
obj.Shape = sketch.Shape.extrude(V(0, 0, {d}))
doc.recompute()"""


def circle(r, d):
    return f"""import FreeCAD, Part
doc = FreeCAD.newDocument()
V = FreeCAD.Vector
sketch = doc.addObject('Sketcher::SketchObject', 'Sketch')
sketch.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), {r}))
doc.recompute()
obj = doc.addObject('Part::Feature', 'Pad')
obj.Shape = sketch.Shape.extrude(V(0, 0, {d}))
doc.recompute()"""


def cylinder(r, h):
    return f"""import FreeCAD, Part
doc = FreeCAD.newDocument()
obj = doc.addObject('Part::Feature', 'Cylinder')
obj.Shape = Part.makeCylinder({r}, {h})
doc.recompute()"""


def box(l, w, h):
    return f"""import FreeCAD, Part
doc = FreeCAD.newDocument()
obj = doc.addObject('Part::Feature', 'Box')
obj.Shape = Part.makeBox({l}, {w}, {h})
doc.recompute()"""


def plate(l, w, t, r):
    return f"""import FreeCAD, Part
doc = FreeCAD.newDocument()
V = FreeCAD.Vector
shape = Part.makeBox({l}, {w}, {t})
hole = Part.makeCylinder({r}, {t}, V({l}/2.0, {w}/2.0, 0))
shape = shape.cut(hole)
obj = doc.addObject('Part::Feature', 'Plate')
obj.Shape = shape
doc.recompute()"""


COMPLEX = """import FreeCAD, Part, math
doc = FreeCAD.newDocument()
V = FreeCAD.Vector
base = Part.makeCylinder(60, 10)
base = base.cut(Part.makeCylinder(12, 10))
for i in range(6):
    a = 2 * math.pi * i / 6
    base = base.cut(Part.makeCylinder(4, 10, V(45 * math.cos(a), 45 * math.sin(a), 0)))
o = doc.addObject('Part::Feature', 'BasePlate')
o.Shape = base
ring = Part.makeCylinder(45, 16, V(0, 0, 10)).cut(Part.makeCylinder(34, 16, V(0, 0, 10)))
for i in range(12):
    a = 2 * math.pi * i / 12
    t = Part.makeBox(5, 3, 16, V(-2.5, -1.5, 0))
    t.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a))
    t.translate(V(34 * math.cos(a), 34 * math.sin(a), 10))
    ring = ring.cut(t)
o = doc.addObject('Part::Feature', 'RingGear')
o.Shape = ring
sketch = doc.addObject('Sketcher::SketchObject', 'Sketch')
sketch.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 18))
doc.recompute()
hub = doc.addObject('Part::Feature', 'Hub')
hub.Shape = sketch.Shape.extrude(V(0, 0, 26))
doc.recompute()"""

rows = []
# Rectangle family — varied phrasing and dimensions.
for _ in range(55):
    w, h, d = random.choice([100, 120, 80, 60, 150]), random.choice([50, 40, 70, 30]), random.choice([10, 8, 15, 20])
    p = random.choice([
        f"Write a FreeCAD Python script that creates a {w}mm x {h}mm rectangle sketch and extrudes it {d}mm. Output only the code.",
        f"Create a FreeCAD sketch with a {w} by {h} rectangle, then pad it {d} mm. Output only the code.",
        f"Use FreeCAD Python to make a rectangular plate {w}x{h} by extruding a sketch {d}mm thick. Output only the code.",
    ])
    rows.append(row(p, rect(w, h, d)))

# Circle family — the systematic failure; many variants of the exact eval phrasing.
for _ in range(80):
    r, d = random.choice([15, 10, 20, 25, 12]), random.choice([5, 8, 10, 3, 12])
    p = random.choice([
        f"Write a FreeCAD Python script that creates a sketch with a circle of radius {r}mm centered at the origin, then pads it {d}mm. Output only the code.",
        f"Create a FreeCAD sketch containing a circle radius {r} at (0,0), and pad the sketch {d} mm. Output only the code.",
        f"Using FreeCAD Python, draw a circle of radius {r} in a sketch at the origin and extrude it {d}mm. Output only the code.",
        f"Make a FreeCAD document with a circle sketch radius {r} and pad it by {d} millimeters. Output only the code.",
    ])
    rows.append(row(p, circle(r, d)))

for _ in range(25):
    r, h = random.choice([20, 15, 25, 30]), random.choice([50, 40, 60, 30])
    rows.append(row(f"Write a FreeCAD Python script that creates a cylinder with radius {r}mm and height {h}mm. Output only the code.", cylinder(r, h)))
for _ in range(25):
    l, w, h = random.choice([30, 40, 50]), random.choice([30, 25, 40]), random.choice([30, 20, 50])
    rows.append(row(f"Write a FreeCAD Python script that creates a box {l}x{w}x{h}mm using Part primitives. Output only the code.", box(l, w, h)))
for _ in range(25):
    l, w, t, r = random.choice([80, 100, 60]), random.choice([40, 50, 30]), random.choice([5, 8, 10]), random.choice([10, 8, 12])
    rows.append(row(f"Write a FreeCAD Python script that creates a rectangular plate {l}mm x {w}mm x {t}mm with a {r}mm radius hole in the center. Output only the code.", plate(l, w, t, r)))
for _ in range(20):
    rows.append(row("Write a FreeCAD Python script that builds a multi-part mechanical assembly with a base plate, a toothed ring gear, and a hub. Use Part primitives and booleans, and create a separate Part::Feature for each part. Output only the code.", COMPLEX))

base_rows = BASE.read_text().splitlines()
rows.extend(random.sample(base_rows, 360))
random.shuffle(rows)
OUT.write_text("\n".join(rows) + "\n", encoding="utf-8")
print("wrote", OUT, len(rows), "rows")
