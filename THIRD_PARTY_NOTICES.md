# Third-party notices

This repository contains only fine-tuning/evaluation scripts, server settings and
launcher helpers. No model weights, LoRA adapters or training datasets are
redistributed here.

Components used by the work in this repository:

| Component | Role | License |
| --- | --- | --- |
| [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) | base model for the CAD LoRA | Apache-2.0 |
| [`Asilarkness/Qwen4-35B-A3B-Blender-MCP-LoRA`](https://huggingface.co/Asilarkness/Qwen4-35B-A3B-Blender-MCP-LoRA) | Blender MCP LoRA folded into the serving model | Apache-2.0 |
| [`harness-hub/Qwen4-35B-A3B-hermes-adapted-xhigh-preview`](https://huggingface.co/harness-hub/Qwen4-35B-A3B-hermes-adapted-xhigh-preview) | Hermes agent LoRA folded into the serving model | Apache-2.0 |
| `poros` / `Xenithium` | local training and serving toolchains, not vendored here | see their own licenses |
| CADFS (VladPyatov) | dataset used as a training-data reference, translated locally, not redistributed | CC-BY-4.0 |

All three model/adapter licenses above are permissive Apache-2.0. The MIT
license in `LICENSE` applies only to the original code in this repository.
