#!/usr/bin/env python3
"""Dump raw Qwen4 CAD responses for the failing prompts."""
import subprocess, json

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
PROMPTS = [
    "Write a FreeCAD Python script that creates a 100mm x 50mm rectangle sketch and extrudes it 10mm. Output only the code.",
    "Write a FreeCAD Python script that creates a sketch with a circle of radius 15mm centered at the origin, then pads it 5mm. Output only the code.",
    "Write a FreeCAD Python script that creates a box 30x30x30mm using Part primitives. Output only the code.",
]

for i, prompt in enumerate(PROMPTS):
    body = json.dumps({
        "model": "cad-qwen4",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1200, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "240", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    d = json.loads(p.stdout)
    m = d["choices"][0]["message"]
    print("=== PROMPT", i, "===")
    print("CONTENT:", repr(m.get("content"))[:2500])
    print("REASONING:", repr(m.get("reasoning"))[:1200])
    print()
