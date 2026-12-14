# qwen4-freecad-lora

A LoRA fine-tune of **Qwen/Qwen4-35B-A3B** that turns the model into a FreeCAD
code drafter for the **FreeCAD MCP `execute_python`** tool. Training and export
were done on the 170 workstation with `poros`.

## What the adaptation does

- The base model is `Qwen/Qwen4-35B-A3B` (Apache-2.0). Poros fine-tunes the text
  stack only; the vision tower and the DFlash2 draft head are not trained.
- Round 1: 250 steps, rank 16, alpha 32. Held-out loss 0.1192.
- Round 2: a 180-step top-up from the round-1 adapter at lr 1e-4, with a corpus
  that heavily targets the exact FreeCAD API mistakes seen in round 1. Held-out
  loss 0.0450 (base 0.1420). See `make_topup.py`.
- The corpora are included in `training/`: `training_chats_r2.jsonl` (the main
  CADFS-derived corpus) and `training_chats_r2_topup.jsonl` (the targeted API
  top-up). They are CC-BY-4.0, not MIT. Source, authors, paper and citation are
  in `training/PROVENANCE.md`.
- The exported adapter is merged into BF16 and baked to Xenithium's native W4A8
  format (int8 PLE, BF16 trunk) for serving on two Intel Arc Pro B70 cards, TP2.
  The DFlash2 drafter is served alongside it.
- Generated code is executed in FreeCAD through the MCP bridge at
  `/home/mikean501/.zcode/mcp/freecad/bridge.py` using `execute_python`.

The model is meant to emit **raw FreeCAD Python** that builds documents in an
existing FreeCAD session. It is a code drafter, not an engineering expert: it
produces valid FreeCAD API calls and sensible part decomposition, but it does not
substitute for mechanical-design judgment.

## FreeCAD rules the fine-tune enforces

1. Geometry classes live in `Part`, not `Sketcher`:
   `Part.LineSegment(v1, v2)`, `Part.Circle(center, normal, radius)`,
   `Part.ArcOfCircle(circle, start, end)` with start/end in radians `0..2*pi`.
2. To extrude a sketch: `doc.recompute()` first, then
   `shape = sketch.Shape.extrude(FreeCAD.Vector(0, 0, N))`; create a
   `Part::Feature` and assign its `Shape`. There is **no** `Part::Extrude`
   document object type.
3. Booleans and primitives: `Part.makeBox(l, w, h)`, `Part.makeCylinder(r, h)`,
   `Part.makeCone(r1, r2, h)`, `a.fuse(b)`, `a.cut(b)`,
   `shape.makeFillet(radius, edges)`.
4. Always `import FreeCAD, import Part`, `doc = FreeCAD.newDocument()`, and a
   final `doc.recompute()`.
5. Create a separate named `Part::Feature` for each logical part.
6. Output only raw Python — no markdown fences, no prose.

## Prompt to the CAD model

System prompt (use this when the client supports a system role):

```text
You write FreeCAD Python scripts for the FreeCAD MCP execute_python tool.
Rules:
- Geometry classes live in Part, NOT Sketcher: Part.LineSegment(v1,v2), Part.Circle(center, normal, radius), Part.ArcOfCircle(circle, start, end) with start/end in radians 0..2*pi.
- Extrude a sketch: doc.recompute() first, then shape = sketch.Shape.extrude(FreeCAD.Vector(0,0,N)); make a Part::Feature and set its Shape. There is NO 'Part::Extrude' document object type.
- Booleans: Part.makeBox(l,w,h), Part.makeCylinder(r,h), Part.makeCone(r1,r2,h), a.fuse(b), a.cut(b), shape.makeFillet(radius, edges).
- Always: import FreeCAD, import Part; doc = FreeCAD.newDocument(); doc.recompute() at the end.
- Build many separate named Part::Feature objects so the assembly has distinct parts.
- Output only raw Python code. No markdown fences, no prose.
```

Simple part prompt (bare prompts like this are what the top-up round trained on):

```text
Write a FreeCAD Python script that creates a sketch with a circle of radius 15mm centered at the origin, then pads it 5mm. Output only the code.
```

Complex assembly prompt template:

```text
Write a FreeCAD Python script for a <describe the assembly>.
Requirements:
1. <part 1: dimensions, features, booleans>
2. <part 2: dimensions, features, placement>
3. <part N ...>
Use Part primitives and boolean operations, loops for repeated features, and create a separate named Part::Feature for each logical part. Output only the code.
```

A full, proven example is in `complex_qwen4_cad.py`: a planetary gearbox reducer
with base plate, ring gear, sun gear, three planet gears, carrier plate, output
shaft, finned housing and top cover.

## Model weights on Hugging Face

The validated **CAD-only r2** bake is published at
[`muni501/qwen4-freecad-cad-r2-baked`](https://huggingface.co/muni501/qwen4-freecad-cad-r2-baked).
It is the exact Xenithium W4A8 / int8 PLE `qwen4_exp` model (57 GB, TP2 on two
Intel Arc Pro B70 cards, DFlash2 drafter) that produced the 5/5 bare-prompt and
10-solid planetary-gearbox results below. Its Hugging Face model card documents
the format, serving settings, FreeCAD system prompt and training attribution.
The experimental combined Blender+Hermes bake is not published.

## Serving and evaluation

- Endpoint: `http://192.168.1.175:8002/v1/chat/completions`, model name `cad-qwen4`.
- `cad_qwen4_eval.py` runs five bare prompts through the endpoint and executes
  each generated script in FreeCAD via the MCP bridge.
- `complex_qwen4_cad.py` generates and executes the full planetary gearbox test.
- `freecad_audit.py` inspects the resulting document for valid solids.

## License

MIT for the code in this repository; see `LICENSE` and `THIRD_PARTY_NOTICES.md`.
