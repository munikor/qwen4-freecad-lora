#!/usr/bin/env python3
"""Build the Xenithium bake calibration mix from the CAD training corpus."""
import json
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq

CORPUS = Path("/home/adminmike/cad-training-data/training_chats_r2.jsonl")
ROOT = Path("/home/adminmike/ai/datasets")
N = 320


def load_chats():
    rows = [json.loads(x) for x in CORPUS.read_text().splitlines() if x.strip()]
    out = []
    for row in rows:
        msgs = []
        for m in row.get("messages", []):
            role = m.get("role", "")
            content = m.get("content", "")
            if isinstance(content, list):
                content = " ".join(str(p.get("text", "")) for p in content if isinstance(p, dict))
            content = str(content).strip()
            if role in ("user", "assistant", "system") and content:
                msgs.append((role, content[:6000]))
        if msgs:
            out.append(msgs)
    while len(out) < N:
        out.extend(out[: N - len(out)])
    return out[:N]


def make_parquet(path, field_name):
    struct = pa.struct([pa.field("content", pa.string()), pa.field("role", pa.string())])
    list_type = pa.list_(pa.field(field_name, struct))
    data = [[{"content": c, "role": r} for r, c in ch] for ch in chats]
    table = pa.table({"messages": pa.array(data, type=list_type)})
    pq.write_table(table, path)
    print(path, [f for f in pq.ParquetFile(path).schema.names if "messages" in f])


chats = load_chats()
print("chats:", len(chats))

(ROOT / "pile-10k/data").mkdir(parents=True, exist_ok=True)
texts = ["\n".join(c for _, c in ch) for ch in chats]
long_texts = ["\n\n".join(texts[(i * 7 + j) % len(texts)] for j in range(12)) for i in range(200)]
pq.write_table(pa.table({"text": pa.array(long_texts, type=pa.string())}), ROOT / "pile-10k/data/calib.parquet")
print("pile:", pq.ParquetFile(ROOT / "pile-10k/data/calib.parquet").schema.names)

(ROOT / "ultrachat_200k/data").mkdir(parents=True, exist_ok=True)
make_parquet(ROOT / "ultrachat_200k/data/train_sft_0.parquet", "item")

(ROOT / "Mixture-of-Thoughts/all").mkdir(parents=True, exist_ok=True)
make_parquet(ROOT / "Mixture-of-Thoughts/all/mot.parquet", "element")

hermes = []
for ch in chats:
    conv = []
    for role, content in ch:
        from_ = "human" if role == "user" else "gpt"
        conv.append({"from": from_, "value": content})
    hermes.append({"conversations": conv})
hf = ROOT / "hermes-function-calling-v1"
hf.mkdir(parents=True, exist_ok=True)
(hf / "func-calling.json").write_text(json.dumps(hermes), encoding="utf-8")
(hf / "glaive-function-calling-5k.json").write_text(json.dumps(hermes), encoding="utf-8")
(hf / "json-mode-agentic.json").write_text(json.dumps(hermes), encoding="utf-8")

fb = ROOT / "Fable-5.1-Max-Reasoning-Filtered-10000x/10k"
fb.mkdir(parents=True, exist_ok=True)
lines = [json.dumps({"messages": [{"role": r, "content": c} for r, c in ch]}) for ch in chats]
(fb / "train.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("wrote", ROOT)
