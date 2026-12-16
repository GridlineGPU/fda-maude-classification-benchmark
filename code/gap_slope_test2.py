"""Pre-registered memorisation check (case study 2, section 4): gap (Claude minus ours) by month
and quarter over PROBE-OLD + TEST-FRESH, and a one-sided slope test on the gap across months.

Usage:
  python3 -I gap_slope_test2.py <labels.json> <probe_gold.jsonl> <fresh_gold.jsonl> <out.json> <out.md> \
      <ours_name> <ours_probe.jsonl>,<ours_fresh.jsonl> <claude>=<probe.jsonl>,<fresh.jsonl> [...]

Case study 2 copy of case study 1's gap_slope_test.py: same statistics, but correctness,
eligibility, month_index and ols_slope come from score2.py (set-valued gold; a row whose gold
list for a task is empty is left out of that task only).
Gap per row d = correct_claude - correct_ours. Gap by month = mean d; slope = n-weighted OLS
of monthly gap on month index. Bootstrap stratified by month, B=10000, seed 7 (per task).
Memorisation would make Claude's advantage larger on older months, i.e. slope < 0.
One-sided p = share of bootstrap slopes centred at 0 that are <= observed slope
(percentile-shift test), and the one-sided 95% upper bound of the slope is reported:
evidence consistent with memorisation iff that upper bound < 0.
"""
import collections
import importlib.util
import json
import os
import random
import sys

spec = importlib.util.spec_from_file_location("score2", os.path.join(os.path.dirname(os.path.abspath(__file__)), "score2.py"))
score = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)

TASKS = score.TASKS
B = 10000
SEED = 7


def quarter(m):
    y, mm = m.split("-")
    return f"{y}-Q{(int(mm) - 1) // 3 + 1}"


