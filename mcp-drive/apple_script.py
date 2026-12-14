# Executed inside the live FreeCAD GUI process via the MCP bridge.
# `App` and `Gui` are pre-bound by the bridge context; do not import them.
# No transactions are opened (the bridge wraps each call in one undo step).
import os
import Part

OUT_DIR = "/home/mikean501/.zcode/workspace/draft-26628ba2-002f-47cf-a7cf-c92bb1bc6b88/apple"
errors = []


def stage(name):
    print(f"[apple] stage: {name}", flush=True)


# ---------------------------------------------------------------- document
stage("document")
DOC_NAME = "Apple"
if DOC_NAME in App.listDocuments():
    doc = App.getDocument(DOC_NAME)
    for obj in list(doc.Objects):
        try:
            doc.removeObject(obj.Name)
        except Exception as exc:
            errors.append(f"removeObject({obj.Name}): {exc}")
else:
    doc = App.newDocument(DOC_NAME)

# ---------------------------------------------------------------- apple body
# Profile in the XZ plane, revolved 360 deg around Z: a smooth apple with a
# flat-ish bottom, widest around z=30, and a stem well dimpled at the top.
stage("body")
profile_pts = [
    (0.0, 0.0),    # bottom pole
    (14.0, 1.5),
    (25.0, 8.0),
    (32.0, 18.0),
    (35.0, 30.0),  # widest
    (34.5, 40.0),
    (31.0, 49.0),
    (24.0, 56.0),
    (16.0, 61.0),
    (9.0, 64.0),
    (4.0, 65.2),   # top rim
    (0.0, 63.5),   # stem well (center dip)
]
vec_pts = [App.Vector(r, 0.0, z) for (r, z) in profile_pts]
bs = Part.BSplineCurve()
bs.interpolate(vec_pts)
axis_edge = Part.LineSegment(App.Vector(0.0, 0.0, 63.5), App.Vector(0.0, 0.0, 0.0)).toShape()
profile_face = Part.Face(Part.Wire([bs.toShape(), axis_edge]))
body = profile_face.revolve(App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 0.0, 1.0), 360.0)
body = body.removeSplitter()

obj_body = doc.addObject("Part::Feature", "AppleBody")
obj_body.Shape = body
print(f"[apple] body: valid={body.isValid()} volume={body.Volume:.0f} mm^3", flush=True)

# ---------------------------------------------------------------- stem
stage("stem")
stem_bottom = Part.Wire([Part.Circle(App.Vector(0.0, 0.0, 61.5), App.Vector(0.0, 0.0, 1.0), 2.4).toShape()])
stem_top = Part.Wire([Part.Circle(App.Vector(2.2, 0.0, 76.0), App.Vector(0.0, 0.0, 1.0), 1.3).toShape()])
stem = Part.makeLoft([stem_bottom, stem_top], True, False)

obj_stem = doc.addObject("Part::Feature", "Stem")
obj_stem.Shape = stem
print(f"[apple] stem: valid={stem.isValid()}", flush=True)

# ---------------------------------------------------------------- leaf
stage("leaf")
leaf_pts = [
    (0.0, 0.0),
    (6.0, 2.8),
    (13.0, 3.2),
    (20.0, 0.0),   # tip
    (13.0, -3.2),
    (6.0, -2.8),
]
lbs = Part.BSplineCurve()
lbs.interpolate([App.Vector(x, y, 0.0) for (x, y) in leaf_pts], PeriodicFlag=True)
leaf_face = Part.Face(Part.Wire([lbs.toShape()]))
leaf = leaf_face.extrude(App.Vector(0.0, 0.0, 0.7))
leaf.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 1.0, 0.0), -32.0)
leaf.translate(App.Vector(1.4, 0.3, 71.0))

obj_leaf = doc.addObject("Part::Feature", "Leaf")
obj_leaf.Shape = leaf
print(f"[apple] leaf: valid={leaf.isValid()}", flush=True)

doc.recompute()

# ---------------------------------------------------------------- colors
stage("colors")
objs = [obj_body, obj_stem, obj_leaf]


def paint(obj, color):
    vo = obj.ViewObject
    if vo is not None:
        vo.ShapeColor = color
    else:
        errors.append(f"no ViewObject for {obj.Name}")


paint(obj_body, (0.80, 0.10, 0.08))   # apple red
paint(obj_stem, (0.42, 0.27, 0.12))   # stem brown
paint(obj_leaf, (0.20, 0.55, 0.16))   # leaf green

# ---------------------------------------------------------------- save + export
stage("save")
os.makedirs(OUT_DIR, exist_ok=True)
fcstd_path = os.path.join(OUT_DIR, "apple.FCStd")
doc.saveAs(fcstd_path)
print(f"[apple] saved {fcstd_path} ({os.path.getsize(fcstd_path)} bytes)", flush=True)

stage("export-mesh")
glb_path = os.path.join(OUT_DIR, "apple.glb")
glb_ok = False
try:
    import ImportGui
    ImportGui.export(objs, glb_path)
    glb_ok = os.path.exists(glb_path) and os.path.getsize(glb_path) > 0
except Exception as exc:
    errors.append(f"ImportGui GLB export: {exc}")
if not glb_ok:
    try:
        import Import
        Import.export(objs, glb_path)
        glb_ok = os.path.exists(glb_path) and os.path.getsize(glb_path) > 0
    except Exception as exc:
        errors.append(f"Import GLB export: {exc}")
print(f"[apple] GLB: {'ok ' + str(os.path.getsize(glb_path)) + ' bytes' if glb_ok else 'FAILED'}", flush=True)

stl_path = os.path.join(OUT_DIR, "apple.stl")
try:
    import MeshPart
    mesh = MeshPart.meshFromShape(Shape=body, LinearDeflection=0.25, AngularDeflection=0.35, Relative=False)
    mesh.write(stl_path)
    print(f"[apple] STL ok ({os.path.getsize(stl_path)} bytes)", flush=True)
except Exception as exc:
    errors.append(f"STL export: {exc}")

# ---------------------------------------------------------------- render
stage("render")
png_path = os.path.join(OUT_DIR, "apple_render.png")
try:
    view = Gui.ActiveDocument.ActiveView
    view.viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")
    view.saveImage(png_path, 1400, 1000, "White")
    print(f"[apple] render ok ({os.path.getsize(png_path)} bytes)", flush=True)
except Exception as exc:
    errors.append(f"render: {exc}")

# ---------------------------------------------------------------- summary
stage("done")
if errors:
    print("[apple] ERRORS:", flush=True)
    for err in errors:
        print(f"[apple]   - {err}", flush=True)
else:
    print("[apple] all stages completed without errors", flush=True)