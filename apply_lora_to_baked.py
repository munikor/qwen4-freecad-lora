#!/usr/bin/env python3
"""Fold a PEFT LoRA into the BF16 trunk tensors of a Xenithium baked model, in place.

Only attention/trunk tensors are touched; quantized experts are left alone.
"""
import json
import os
import struct
import sys

sys.path.append("/home/mikean501/lora-merge-libs")
import numpy as np
import ml_dtypes

DTYPES = {"BF16": ml_dtypes.bfloat16, "F16": np.float16, "F32": np.float32}


def header(path):
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return json.loads(f.read(n)), 8 + n


def tensor(path, h, base, key):
    meta = h[key]
    start, end = meta["data_offsets"]
    with open(path, "rb") as f:
        f.seek(base + start)
        raw = f.read(end - start)
    return np.frombuffer(bytearray(raw), dtype=DTYPES[meta["dtype"]]).reshape(meta["shape"]), meta


def main():
    model_dir, adapter_dir = sys.argv[1], sys.argv[2]
    ap = os.path.join(adapter_dir, "adapter_model.safetensors")
    cfg = json.load(open(os.path.join(adapter_dir, "adapter_config.json")))
    scale = cfg["lora_alpha"] / cfg["r"]
    ah, abase = header(ap)

    pairs = {}
    for key in ah:
        if not key.endswith(".lora_A.weight"):
            continue
        module = key[len("base_model.model."):-len(".lora_A.weight")]
        bkey = key[:-len(".lora_A.weight")] + ".lora_B.weight"
        a, _ = tensor(ap, ah, abase, key)
        b, _ = tensor(ap, ah, abase, bkey)
        pairs[module] = (a.astype(np.float32), b.astype(np.float32))
    print("adapter pairs:", len(pairs), "scale:", scale)

    applied = 0
    for name in sorted(os.listdir(model_dir)):
        if not name.endswith(".safetensors"):
            continue
        path = os.path.join(model_dir, name)
        h, base = header(path)
        targets = [k for k in h if k != "__metadata__" and k.endswith(".weight")
                   and k[:-len(".weight")] in pairs]
        if not targets:
            continue
        patches = {}
        for key in targets:
            module = key[:-len(".weight")]
            w, meta = tensor(path, h, base, key)
            a, b = pairs[module]
            delta = (b @ a) * scale
            if delta.shape != w.shape:
                raise RuntimeError(f"shape mismatch {key}: {delta.shape} vs {w.shape}")
            new = (w.astype(np.float32) + delta).astype(DTYPES[meta["dtype"]])
            patches[base + meta["data_offsets"][0]] = new.tobytes()
        with open(path, "r+b") as f:
            for offset, data in patches.items():
                f.seek(offset)
                f.write(data)
        applied += len(targets)
        print("patched", name, len(targets))

    print("total tensors patched:", applied)
    if applied != len(pairs):
        raise RuntimeError(f"expected {len(pairs)} tensors, patched {applied}")


if __name__ == "__main__":
    main()
