#!/usr/bin/env python3
"""Measure decode speed on a fixed long generation for drafter on/off comparison."""
import subprocess, json, time

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
PROMPT = ("Write a detailed FreeCAD Python script that builds a parametric gearbox housing: "
          "a base plate with four bolt holes, a cylindrical bore, eight cooling fins, and a cover "
          "with a gasket groove. Use Part primitives and booleans. Explain each step in comments. "
          "Output only the code.")

for i in range(3):
    body = json.dumps({
        "model": "cad-qwen4",
        "messages": [{"role": "user", "content": PROMPT}],
        "max_tokens": 900, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    t0 = time.time()
    p = subprocess.run(["curl", "-s", "-m", "180", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    dt = time.time() - t0
    d = json.loads(p.stdout)
    ct = d.get("usage", {}).get("completion_tokens", 0)
    print("run %d: %.1f tok/s (incl TTFT), %d tokens, finish=%s" %
          (i, ct / dt if dt else 0, ct, d["choices"][0].get("finish_reason")), flush=True)
