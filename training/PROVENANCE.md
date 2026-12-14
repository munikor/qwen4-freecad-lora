# Training-data provenance

The files in this directory are derived data, not original third-party datasets
redistributed unchanged. Their source and license are recorded here so attribution
is explicit.

## Source dataset

- Dataset: **CADFS: A Big CAD Program Dataset and Framework for Computer-Aided
  Design with Large Language Models**
- HF dataset: https://huggingface.co/datasets/VladPyatov/CADFS
- Project page: https://voyleg.github.io/cadfs/
- Paper: https://arxiv.org/abs/2605.01925
- Code: https://github.com/VladPyatov/CADFS
- Authors: Vladislav Pyatov, Gleb Bobrovskikh, Saveliy Galochkin, Nikita
  Boldyrev, Oleg Voynov, Alexander Filippov, Gonzalo Ferrer, Peter Wonka,
  Evgeny Burnaev (CVPR 2026, pp. 10176-10186).
- License: **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/legalcode).
  The dataset card states: "It may be used for any purpose, including commercial,
  with attribution."
- The paper (arXiv:2605.01925) and project page add no further dataset
  restrictions. The `cadfs/` tree has no separate LICENSE file, so the
  dataset-level CC BY 4.0 governs the data. The CADFS framework code repository
  is MIT (https://github.com/VladPyatov/CADFS), but no CADFS code is included here.

Recommended citation:

```bibtex
@InProceedings{pyatov2026cadfs,
    author    = {Pyatov, Vladislav and Bobrovskikh, Gleb and Galochkin, Saveliy and Boldyrev, Nikita and Voynov, Oleg and Filippov, Alexander and Ferrer, Gonzalo and Wonka, Peter and Burnaev, Evgeny},
    title     = {CADFS: A Big CAD Program Dataset and Framework for Computer-Aided Design with Large Language Models},
    booktitle = {Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)},
    month     = {June},
    year      = {2026},
    pages     = {10176-10186}
}
```

## How these files were produced

CC BY 4.0 requires attribution and an indication of changes. These JSONL files
are adaptations of CADFS, not verbatim copies. Changes made: FeatureScript
programs were translated into FreeCAD Python; locally authored FreeCAD API
templates and synthetic top-up prompts were added.

- `training_chats_r2.jsonl` — the main training corpus. Its CAD examples were
  produced by translating FeatureScript programs from CADFS into FreeCAD Python
  with our own translator, `fs2freecad_translator.py`, which lives on the 174
  workstation at `/home/mikean501/cadfs-dataset/fs2freecad_translator.py` and is
  not shipped in this repository.
  CADFS contains Onshape FeatureScript, not FreeCAD code; the translation step is
  our conversion of that CC-BY-4.0 source. Some rows are locally authored
  FreeCAD API templates built from the public FreeCAD Python API.
- `training_chats_r2_topup.jsonl` — the targeted top-up corpus. It was generated
  locally by `make_topup.py` (repository root) from the main corpus plus
  synthetic prompts that enforce the FreeCAD API rules used in this project.
  No additional third-party dataset was added in this step.

The MIT license in the repository root applies only to original code. The CADFS-
derived data in these JSONL files remains **CC BY 4.0** and requires the
attribution above. No weights or adapters are included in this repository.
