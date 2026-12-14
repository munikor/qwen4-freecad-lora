#!/usr/bin/env python3
"""Round-2 bare-model exec-validity + decode-speed test (no system prompt)."""
import subprocess, json, time

ENDPOINT = "http://192.168.1.175:8002/v1/chat/completions"
MODEL = "cad-lora-r2"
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
        "max_tokens": 900, "temperature": 0.2,
        "chat_template_kwargs": {"enable_thinking": False},
    })
    p = subprocess.run(["curl", "-s", "-m", "180", ENDPOINT, "-H", "Content-Type: application/json", "-d", body],
                       capture_output=True, text=True)
    d = json.loads(p.stdout)
    return d["choices"][0]["message"]["content"], d.get("usage", {}), d["choices"][0].get("finish_reason")


def run_in_freecad(code):
    init = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "r2test", "version": "1.0"}}})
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
    speed_samples = []
    for i, prompt in enumerate(PROMPTS):
        t0 = time.time()
        code, usage, fin = gen(prompt)
        dt = time.time() - t0
        ct = usage.get("completion_tokens", 0)
        if ct and dt:
            speed_samples.append(ct / dt)
        ok, detail = run_in_freecad(code)
        npass += 1 if ok else 0
        err = ""
        if not ok:
            for ln in detail.replace("\\n", "\n").split("\n"):
                if "Error" in ln or "error" in ln:
                    err = ln.strip()[:140]
                    break
        print("[%d] %s | %.1f tok/s (incl TTFT) | finish=%s | %s" %
              (i, "PASS" if ok else "FAIL", (ct / dt if dt else 0), fin, err), flush=True)
    print("\n=== %d/%d bare executable ===" % (npass, len(PROMPTS)))
    if speed_samples:
        print("mean %.1f tok/s (includes TTFT; code prompts)" %
              (sum(speed_samples) / len(speed_samples)))


if __name__ == "__main__":
    main()
