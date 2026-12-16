"""Failure examples for case study 2 (pre-registration section 8), TEST-FRESH.

  python3 -I failures2.py <test_fresh gold> <out.md> <arm>=<preds> ...

20 rows per arm drawn at random (seed 20261213) among rows where the arm is wrong on at least one
scored task, plus the 10 rows where the arms disagree most (most distinct (task, label) answers
across arms, ties broken by the same seed). Rows are given by MAUDE report key with gold and
predicted codes only: no narrative text, so no manufacturer name is quoted.
"""
import json
import random
import sys

TASKS = ["event_type", "device_problem", "patient_problem", "specialty"]
SEED = 20261213


def load(p):
    return {str(r["complaint_id"]): r for r in (json.loads(l) for l in open(p, encoding="utf-8") if l.strip())}


def wrong(g, p):
    out = []
    for t in TASKS:
        gold = g["gold"].get(t) or []
        if not gold:
            continue
        if (p or {}).get(t) not in gold:
            out.append(t)
    return out


def main(gold_path, out_md, *arms):
    gold = load(gold_path)
    preds = {a.split("=", 1)[0]: load(a.split("=", 1)[1]) for a in arms}
    ids = sorted(gold)
    rng = random.Random(SEED)
    lines = ["# Case study 2 failure examples (TEST-FRESH)", "",
             "Pre-registration section 8. Report keys link to openFDA device/event (`mdr_report_key`). No narrative text is quoted here.",
             f"Random draw seed {SEED}. A row is an error for an arm if it is wrong on at least one scored task.", ""]
    for a, pr in preds.items():
        errs = [i for i in ids if wrong(gold[i], pr.get(i))]
        pick = sorted(rng.sample(errs, min(20, len(errs))))
        lines += [f"## {a}: 20 of {len(errs)} error rows", "", "| report key | month | wrong tasks | gold | predicted |", "|---|---|---|---|---|"]
        for i in pick:
            w = wrong(gold[i], pr.get(i))
            gs = "; ".join(f"{t}: {' / '.join(gold[i]['gold'].get(t) or ['-'])}" for t in w)
            ps = "; ".join(f"{t}: {(pr.get(i) or {}).get(t)}" for t in w)
            lines.append(f"| {i} | {gold[i]['date_received'][:7]} | {', '.join(w)} | {gs} | {ps} |")
        lines.append("")
    scored = []
    for i in ids:
        n = sum(len({str((preds[a].get(i) or {}).get(t)) for a in preds}) for t in TASKS)
        scored.append((-n, rng.random(), i))
    scored.sort()
    lines += ["## 10 rows where the arms disagree most", "", "| report key | " + " | ".join(TASKS) + " |", "|---|" + "---|" * len(TASKS)]
    for _, _, i in scored[:10]:
        cells = []
        for t in TASKS:
            g = " / ".join(gold[i]["gold"].get(t) or ["(not scored)"])
            cells.append("gold " + g + "; " + "; ".join(f"{a} {(preds[a].get(i) or {}).get(t)}" for a in preds))
        lines.append(f"| {i} | " + " | ".join(cells) + " |")
    open(out_md, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("wrote", out_md)


if __name__ == "__main__":
    main(*sys.argv[1:])
