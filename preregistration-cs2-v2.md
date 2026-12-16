# Pre-registration: case study 2, v2 (retrain on recent data)

Status: FROZEN 2026-12-13, with split hashes, before any paid call of v2. Plans approved by t8h under R3 on 12-13. Brief: briefs/case-study-continual.md (Akshit first-hand, relayed by t8h). v1 (preregistration-cs2-v1.md, fb4bf1f4…, + A1) and its report stay unchanged.

## 1. Question
v1 (qwen3.5-4b fine-tuned on 2025-01..2026-05 reports) lost ground on specialty on fresh data (82.1 on older reports, 74.2 on 2026-07..09). Does retraining the same recipe with the newest available reports added, the way a customer's improve loop would, fix that on a window received after all training data? And where does Claude stand on that same window?

## 2. Data (checked 2026-12-13, $0)
- openFDA device/event, last_updated 2026-12-09, has reports received through 2026-11-30: 2026-10 218,288 and 2026-11 181,170 (v1 filter: initial submissions with an event narrative). Weekly counts show no tail drop at the end of November (the dips are the Veterans Day and Thanksgiving weeks). `v2/openfda-newer.json`.
- Same licence and conditions as v1 (CC0; FDA attribution; no endorsement; no manufacturer named; (b)(6) redactions kept).
- New pull (done, $0): 60 pages of 50 each for 2026-10 (3,000 rows) and 2026-11 (2,985), seed 20261213, same code (`code/pull_maude.py`), into `case-study-data/cs2-v2/`; 5,156 unique reports. raw_2026-10.jsonl sha256 6c71908f…, raw_2026-11.jsonl 22331c74….

## 3. Splits (code `code/make_splits_v2.py`, seed 20261219)
- **RECENT (added training rows):** up to 5,000 rows from the v1 raw snapshot months 2026-06..09 that are in no v1 split (v1 TRAIN, DEV, TEST-FRESH, PROBE-OLD). They pass the same filters as v1: 40-4,000 characters, a 5% per-product-code cap, exact-duplicate removal (normalised hash). These months are the newest data a customer would have before 2026-10. **Built: 2,691 rows** (2026-06 57, 07 902, 08 750, 09 982). The 6,882 unused snapshot rows lose the rest to the cap (250 per product code; QBJ, FPA and DZE hit it) and to duplicate templates. The study takes all 2,691 rather than pulling more with a new seed, which would change v1's code.
- **TRAIN-v2:** v1 TRAIN-10K (unchanged rows and targets) + RECENT = **12,691 rows**, same chat format and `pick()` target rule as v1 (`train_chat_v2.jsonl`, sha256 e51d8623…, file-30953b45…).
- **DEV-v2 (promotion gate):** 300 rows from 2026-10.
- **TEST-v2 (headline, new fresh window):** 1,200 rows, 600 from 2026-10 (disjoint from DEV-v2) and 600 from 2026-11. Every row was received after every training row.
- DEV-v2 and TEST-v2 use the same filters and per-split product-code cap as v1. Any eval text whose normalised hash appears in TRAIN-v2 is removed.
- **Labels:** the v1 label lists (`meta/labels.json`, b2c4ecbb…) are kept unchanged. New codes map to "Other …" exactly as in v1, and specialty "Unknown" rows are left out of specialty scoring.
- **Split id sha256** (`v2/meta/*.ids`, code `code/make_splits_v2.py` sha256 c683a630…, manifest `v2/meta/splits_manifest_v2.json`):
  - test_v2 (1,200; specialty scored 894): 804982dae745bb3335e6caa9c3eeb939496a4647f6ca86a1223b60b0711b98a6
  - dev_v2 (300; specialty scored 232): c0e603a6d566bae94674c89dd04fc313bb9a9d10c6687e62d6be7559d9975762
  - train_recent (2,691): f55e5226cfa900a807d30ad46395a34d86c62e53ee6c5c6e885a3b210330a99d
- **Upload files sha256:** ft_test_v2.template cefcd682…, ft_dev_v2.template 3a93efb6…, claude_test_v2 14c50c01…, claude_dev_v2 8c9d8404….
- **Majority class (from TRAIN-v2) on TEST-v2 / DEV-v2:** event type Malfunction 58.6 / 67.0; device problem "Other device problem" 33.8 / 32.7; patient problem "No Clinical Signs…" 61.2 / 70.3; specialty Clinical Chemistry 18.6 / 16.8.

## 4. Arms (all on DEV-v2 and TEST-v2 unless stated)
1. **v1:** the existing `ft:qwen3.5-4b:oe05287fdecb:0f21ac7db632`, not retrained.
2. **v2:** qwen3.5-4b fine-tuned on TRAIN-v2 with v1's request: recipe-48, GCP pin, API defaults, seed 20261213, one attempt (`v2/ft4b-v2.request.json`). Deep dry run 12-13: runnable -@fine_tune, gcp-platform-ft-v3; quote max $2.37 on a loose bound.
3. **Claude Sonnet 5.5 and Opus 5.5:** TEST-v2 only, with v1's prompt, schema and settings (effort low, structured output, cache on the system prompt), Message Batches.
4. **Majority class** from TRAIN-v2 ($0).
- Inference for v1 and v2 is Gridline batch with v1's settings (bare narrative, max_tokens 128), one batch per split.

## 5. Promotion (the product's rule, fixed now)
- v2 is promoted over v1 only if its mean accuracy over the four tasks is higher on DEV-v2. The DEV-v2 differences are reported with paired bootstrap CIs.
- The promotion decision is made and written to the board before TEST-v2 is scored. TEST-v2 is reported for both versions whatever the decision.

## 6. Metrics and analysis
- **Scorer:** the frozen `code/score2.py` (c57c6a63…) and its settings: paired bootstrap stratified by month, B = 10,000, seed 7; McNemar; macro-F1 for event type and specialty.
- **Version table on TEST-v2:** v1, v2, Sonnet, Opus and the majority class, per task, with n; v2 − v1 with CIs.
- **Claude comparison:** ours (the promoted version) − Claude, with v1's pass rule: "matches" only if the one-sided 95% lower bound is −2.0 or better, against filed codes only. A task whose majority baseline is within 2 points of the best arm carries no headline.
- **Drift:** v1 on TEST-FRESH-v1 (2026-07..09) vs TEST-v2 (2026-10..11), per task, unpaired bootstrap CI. This is descriptive: a second window confirms or does not confirm v1's drift. Whether v2 recovers specialty is answered by v2 − v1 on TEST-v2.
- **Cost:** per 1M predictions as v1, with each version's training cost on its own row. Batch wall times.

## 7. Budget (inside the brief's $20 for both studies)

| item | estimate |
|---|---|
| v2 fine-tune (12,691 rows, ~2.55M trained tokens at $0.27/MTok) | ~$0.69 |
| 4 Gridline batches (v1 and v2 × DEV-v2 and TEST-v2, $0.20 minimum each) | $0.80 |
| Sonnet on TEST-v2 (1,200 rows at v1's measured $0.94/1k) | ~$1.13 |
| Opus on TEST-v2 (1,200 rows at $1.87/1k) | ~$2.25 |
| **Total** | **~$4.9** (stage caps add to $6.0) |

One paid stage at a time on canary A, with holds checked; each stage gets its own PAID PLAN.

## 8. Disclosed limits
- TRAIN-v2's recent rows come from the months v1 was tested on (different reports, none of v1's test rows). From v2 on, v1's TEST-FRESH is no longer a fair test for v2, which is why TEST-v2 exists.
- One retrain only; the size of the added set (2,691, what v1's filters allow from the snapshot) is not tuned.
