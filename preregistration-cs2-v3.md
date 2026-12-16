# Pre-registration: case study 2, v3 (re-gate of v1 against v2 on a larger gate)

Status: FROZEN 2026-12-14, before any gate batch. Decided first-hand by Akshit on 12-14 (via case-study-discuss), and relayed with conditions by t8h. Brief: briefs/case-study-continual.md. v1 (preregistration-cs2-v1.md + A1) and v2 (preregistration-cs2-v2.md, 19bd9a0b…) and **their reports stay unchanged**.

## 1. Why this exists (disclosed in the report and the blog whatever it shows)
- **v2's gate:** v2's pre-registered gate was 300 rows (DEV-v2). It kept v1: the mean was 78.83 for v2 against 78.97 for v1.
- **v2's test:** on the 1,200-row TEST-v2, v2 was better than v1, on device problem by +2.5 [+0.8, +4.3] and on specialty by +2.5 [+0.3, +4.6].
- **The lesson** the v2 page drew was that a 300-row gate is too small to see a 2-point gain.
- **What v3 does:** it re-runs the promotion gate on a larger set. It is **not blind**: it was decided after TEST-v2's result was known. The report says so. It can show that the larger gate promotes v2, or that it still keeps v1. Both are reported the same way.

## 2. Versions
- **live = v1:** ft:qwen3.5-4b:oe05287fdecb:0f21ac7db632.
- **candidate = v2:** ft:qwen3.5-4b:oe05287fdecb:f97a6eea3667.
- Neither model is retrained.

## 3. Gate data: GATE-v3 (built 2026-12-14, $0, `code/make_gate_v3.py`)
- **Source:** reports received 2026-10..11 in v2's raw pull (`case-study-data/cs2-v2/raw_2026-1{0,1}.jsonl`, same shas as v2's pre-registration) that are in **no v1 or v2 split** (v1 TRAIN, DEV, TEST-FRESH, PROBE-OLD; v2 TEST-v2, DEV-v2, RECENT). 3,656 reports qualify.
- **Filters:** the same as v1 and v2:
  - 40-4,000 characters;
  - exact-duplicate removal by normalised text hash against every v1 and v2 split;
  - the 5% per-product-code cap (`make_splits2.take`, cap 50 for a 1,000-row target);
  - seed 20261214;
  - gold mapping unchanged (`meta/labels.json`).
- **Result: 905 rows** (2026-10: 330, 2026-11: 575). The cap binds: FPA, QBJ, DZE, QFG and OZP reach 50. Specialty is scored on 651 rows.
  - t8h's condition was to tell them first if fewer than ~800 survive. 905 is above that line.
- **Overlap check:** zero shared ids with every v1 and v2 split (checked).
- **Hashes:**
  - gate_v3.ids sha256 3283b1b9c72948dc9b5e89930cc262f9fb1a6a491d34f39d1e2c42effcdbf1d2
  - gate_v3.jsonl b3b793c84fd294bae62793c4b435ac6159c2fff0899552faf6701990c1b91b99
  - ft_gate_v3.template.jsonl 14f4bc2d0915143dd0398c966a8e04a32c2e9fc0ee7bb4d36db8746a1cc71706
  - manifest `v3/meta/gate_v3_manifest.json`
- **Overlap with TEST-v2's months:** GATE-v3 comes from the same months as TEST-v2 (different reports). It is a gate, not a new test window.

## 4. Rule: promote unless worse (the product's rule, as in CS1 v2 A3)
- **Scoring:** the frozen `code/score2.py` (c57c6a63…) with its settings: paired bootstrap stratified by month, B = 10,000, seed 7. The four tasks are event type, device problem, patient problem and specialty.
- **Promote v2 if both hold:**
  - **(a)** v2's mean accuracy over the four tasks is ≥ v1's on GATE-v3;
  - **(b)** no task is confidently worse: for every task, the one-sided 95% upper bound of (v2 − v1) is ≥ 0. It is computed by running score2.py with v1 first and negating the one-sided lower bound of (v1 − v2).
- **200-row floor:** a task scored on fewer than 200 rows is decided by hand and flagged. All four tasks are expected to exceed 200 (specialty 651).
- **Reporting:** the report shows every task's difference with its 95% CI and one-sided bounds, and also the decision under v2's old "higher mean" rule.
- **Decision first:** the decision ("case-study-2 v3 GRI-1484 PROMOTION …") is posted on the board and on GRI-1484 before anything else is scored.

## 5. Test
- **No December data:** openFDA device/event was checked at $0 on 2026-12-14 (`v2/openfda-newer-1214.json`). Its last_updated is 2026-12-09 and the last received day is 2026-11-30, so it holds no December 2026 reports.
- **So TEST-v2 stands** as the test. It is already scored, and its numbers in the v2 report are not changed. No new test batch is run.
- If openFDA publishes December before the gate decision is posted, an amendment adds a December test of the winner. Afterwards, it does not.

## 6. Cost (ops canary A, one case-study job at a time, after CS1 v2's stages)
| item | estimate |
|---|---|
| v1 on GATE-v3 (905 rows, $0.20 minimum) | $0.20 |
| v2 on GATE-v3 | $0.20 |
| **Total** | **$0.40** |

Each batch has its own PAID PLAN, the usual holds, and a PAID DONE naming its START.

## 7. What it can and cannot show
- It shows whether a gate about 3× larger reaches the same decision as the 1,200-row test. That is the "bigger gate" lesson, put to the test.
- It is post hoc, because it was chosen after TEST-v2. It does not replace v2's pre-registered decision, which stays "v1 kept" in v2's report.
- **Agreement measure:** agreement is with the codes filed in the reports, as in v1 and v2.
