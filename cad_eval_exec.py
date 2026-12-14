#!/usr/bin/env python3
"""Exec-validity eval for the served cad-lora-27b: generate code, run it in FreeCAD via MCP."""
import subprocess, json, sys, tempfile, os

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
BRIDGE = "/home/mikean501/.zcode/mcp/freecad/bridge.py"
OUT_PATH = os.path.join(tempfile.gettempdir(), "cad-validity-eval.json")

PROMPTS = [
    "Write a FreeCAD Python script that creates a 100mm x 50mm rectangle sketch and extrudes it 10mm. Output only the code.",
    "Write a FreeCAD Python script that creates a cylinder with radius 20mm and height 50mm. Output only the code.",
    "Write a FreeCAD Python script that creates a sketch with a circle of radius 15mm centered at the origin, then pads it 5mm. Output only the code.",
    "Write a FreeCAD Python script that creates a box 30x30x30mm using Part primitives. Output only the code.",
    "Write a FreeCAD Python script that creates a rectangular plate 80mm x 40mm x 5mm with a 10mm radius hole in the center. Output only the code.",
]

def gen(prompt):
    body = json.dumps({
        "model": "cad-lora-27b",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 900, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "180", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    try:
        d = json.loads(p.stdout)
        return d["choices"][0]["message"]["content"], d["choices"][0].get("finish_reason")
    except Exception:
        return None, "curl/parse-fail: " + p.stdout[:200] + p.stderr[:200]

def run_in_freecad(code):
    init_msg = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                           "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                      "clientInfo": {"name": "test", "version": "1.0"}}})
    notif = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
    call = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": "execute_python", "arguments": {"code": code}}})
    p = subprocess.run(["python3", BRIDGE], input=init_msg + "\n" + notif + "\n" + call + "\n",
                       capture_output=True, text=True, timeout=90)
    for line in p.stdout.split("\n"):
        if '"id":2' in line or '"id": 2' in line:
            try:
                r = json.loads(line)
                text = r["result"]["content"][0]["text"]
                has_err = ("Traceback" in text) or ("Error" in text)
                return (not has_err), text
            except Exception:
                continue
    return False, "no response"

def main():
    results = []
    for i, prompt in enumerate(PROMPTS):
        code, fin = gen(prompt)
        if not code:
            results.append({"i": i, "ok": False, "err": fin})
            print(f"[{i}] FAIL (gen) {fin}", flush=True)
            continue
        ok, detail = run_in_freecad(code)
        err = ""
        if not ok and "stderr" in detail:
            for ln in detail.split("\\n"):
                if "Error" in ln or "error" in ln:
                    err = ln.strip()[:200]
                    break
        results.append({"i": i, "ok": ok, "finish": fin, "err": err, "code_len": len(code)})
        print(f"[{i}] {'PASS' if ok else 'FAIL'} finish={fin} {err}", flush=True)
    fd, tmp = tempfile.mkstemp(dir=tempfile.gettempdir(), prefix="cad-eval-")
    with os.fdopen(fd, "w") as f:
        json.dump(results, f, indent=1)
    os.replace(tmp, OUT_PATH)
    npass = sum(1 for r in results if r.get("ok"))
    print(f"\n=== {npass}/{len(results)} executable ===")

if __name__ == "__main__":
    main()
