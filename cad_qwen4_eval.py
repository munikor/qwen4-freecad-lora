#!/usr/bin/env python3
"""Qwen4 CAD bare exec-validity + decode-speed test through 175:8002."""
import subprocess, json, time
from pathlib import Path

OUT = Path("/home/mikean501/.zcode/workspace/draft-26628ba2-002f-47cf-a7cf-c92bb1bc6b88/eval-output")
OUT.mkdir(exist_ok=True)

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
MODEL = "cad-qwen4"
BRIDGE = "/home/mikean501/.zcode/mcp/freecad/bridge.py"

PROMPTS = [
    "Write a FreeCAD Python script that creates a 100mm x 50mm rectangle sketch and extrudes it 10mm. Output only the code.",
    "Write a FreeCAD Python script that creates a cylinder with radius 20mm and height 50mm. Output only the code.",
    "Write a FreeCAD Python script that creates a sketch with a circle of radius 15mm centered at the origin, then pads it 5mm. Output only the code.",
    "Write a FreeCAD Python script that creates a box 30x30x30mm using Part primitives. Output only the code.",
    "Write a FreeCAD Python script that creates a rectangular plate 80mm x 40mm x 5mm with a 10mm radius hole in the center. Output only the code.",
]


def gen(prompt):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1200, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "240", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    d = json.loads(p.stdout)
    ch = d["choices"][0]
    msg = ch["message"]
    code = msg.get("content") or msg.get("reasoning") or ""
    return code, d.get("usage", {}), ch.get("finish_reason")


def run_in_freecad(code):
    init = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "qwen4test", "version": "1.0"}}})
    notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
    call = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": "execute_python", "arguments": {"code": code}}})
    p = subprocess.run(["python3", BRIDGE], input=init + "\n" + notif + "\n" + call + "\n",
                       capture_output=True, text=True, timeout=120)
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
            bad = ("Traceback" in text) or ("Error" in text) or ("error" in text.lower()[:120])
            return (not bad), text
    return False, "no response"


def main():
    npass = 0
    speeds = []
    for i, prompt in enumerate(PROMPTS):
        t0 = time.time()
        code, usage, fin = gen(prompt)
        (OUT / f"prompt-{i}.py").write_text(code, encoding="utf-8")
        dt = time.time() - t0
        ct = usage.get("completion_tokens", 0)
        if ct and dt:
            speeds.append(ct / dt)
        ok, detail = run_in_freecad(code)
        npass += 1 if ok else 0
        err = ""
        if not ok:
            for ln in detail.replace("\\n", "\n").split("\n"):
                if "Error" in ln or "error" in ln:
                    err = ln.strip()[:160]
                    break
        print("[%d] %s | %.1f tok/s (incl TTFT) | finish=%s | %s" %
              (i, "PASS" if ok else "FAIL", (ct / dt if dt else 0), fin, err), flush=True)
    print("\n=== %d/%d bare executable ===" % (npass, len(PROMPTS)))
    if speeds:
        print("mean %.1f tok/s (includes TTFT)" % (sum(speeds) / len(speeds)))


if __name__ == "__main__":
    main()
