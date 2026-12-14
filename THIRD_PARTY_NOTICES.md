# Third-party notices

This repository contains only the fine-tuning/evaluation scripts, server settings
and launcher helpers for the CAD LoRA trained on the 170 workstation. No model
weights, LoRA adapters or training datasets are redistributed here.

| Component | Role | License |
| --- | --- | --- |
| [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) | base model for the CAD LoRA trained on 170 | Apache-2.0 |
| `poros` / `Xenithium` | local training and serving toolchains, not vendored here | see their own licenses |
| CADFS (VladPyatov) | dataset used as a training-data reference, translated locally, not redistributed | CC-BY-4.0 |

The base model license is permissive Apache-2.0. The MIT license in `LICENSE`
applies only to the original code in this repository.
