# Case study 2 pre-registration v1: FDA MAUDE device-complaint coding

Lane case-study. Picked by Akshit on 2026-12-13 (option A in `reports/case-study/next-candidates.md`), relayed by t8h. Linear issue: to be assigned by t8h.

This file is frozen before any paid run. Its SHA-256 goes in `preregistration-cs2-v1.sha256` and on the PAID PLAN line. Any later change is a dated amendment in `preregistration-cs2-v1.AMENDMENTS.md`, made before the result it could affect is read. Method and statistics follow case study 1 (CFPB, GRI-1407) unless stated.

## 1. Question

Can a qwen3.5-4b fine-tuned on Gridline, using 10,000 public reports, code new medical-device adverse-event reports as well as Claude Sonnet 5.5 and Opus 5.5, zero-shot, at a fraction of the cost per report?

The reports are judged against the codes the reporters themselves filed. The test uses only reports received after both Claude models' training cutoff. The study also checks whether the Claude models' advantage, if any, is larger on older reports they may have seen in training.

## 2. Data and licence

- **Source:** the FDA MAUDE device adverse-event reports, through the openFDA `device/event` API. The openFDA `last_updated` date was 2026-12-09.
- **Pull:** 2026-12-13 with `code/pull_maude.py`.
  - It took initial submissions that have a "Description of Event or Problem" narrative.
  - For each month it drew 50-record pages at seeded random (day, offset) positions, seed 20261213: 60 pages a month for 2026-07..09, 30 a month for 2025-01..2026-05, and 10 for 2026-06.
  - Snapshot: 31,438 unique reports. The per-file hashes are in `~/gl-live/case-study-data/cs2/raw_sha256.txt`, whose own SHA-256 is 40f2afba8ba0f05f37f528ba94d3538ffc0e6e226f0e6d5f5859a3bfef8feed9.
  - Every request URL is in `queries.log`.
  - The pages are cluster samples: records within a page are adjacent. Product-code caps and duplicate removal (section 3) limit the effect, and this is disclosed.
- **Licence:**
  - openFDA's MAUDE dataset page states "License: Public Domain and CC0".
  - The openFDA terms say data not under CC0 is "clearly marked by a warning in the relevant documentation". The device-event documentation has no such warning (checked 2026-12-13).
  - The only licensed part of openFDA is GMDN content, which this study does not use.
  - Conditions we follow:
    - attribution: "Data provided by the U.S. Food and Drug Administration (open.fda.gov)";
    - no implied FDA endorsement;
    - quotes are short and keep FDA's redactions;
    - no manufacturer is named in a quote.