def main():
    lab_p, probe_p, fresh_p, out_j, out_md, ours_name, ours_paths = sys.argv[1:8]
    claudes = {}
    for a in sys.argv[8:]:
        n, ps = a.split("=", 1)
        claudes[n] = ps.split(",")
    labels = json.load(open(lab_p, encoding="utf-8"))
    probe = score.load_jsonl(probe_p)
    fresh = score.load_jsonl(fresh_p)
    gold = probe + fresh
    ids = [str(r["complaint_id"]) for r in gold]
    assert len(ids) == len(set(ids)), "overlap between PROBE-OLD and TEST-FRESH"
    month_of = [r["date_received"][:7] for r in gold]
    split = ["PROBE-OLD"] * len(probe) + ["TEST-FRESH"] * len(fresh)
    op, of = ours_paths.split(",")
    ours = {**score.correctness(probe, op, labels)[0], **score.correctness(fresh, of, labels)[0]}
    plan = {}
    for t in TASKS:
        el = score.eligible(gold, t)
        months, by_m, boot = score.month_boot(el, month_of, random.Random(SEED), B)
        plan[t] = (el, months, by_m, boot, [score.month_index(m) for m in months], [len(by_m[m]) for m in months])

    res = {"note": "pre-registered section 4 check; gold = reported MAUDE codes", "n": len(ids),
           "n_by_split": dict(collections.Counter(split)), "n_scored": {t: len(plan[t][0]) for t in TASKS}, "ours": ours_name, "claude": {}}
    md = [f"# Pre-registered memorisation check: gap (Claude minus {ours_name}) by month", "",
          f"PROBE-OLD (2025-Q1..2026-Q1, n={len(probe)}) + TEST-FRESH (2026-07..09, n={len(fresh)}), reported MAUDE codes as gold.",
          "Slope = n-weighted OLS of the monthly gap on month index, points per month. Memorisation predicts slope < 0",
          "(Claude's advantage larger on older months). Bootstrap stratified by month, B=10,000, seed 7. One-sided alpha 0.05.",
          "Rows scored per task: " + ", ".join(f"{t} {len(plan[t][0])}" for t in TASKS) + ".", ""]
    for cn, (cp, cf) in claudes.items():
        cl = {**score.correctness(probe, cp, labels)[0], **score.correctness(fresh, cf, labels)[0]}
        arm = {}
        for t in TASKS:
            el, months, by_m, boot, xs, ws = plan[t]
            d = {k: cl[ids[k]][t] - ours[ids[k]][t] for k in el}
            ys = [sum(d[k] for k in by_m[m]) / len(by_m[m]) for m in months]
            slope = score.ols_slope(xs, ys, ws)
            sl = []
            for s in boot:
                per = collections.defaultdict(list)
                for k in s:
                    per[month_of[k]].append(d[k])
                sl.append(score.ols_slope(xs, [sum(per[m]) / len(per[m]) for m in months], ws))
            sl.sort()
            p_one = sum(1 for v in sl if v - slope <= slope) / B
            byq = collections.defaultdict(list)
            bys = collections.defaultdict(list)
            for k in el:
                byq[quarter(month_of[k])].append(d[k])
                bys[split[k]].append(d[k])
            arm[t] = {
                "gap_by_month": dict(zip(months, ys)),
                "n_by_month": dict(zip(months, ws)),
                "gap_by_quarter": {q: sum(v) / len(v) for q, v in sorted(byq.items())},
                "gap_by_quarter_n": {q: len(v) for q, v in sorted(byq.items())},
                "gap_by_split": {k: sum(v) / len(v) for k, v in bys.items()},
                "slope_per_month": slope,
                "slope_ci95": [sl[int(0.025 * B)], sl[int(0.975 * B) - 1]],
                "slope_one_sided_ub95": sl[int(0.95 * B) - 1],
                "p_one_sided": p_one,
                "memorisation_signal": sl[int(0.95 * B) - 1] < 0,
            }
        res["claude"][cn] = arm
        md.append(f"## {cn} minus {ours_name}")
        md.append("")
        md.append("| task | gap PROBE-OLD | gap TEST-FRESH | slope pts/month (95% CI) | one-sided 95% upper bound | p (one-sided) | signal |")
        md.append("|---|---|---|---|---|---|---|")
        for t in TASKS:
            a = arm[t]
            lo, hi = a["slope_ci95"]
            md.append(f"| {t} | {a['gap_by_split']['PROBE-OLD']*100:+.1f} | {a['gap_by_split']['TEST-FRESH']*100:+.1f} | {a['slope_per_month']*100:+.3f} ({lo*100:+.3f}, {hi*100:+.3f}) | {a['slope_one_sided_ub95']*100:+.3f} | {a['p_one_sided']:.3f} | {'yes' if a['memorisation_signal'] else 'no'} |")
        md.append("")
        md.append("Gap by quarter, points:")
        md.append("")
        md.append("| quarter | " + " | ".join(TASKS) + " |")
        md.append("|---|" + "---|" * len(TASKS))
        quarters = sorted({q for t in TASKS for q in arm[t]["gap_by_quarter"]})
        for q in quarters:
            md.append(f"| {q} | " + " | ".join(f"{arm[t]['gap_by_quarter'][q]*100:+.1f} (n={arm[t]['gap_by_quarter_n'][q]})" if q in arm[t]["gap_by_quarter"] else "-" for t in TASKS) + " |")
        md.append("")
        md.append("Gap by month, points:")
        md.append("")
        md.append("| month | " + " | ".join(TASKS) + " |")
        md.append("|---|" + "---|" * len(TASKS))
        allm = sorted({m for t in TASKS for m in arm[t]["gap_by_month"]})
        for m in allm:
            md.append(f"| {m} | " + " | ".join(f"{arm[t]['gap_by_month'][m]*100:+.1f} (n={arm[t]['n_by_month'][m]})" if m in arm[t]["gap_by_month"] else "-" for t in TASKS) + " |")
        md.append("")
    json.dump(res, open(out_j, "w"), indent=1)
    open(out_md, "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
