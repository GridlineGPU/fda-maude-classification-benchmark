# Amendments to preregistration-cs2-v3.md (sha256 ba827e12…, frozen 2026-12-14)

The frozen file is unchanged. Every amendment is dated, gives its reason, and is posted on GRI-1484 and the ops board.

## A1 (2026-12-15, about 11:30Z, Akshit's decision first-hand via t8h): the two gate batches run side by side

- **What happened:** no gate batch has run. The first plan (12-14 18:00:27Z) was held for 14 hours by the Fly deploy and canary chain and then by a GCP funding lapse; it created nothing. The fresh plan was posted 12-15 11:19:03Z. Akshit then decided to speed up the case-study runs.
- **Change:** section 6 says "one case-study job at a time". The v1 and v2 batches on GATE-v3 now run at the same time on ops canary A, each with its own PAID START and PAID DONE.
- **Holds:** small batch-only case-study jobs no longer wait for a deploy or the paid canary. Flag windows and incident holds still apply.
- **Unchanged:** GATE-v3, its files and hashes, the models, the rule, the 200-row floor, the scorer, and the decision posted before anything else is scored. Neither batch's output is scored before both have finished.
- **Cost:** unchanged, 2 × $0.20 minimum, cap $0.40 each. The canary A day total covers both caps.
- **Timing:** written before either gate batch is created.

## A2 (2026-12-15, about 18:37Z, t8h under R3, after the local merge check): Gridline gate and test batches set temperature 0

- **What happened:** the local merge check of v2 (`handoff/cs2-merge-done.txt`) showed that the batch worker samples at temperature 1.0 when a request sets none. Every CS2 request so far set none.
  - Exact match between local greedy output and the platform's TEST-v2 output: 54/100.
  - Against the filed codes on the same 100 rows, local greedy vs platform: event type 91 vs 88, device problem 73 vs 57, patient problem 85 vs 81, specialty 84.8 vs 78.5 (n = 79). Mean 83.5 vs 76.1.
- **Change:** every Gridline gate or test batch created from now on sets `"temperature": 0` in each request body. `code/gl_batch_arm2.py` adds it to any row without one.
- **Past results stand as frozen:** v1, v2 and both Claude arms ran at their API defaults, so every comparison compared like with like. The absolute v1 and v2 scores are likely understated. No past batch is re-run under this amendment.
- **Timing:** written before any further CS2 batch. None is planned, and no case-study job is open.

## A3 (2026-12-16, about 09:20Z, Akshit first-hand in the case-study terminal: "let's do temperature 0"): re-measure the fine-tuned arms at temperature 0

- **Why:** under A2, every Gridline arm so far sampled at the batch default temperature of 1.0, and greedy decoding of v2 scored 83.5 vs 76.1 on 100 rows. The published numbers for the fine-tuned model are therefore likely understated.
- **Runs:** three Gridline batches on ops canary A, each `"temperature": 0` in every row. Otherwise they are byte for byte the earlier request files: same prompt, same models, same max_tokens.
  - v1 (`ft:qwen3.5-4b:oe05287fdecb:0f21ac7db632`) on TEST-FRESH, 1,800 rows (`cs2/upload/ours_test_fresh.jsonl`);
  - v1 on TEST-v2, 1,200 rows (`cs2-v2/upload/v1_test_v2.jsonl`);
  - v2 (`ft:qwen3.5-4b:oe05287fdecb:f97a6eea3667`, live) on TEST-v2, 1,200 rows (`cs2-v2/upload/v2_test_v2.jsonl`).
  - They run side by side (A1 rules). Cost: 3 × the $0.20 minimum, cap $0.40 each.
- **Claude is not re-run.** Claude Opus 5.5 rejects any sampling parameter, and Claude Sonnet 5.5 rejects non-default values. So the Claude arms already ran at the only temperature they accept. They keep their pre-registered settings (effort low, structured output) and their existing predictions.
- **Scoring:** the frozen `score2.py`, the same gold, label lists and pass rule ("matches" only if the one-sided 95% LB of ours − Claude is at least −2.0). The temperature-0 arms are scored with the existing Claude predictions on the same rows.
- **Reporting:**
  - both sets of numbers are shown, temperature 1.0 (as published) and 0;
  - the temperature-1.0 results are not withdrawn;
  - no promotion decision depends on these runs, and v2 stays live whatever they show.
  - If a post uses the temperature-0 numbers, it says so and gives the temperature-1.0 numbers next to them.
