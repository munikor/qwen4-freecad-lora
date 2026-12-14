# Third-party notices

This repository contains only the fine-tuning/evaluation scripts, server settings
and launcher helpers for the CAD LoRA trained on the 170 workstation. No model
weights, LoRA adapters or training datasets are redistributed here.

| Component | Role | License |
| --- | --- | --- |
| [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) | base model for the CAD LoRA trained on 170 | Apache-2.0 |
| `poros` / `Xenithium` | local training and serving toolchains, not vendored here | see their own licenses |
| [`VladPyatov/CADFS`](https://huggingface.co/datasets/VladPyatov/CADFS) | source of the translated FreeCAD examples in the `training/` corpora | CC-BY-4.0 |

The base model license is permissive Apache-2.0. The MIT license in `LICENSE`
applies only to the original code in this repository. The JSONL files under
`training/` are derived training data and remain CC-BY-4.0. Full source links,
author list, paper and citation are in [`training/PROVENANCE.md`](training/PROVENANCE.md).
