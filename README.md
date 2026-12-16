# FDA MAUDE classification benchmark: FDA device reports, a fine-tuned 4B model, Claude and open models

A benchmark for coding FDA MAUDE medical device adverse event reports, with Gridline's case study results. It holds the splits, gold labels, label lists, prompt, scorer, dated pre-registrations and every model's predictions, so any result can be rescored and any new model can be scored the same way.

Author: Akshit Pareek, Gridline.

The fine-tuned model (v2 LoRA adapter for Qwen3.5-4B) is on Hugging Face: https://huggingface.co/gridlinegpu/fda-maude-report-classifier-4b

Results, cost and methodology: https://gridlinegpu.com/benchmarks/fda-maude · Case study: https://gridlinegpu.com/blog/fda-device-reports

## The task

Each MAUDE report is a short redacted narrative. A model reads it and gives one label for each of four fields. A label is correct if it is on the label list and is one of the codes the reporter filed for that field (a report can carry several device or patient problem codes; any of them counts).

| field | choices | scored on |
|---|---|---|
| event type | malfunction, injury, death, other | every report |
| device problem | 61 codes | every report |
| patient problem | 41 codes | every report |
| medical specialty | 20 review panels | reports where openFDA gives one |

The label lists (`meta/labels.json`) come from the training reports only. Gold is the codes in the reports as filed; nothing was re-labelled.

## Test windows

| window | reports | received | used for |
|---|---|---|---|
| TEST-FRESH | 1,800 | Jul–Sep 2026, 600 a month | main comparison; after both Claude models' training cutoff |
| TEST-v2 | 1,200 | Oct–Nov 2026 | newest window; v1 vs retrained v2 |
| PROBE-OLD | 750 | Jan 2025–Mar 2026 | memorisation and ageing check |

No device type exceeds 5% of any set, and word-for-word duplicate narratives are removed.

## Results (accuracy, %)

TEST-FRESH (specialty on 1,393 reports):

| model | event type | device problem | patient problem | specialty |
|---|---|---|---|---|
| **qwen3.5-4b fine-tuned (v1), temperature 0** | **95.6** | **70.8** | **91.8** | **79.1** |
| Claude Opus 5.5, effort medium | 93.2 | 52.2 | 86.3 | 78.8 |
| Claude Sonnet 5.5, effort high | 89.0 | 42.7 | 86.4 | 76.1 |
| qwen3.8-27b, zero-shot | 76.9 | 46.2 | 85.4 | 54.6 |
| gpt-oss-120b, zero-shot | 78.1 | 39.2 | 80.8 | 49.3 |
| gemma4-26b-a4b-it, zero-shot | 69.1 | 44.2 | 87.3 | 30.2 |
| qwen3.5-4b base, zero-shot | 27.6 | 34.4 | 55.7 | 10.4 |

TEST-v2 (specialty on 894 reports):

| model | event type | device problem | patient problem | specialty |
|---|---|---|---|---|
| **qwen3.5-4b fine-tuned (v2, retrained), temperature 0** | **92.1** | **73.6** | **86.3** | **81.9** |
| qwen3.5-4b fine-tuned (v1), temperature 0 | 91.8 | 72.9 | 86.1 | 77.3 |
| Claude Opus 5.5, effort medium | 91.0 | 51.4 | 81.0 | 81.0 |
| Claude Sonnet 5.5, effort high | 86.9 | 47.3 | 81.3 | 77.6 |
| qwen3.8-27b, zero-shot | 74.8 | 45.8 | 80.7 | 57.2 |
| gpt-oss-120b, zero-shot | 71.8 | 37.2 | 76.3 | 50.3 |
| gemma4-26b-a4b-it, zero-shot | 57.8 | 42.7 | 82.1 | 35.4 |
| majority class | 58.6 | 33.8 | 61.3 | 18.6 |

Claude Opus 5.5 rejects temperature settings and Sonnet 5.5 accepts only the default, so Claude ran as served. Earlier runs at temperature 1.0 (our model) and effort low (Claude) are also included; see the pre-registrations and `t0/`.

## Score your own model

1. Fetch the narratives for a window with `code/pull_maude.py` and the ids in `meta/` or `v2/meta/` (the narratives are not redistributed here; openFDA serves them).
2. Write one JSON line per report: `{"complaint_id": "...", "event_type": "...", "device_problem": "...", "patient_problem": "...", "specialty": "..."}`, one label per field. Copy the shape from any file in `t0/preds/`.
3. Score it next to the published models:

```
python3 -I code/score2.py gold/test_fresh.jsonl meta/labels.json out.json yours=your_preds.jsonl ours_v1=t0/preds/v1t0-tf.jsonl opus=preds/e-tf-opus-med.jsonl
```

The scorer runs a paired bootstrap stratified by month (B = 10,000, seed 7) and reports differences with 95% intervals and McNemar p-values. A missing or off-list answer counts as wrong.

## Pre-registrations

Every step was written down and hashed before it ran. Later changes are dated, hashed amendments written before the runs they affected.

| file | what it fixed in advance |
|---|---|
| `preregistration-cs2-v1.md` + amendments | v1: splits, prompt, label lists, scorer, pass rules |
| `preregistration-cs2-v2.md` | v2: retrain on newer reports, 300-row gate, TEST-v2 window |
| `preregistration-cs2-v3.md` + amendments A1–A6 | 905-report re-gate, "promote unless worse"; temperature 0 (A2, A3); Claude at default effort (A4); open-model baselines (A5, A6) |

Each `.sha256` file holds the hash published when that file was frozen. The files are byte-for-byte the frozen versions, so they still name our internal process (who approved what, which test account ran a job). We left them unedited so the hashes verify.

## Layout

- `meta/`, `v2/meta/`, `v3/meta/`, `t0/calib100.ids`: report ids per split, with seeds and counts.
- `gold/`: complaint id, date received, product code and gold codes per report.
- `prompt/`: system prompt and output schema, shared by every model.
- `preds/`: v1 at temperature 1.0 (`ours-*`), base model (`base-*`), Claude at effort low (`tf-*`, `po-*`, `tv2-*`), Claude at default effort (`e-*`) and the 100-report effort calibration (`cal-*`).
- `t0/preds/`: the fine-tuned models at temperature 0. `open/preds/`: open models, zero-shot.
- `v2/`, `v3/`: the retrain, gate and re-gate. `results/`, `*/results/`, `open/*.json`: scorer outputs.
- `code/`: split building, request building, Claude batch runner, scorer and self-test, drift and memorisation analyses.

Local absolute paths in `code/` were rewritten mechanically to `./data/` and `./.env` (your own Anthropic API key). Nothing else in the code was changed.

## Not claimed

The fine-tuned model codes reports; it is not a medical or clinical model. Accuracy here is agreement with the filed codes, which carry their own noise. Published research on MAUDE uses other tasks and splits, so it is not compared here.

## Licences

- Code: MIT (`LICENSE`).
- Our label lists, splits, prompts, pre-registrations, qwen3.5-4b predictions and results: CC BY 4.0.
- Gold files: FDA data, public domain (CC0). Data provided by the U.S. Food and Drug Administration (open.fda.gov) through the openFDA device adverse-event API. This analysis is not endorsed by the FDA, and adverse event reports alone do not establish that a device caused an event.
- Claude and open-model predictions: included for checking and rescoring, not licensed by us; they fall under their providers' terms.

`DATA_LICENSE.md` lists exactly which files each licence covers.

Claude is a trademark of Anthropic, and this study is not endorsed by Anthropic. Claude's predictions were produced through Anthropic's Message Batches API in December 2026.