- **Privacy:** no PHI is handled. The FDA releases MAUDE under FOIA with personal and medical details redacted as "(b)(6)", and trade secrets as "(b)(4)". Only the narrative is model input. Manufacturer contact names and addresses are never stored.
- **Usage caveat (FDA's):** MDR data cannot establish event rates or causation. This study measures coding agreement only and makes no safety claim.

## 3. Splits (`code/make_splits2.py`, seed 20261213)

**Preparation:**
- Text is the "Description of Event or Problem" narrative, with whitespace collapsed and cut to 4,000 characters. The cut touches 8 of 1,800 TEST-FRESH rows and 45 of 10,000 TRAIN rows.
- Rows under 40 characters are dropped.
- Exact duplicates (by normalised-text hash) are removed. Eval splits are filled first, and TRAIN drops any text whose hash appears in an eval split.
- In every split, no single FDA product code exceeds 5% of the split: per month for TEST-FRESH, per quarter for PROBE-OLD, and over all of TRAIN.
- Without the cap, two product codes would make up about half of all reports.

| split | months (date_received) | n | sorted-ID SHA-256 |
|---|---|---|---|
| TEST-FRESH (headline) | 2026-07, 08, 09 (600 each) | 1,800 | 499525e35c55ce149ab3e16a12b5df11e617534691e25763af4842335d3f1a73 |
| PROBE-OLD (memorisation probe) | 2025-Q1..2026-Q1 (150 per quarter) | 750 | ea5963954ac9850be6dc961acc6d18ebfa32e31d0c40df5b62519edb584d0bac |
| DEV (format check only) | 2026-06 | 146 | b5d651421361a1f3ca07678afde6a1e931ebfeb566294fefa85605516cab7570 |
| TRAIN-10K | 2025-01..2026-05 minus PROBE-OLD | 10,000 | 89ee4bb0c45fb797b176822590ad65edd0197ecdcff8bea9afec4df54bb3c430 |

- DEV fell short of its 200-row target because the product-code cap bit on June's smaller pull. It is only used for the 20-row format and cost check.
- PROBE-OLD rows are held out of TRAIN. The two share months, as in case study 1.

**Frozen artefacts and their SHA-256:**
- `meta/labels.json`: b2c4ecbb739be72e4cfd851c6f26eb89d345a6a6189a18bf01a1a8b579b35efe
- `meta/splits_manifest.json`: a3d38f102dfe504b421cf6d186ac772c12a9f35dcb831b4f493949c34c61f3f8
- `prompt/prompt_system.txt`: 66d002bdb4c99d1e80acff8346d3a3b4cc6fb4e07160c43bdbdaaa8a8dee61ed. About 1,830 tokens by count_tokens.
- `prompt/output_schema.json`: e27821eecd69591d9cb6f519aee594e720e19c24c94fdd0bdee517115867dabe
- `upload/train_chat.jsonl`: 9901a5ca8f985ee6d853abe004aff2ffede503977ac8c334a66d3ee8b2e398e2
- `code/score2.py`: c57c6a637710842dd2e30549bc31590a869a5bfd0c6a8b3422c6cac1d9e7cdff
- `code/gap_slope_test2.py`: fe363f354b76d5a110f49180b47d81f277a1731ce5d4cdf7a2892cd104701dc2
- `code/make_splits2.py`: 7606125dfee650681c093cb8c5d84e6454eb806dc165d0efc04f84b810f1c061
- `code/build_files2.py`: 58400333c375dd0cce1c9994f694917a09e5b76b5ed6a37e40070fa83b7bd561
- `code/pull_maude.py`: 528cb2abf4bcf762d075be6e233ad792c9a1d14e958b4a0a87294d94621a625e
- `code/selftest_score2.py`: 54153454ce9e7a47705c7d23214252886bf0f8a6325dd3209e76e3ad57501f5a. Result: PASS.

## 4. Freshness and contamination

- **Cutoffs:** Claude Sonnet 5.5 and Opus 5.5 have a training cutoff of June 2026 (case study 1, section 4). Every TEST-FRESH report was received by the FDA on or after 2026-07-01. MAUDE publishes a narrative only after receipt, so no TEST-FRESH text was public before the cutoff.
- **Who contamination can help:** older MAUDE narratives are public on fda.gov and may be in any model's pretraining. That can only help the Claude arms and the qwen base. Our student sees only TRAIN.
- **Near-duplicates:** templated manufacturer phrasing ("It was reported that…") repeats across months. Exact duplicates are removed, but near-duplicates remain. This helps any arm that learned the templates, so mostly the fine-tuned one, on both PROBE-OLD and TEST-FRESH. It is disclosed.
- **Pre-registered check (`code/gap_slope_test2.py`):**
  - We report the gap (Claude minus ours) by month and by quarter over PROBE-OLD plus TEST-FRESH.
  - The test is the slope of the n-weighted monthly gap against month index. Its bootstrap is stratified by month, with B = 10,000 and seed 7. It is one-sided at α = 0.05.
  - If the one-sided 95% upper bound of the slope is below 0 (Claude's lead larger on older months), we state it as evidence consistent with memorisation. Otherwise we say there is none.
  - Each arm's own PROBE-OLD minus TEST-FRESH accuracy is also reported, descriptively. Case study 1 showed the slope can be driven by either arm.

## 5. Tasks and label space (from TRAIN only)

| task | labels | scoring |
|---|---|---|
| event_type | Death, Injury, Malfunction, Other (MAUDE "No answer provided" or blank becomes Other) | exact |
| device_problem | top 60 FDA device-problem terms in TRAIN, plus "Other device problem" | correct if the prediction is any of the report's listed codes (codes off the list map to "Other device problem") |
| patient_problem | top 40 FDA patient-problem terms in TRAIN, plus "Other patient problem" | same any-listed-code rule |
| specialty (routing queue) | the 19 FDA review-panel specialties in TRAIN, plus "Unknown" | exact. Rows where openFDA gives no specialty ("Unknown") are left out of this task only, because it is a mapping gap tied to 99 whole product codes and not something the text can show. TEST-FRESH has 1,393 scored rows and PROBE-OLD 560. |

- **Input:** the narrative only, the same for every arm.
- **Output:** JSON `{event_type, device_problem, patient_problem, specialty}`, values from the label list. An invalid or missing value counts as wrong, never as a dropped row.
- **Training target:** the SFT answer uses the first listed code that is on the label list, falling back to "Other …", and "Unknown" for specialty.
- **Majority-class baseline:** reported beside the arms for every task, because some tasks are lopsided:

| task | TEST-FRESH majority baseline | PROBE-OLD majority baseline |
|---|---|---|
| event_type | 71.8% (Malfunction) | 72.3% |
| device_problem | 33.1% ("Other device problem") | 37.1% |
| patient_problem | 73.6% ("No Clinical Signs, Symptoms or Conditions") | 72.8% |
| specialty | 21.4% (Clinical Chemistry) | 16.4% |

- **Pre-freeze disclosure:** these label-mix statistics were computed from gold labels before freezing, to set baselines and check the design. No arm output existed.

## 6. Ground truth

- **Primary:** the codes in the report, chosen by the reporter (usually the manufacturer) under FDA MDR coding rules. We report this as "agreement with the reported codes". The codes are noisy: reporters differ, and "Insufficient Information" and "Other" are common.
- **Secondary, conditional — ADJ-300:**
  - 300 TEST-FRESH rows, 100 per month, drawn at seed 20261214.
  - Labeller A is Opus 5.5 at effort high, through the Message Batches API with the same prompt and schema. It is a separate call from the Opus arm.
  - Labeller B is gpt-oss-120b on Gridline batch, with the same prompt, no response_format and max_tokens 1024, as in case study 1 amendments A2 and A3.
  - Gold per field:
    - if A or B is in the reported set, gold is the reported set;
    - otherwise, if A equals B, gold is {A};
    - otherwise the row has no gold for that field and is counted as such.
  - There is no human tiebreak.
  - ADJ-300 runs only if section 9's projection leaves room under the $10 cap after the main arms. If it does not run, the post says so, and every headline claim is restricted to "against the reported codes".
  - Labeller A is the same model family as one arm. This is disclosed as a possible bias toward the Claude arms.

## 7. Arms

1. **Ours-4b:**
   - Training: qwen3.5-4b fine-tuned on TRAIN-10K (`train_chat.jsonl`; user turn = narrative, assistant turn = label JSON) through Gridline's public fine-tuning API (`POST /fine_tuning/jobs`), the same path as case study 1. API defaults, one attempt.
   - Inference: Gridline batch, bare narrative, max_tokens 128, one batch per split.
2. **Base:** qwen3.5-4b zero-shot with the shared prompt and a json_schema response_format, max_tokens 1024, through Gridline batch, one batch per split.
3. **Claude Sonnet 5.5** (`claude-sonnet-5-5`):
   - Zero-shot with the identical prompt. Message Batches API, effort low, structured output with the enum schema, adaptive thinking (default), max_tokens 4,000.
   - The system prompt is marked cache_control, which affects cost only.
   - One attempt, with retries only on API errors.
4. **Claude Opus 5.5** (`claude-opus-5-5`): same setup as Sonnet, subject to section 9.
5. **Majority-class baseline:** $0.

No prompt is iterated on test or probe rows. DEV is used once, for the 20-row format and cost check, on both Claude models.

## 8. Metrics and analysis (`code/score2.py`)

- **Per task:**
  - accuracy, by the rules in section 5;
  - macro-F1 for event_type and specialty, over classes with at least 20 rows;
  - n printed beside every number.
- **Paired comparisons:**
  - 95% CIs from a paired bootstrap on row-level differences, stratified by month, B = 10,000, seed 7;
  - the one-sided 95% lower bound;
  - McNemar's exact p.
- **Pass rule (headline wording):**
  - We may write "matches Claude <model> on <task>" only if the one-sided 95% lower bound of (ours − Claude) accuracy on TEST-FRESH is at least −2.0 points under the reported codes, and also under ADJ-300 if ADJ-300 ran.
  - Otherwise we write "within X points", with the CI.
  - Aggregation: the first run only, never a maximum over runs.
  - A task where the majority baseline is within 2 points of the best arm is reported but never used for a headline claim.
- **Cost per 1M predictions:** measured mean input and output tokens per prediction times list price.
  - Ours: Gridline's published batch price. Training is reported separately.
  - Claude: Anthropic list prices, standard and batch, with thinking tokens included.
- **Batch time:** submit-to-complete wall time per batch, for each arm.
- **Failure examples:** 20 per arm, chosen at random among the errors with a seed, plus the 10 rows where the arms disagree most. Quotes keep FDA's redactions and name no manufacturer.

## 9. Budget and caps (t8h: $10 all-in for this study)

**Estimate:**

| item | estimate |
|---|---|
| Sonnet: DEV-20 + TEST-FRESH + PROBE-OLD (2,570 rows) | about $2.0 with prompt caching |
| Opus: same rows | about $3.9 with caching |
| Fine-tune (about 2–2.6M trained tokens at $0.27/M) | about $0.6–0.8 |
| Ours + base inference (4 batches, $0.20 minimum each) | about $0.8 |
| ADJ-300 (conditional): Opus-high labeller about $0.9 + gpt-oss batch $1.00 minimum | about $1.9 |
| **Total** | **about $9.3** |

**Rules:**
- **Order:**
  1. DEV-20 on Sonnet and Opus.
  2. From the measured per-row tokens (cache hits included), project the full spend.
  3. If the projection exceeds $10, cut in this order:
     - (1) ADJ-300 is not run;
     - (2) Opus PROBE-OLD is not run, and the memorisation check is reported for Sonnet only;
     - (3) Opus runs TEST-FRESH on a seeded month-stratified subset sized to fit.
  4. Whatever applies is posted on the board before the next paid step.
- **Gridline jobs:** ops canary A, one paid job at a time, taking turns with gate W and engine-quality. Each needs a PAID PLAN, PAID START lines with batch ids and a PAID DONE. The usual holds apply: DEPLOYING fly, auto canary, fast-deploy hold or flag window. canary-day: TOTAL + cap + $5 ≤ $40.
- **Hard stop:** at 3× the per-run cap. The study never exceeds $10 without t8h's go.

## 10. Reporting

- One BENCH-RESULT to t8h with numbers, n, CIs, cost and the report path.
- The report goes to `reports/case-study/cs2/results/`.
- No publishing without Akshit's go.