- **Pre-stated expectation:** the fine-tuned arms gain several points, most on device problem (+16 on the 100-row sample). The specialty gap to Claude may narrow; it may not close.
- **Timing:** written and hashed before any of the three batches is created.

## A4 (2026-12-16, about 10:11Z, Akshit first-hand in the case-study terminal: "Run Opus at medium and Sonnet at high and then compare"): Claude at higher effort

- **Why:** the Claude arms ran at effort low (pre-registered, for cost). Under A3 the fine-tuned arms now run at temperature 0, their best setting. Claude accepts no temperature change, so the matching question for Claude is effort. Opus 5.5's default is medium and Sonnet 5.5's is high.
- **Step 1, calibration ($1–1.50):** Opus 5.5 at effort medium and Sonnet 5.5 at effort high, on 100 TEST-FRESH rows (seed 20261216, `cs2/t0/calib100.ids`, sha256 143f201c…). Same prompt, schema, max_tokens 4,000 and Message Batches as the low-effort arms. It measures cost per row and gives a first paired read against the low-effort predictions on the same rows.
- **Step 2, full runs:** both models on all of TEST-FRESH (1,800) and TEST-v2 (1,200) at those efforts, only if the projected cost fits the remaining brief cap (about $5.90 after A3), or after Akshit raises the cap. The projection is the calibration cost per row × rows, plus 25%. If it doesn't fit, case-study asks Akshit before running.
- **Scoring:** the frozen `score2.py`, same gold and pass rule. Every fine-tuned arm (temperature 1.0 and 0) is compared with Claude at both effort levels on the same rows. Nothing is withdrawn; all settings are reported side by side.
- **Timing:** written and hashed before any higher-effort request is sent.

## A5 (2026-12-16, about 10:54Z, Akshit first-hand in the case-study terminal: "ok run the open models too"): zero-shot open-model baselines

- **Why:** to show whether fine-tuning is what wins, or whether any larger open model does as well without it. This also adds reference rows to the benchmark.
- **Models (Gridline catalog, zero-shot):** qwen3.8-27b, qwen3.6-35b-a3b, gemma4-26b-a4b-it, gpt-oss-120b. All passed the $0 batch preflight at 10:54Z.
- **Requests:** the frozen base-model arm's request (`cs2/upload/base_qwen3.5-4b_test_fresh.jsonl`), byte for byte, with the model swapped:
  - system prompt with the label lists;
  - strict `json_schema` response format;
  - max_tokens 1,024;
  - `"temperature": 0`, set by the batch helper.
  - TEST-v2 rows use the same system prompt, schema and max_tokens with the TEST-v2 narratives (`cs2/code/make_open.py`).
- **Splits:** TEST-FRESH (1,800) and TEST-v2 (1,200). There are 8 Gridline batches on ops canary A, run side by side, at the $0.20 minimum or the per-token price, cap $1 each.
- **Scoring:** the frozen `score2.py` with the same gold and pass rule. Each open model is compared with the fine-tuned arms (temperature 0) and with Claude on the same rows. An off-list or unparsable answer counts as wrong, as for every arm.
- **Not changed:** no arm is dropped or re-run because of these results, and no promotion decision depends on them.
- **Pre-stated expectation:** the open models land between the base 4B and Claude on most fields. They are far below the fine-tuned model on device problem.
- **Timing:** written and hashed before any of the 8 batches is created.

## A6 (2026-12-16, about 10:57Z, case-study, correcting A5 before the affected arms ran): two A5 models could not run as written

- **What happened:** all four refusals were at $0 and nothing ran.
  - **gpt-oss-120b:** both batches were refused at validation (`unsupported_parameter`, body.response_format: "this model does not take a JSON response_format in batches: its reasoning channel comes first").
  - **qwen3.6-35b-a3b:** both batches were refused (`price_unpublished`).
- **gpt-oss-120b:** it runs as in case study 1 (CS1 amendment A4). The request is the same as the other open models', without `response_format`. The system prompt already says "Answer with JSON only, in this form: …". The answer is parsed as the first JSON object (`gl_fetch2.first_json`), and anything else counts as wrong. Files: `cs2/open/gpt-oss-120b_{test_fresh,test_v2}_noschema.jsonl` (`make_open.py … noschema`).
- **qwen3.6-35b-a3b is replaced by qwen3.5-35b-a3b,** the same size class with the same request. If its price is also unpublished, it is dropped and the drop is reported; there is no further substitute.
- **Unchanged:** qwen3.8-27b and gemma4-26b-a4b-it as in A5, along with A5's scoring, caps and reporting.
