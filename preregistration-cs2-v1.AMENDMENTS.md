# Amendments to preregistration-cs2-v1.md (sha256 fb4bf1f4464bd3662cc5ac95cff5a8308f6e7a04a23b0f91da02b2f99c447c72)

The frozen file is unchanged. Every amendment is dated, gives its reason and is posted on GRI-1484 and the ops board.

## A1 (2026-12-13 02:13Z, t8h under R3): Opus runs PROBE-OLD after all

- **What happened:** section 9 says to project the full spend from DEV-20's measured per-row tokens.
  - DEV-20 paid cache writes, about 187 tokens per row, because so few rows shared the cached prompt. That projection was about $11.2, over the $10 cap.
  - At 02:09:14Z the pre-registered cuts were applied: (1) ADJ-300 not run; (2) Opus PROBE-OLD not run.
- **New measurement:** S2, the full Sonnet batches of 2,550 rows, got full cache hits with zero cache writes.
  - It cost $2.50, against $3.18 projected.
  - Anthropic spend so far is $2.57, and Opus TEST-FRESH is running at about $3.4.
  - Adding Opus PROBE-OLD (about $1.6), the fine-tune (quote maximum $0.60) and Gridline inference (4 × $0.20 minimum, about $0.8) gives about $9.0, inside $10.
- **Change:**
  - Cut (2) is reversed: Opus runs PROBE-OLD, capped at $1.9.
  - The memorisation check is therefore reported for both Sonnet and Opus, as section 4 planned before the cut.
  - ADJ-300 stays cut, because it would push the study past $10.
  - The study total stays at $10 or less.
- **Timing:**
  - Written before the Opus PROBE-OLD batch is submitted.
  - No arm output had been scored on any split.
  - No Opus output existed on PROBE-OLD, and Opus TEST-FRESH was still running.
  - Sonnet predictions existed but had not been scored or read.
- **Decided by:** t8h under R3, option (a), relayed to lane case-study on 2026-12-13.
