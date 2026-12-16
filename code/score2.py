"""Score arms on a case study 2 split and compare them pairwise (pre-registration section 8).

Usage:
  python3 -I score2.py <gold.jsonl> <labels.json> <out.json> <armA>=<preds.jsonl> [<armB>=<preds.jsonl> ...]

gold.jsonl rows: {complaint_id, date_received (YYYY-MM-DD), gold: {task: [accepted labels]}}.
preds.jsonl rows: {complaint_id, event_type, device_problem, patient_problem, specialty}.
A prediction is correct iff it is on the label list and is one of the row's accepted labels
(device and patient problems can list several codes; any listed code counts). A missing row
or an off-list value counts as wrong. A row whose gold list for a task is empty (specialty
unknown to openFDA) is left out of that task only. Every pair of arms is compared on the same rows.
Paired bootstrap stratified by month, B=10,000, seed 7. Macro-F1 for the single-valued tasks
(event_type, specialty) over classes with >= 20 rows in the split.
"""
import collections
import json
import math
import random
import sys

TASKS = ["event_type", "device_problem", "patient_problem", "specialty"]
SINGLE = ["event_type", "specialty"]
B = 10000
SEED = 7
MIN_CLASS_ROWS = 20


def load_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def pred_keys(r, labels):
    return {t: (r.get(t) if isinstance(r.get(t), str) and r.get(t) in labels[t] else None) for t in TASKS}


def is_correct(gold_row, pk, t):
    if not gold_row["gold"][t]:
        return None
    return 1 if pk.get(t) is not None and pk[t] in gold_row["gold"][t] else 0


def eligible(gold, t):
    return [k for k, r in enumerate(gold) if r["gold"][t]]


def month_boot(idx, month_of, rng, b):
    by_m = collections.defaultdict(list)
    for k in idx:
        by_m[month_of[k]].append(k)
    months = sorted(by_m)
    out = []
    for _ in range(b):
        s = []
        for m in months:
            ix = by_m[m]
            s.extend(ix[rng.randrange(len(ix))] for _ in ix)
        out.append(s)
    return months, by_m, out


def macro_f1(gold, pred, min_rows):
    cnt = collections.Counter(gold)
    classes = [c for c, n in cnt.items() if n >= min_rows]
    if not classes:
        return None, 0
    f1s = []
    for c in classes:
        tp = sum(1 for g, p in zip(gold, pred) if g == c and p == c)
        fp = sum(1 for g, p in zip(gold, pred) if g != c and p == c)
        fn = sum(1 for g, p in zip(gold, pred) if g == c and p != c)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * pr * rc / (pr + rc) if pr + rc else 0.0)
    return sum(f1s) / len(f1s), len(classes)


def binom_two_sided(k, n):
    if n == 0:
        return 1.0
    k = min(k, n - k)
    tail = sum(math.comb(n, j) for j in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def ols_slope(xs, ys, ws):
    sw = sum(ws)
    mx = sum(w * x for x, w in zip(xs, ws)) / sw
    my = sum(w * y for y, w in zip(ys, ws)) / sw
    sxx = sum(w * (x - mx) ** 2 for x, w in zip(xs, ws))
    if sxx == 0:
        return None
    return sum(w * (x - mx) * (y - my) for x, y, w in zip(xs, ys, ws)) / sxx


def month_index(m):
    y, mm = m.split("-")[:2]
    return int(y) * 12 + int(mm) - 1


def correctness(gold, preds_path, labels):
    pr = {str(r["complaint_id"]): pred_keys(r, labels) for r in load_jsonl(preds_path)}
    out = {}
    for r in gold:
        c = str(r["complaint_id"])
        pk = pr.get(c, {})
        out[c] = {t: is_correct(r, pk, t) for t in TASKS}
    return out, pr


def main():
    gold_p, lab_p, out_p = sys.argv[1:4]
    arms = dict(a.split("=", 1) for a in sys.argv[4:])
    labels = json.load(open(lab_p, encoding="utf-8"))
    gold = load_jsonl(gold_p)
    ids = [str(r["complaint_id"]) for r in gold]
    month_of = [r["date_received"][:7] for r in gold]
    correct, preds = {}, {}
    for name, path in arms.items():
        cm, pr = correctness(gold, path, labels)
        preds[name] = pr
        correct[name] = {t: [cm[c][t] for c in ids] for t in TASKS}

    res = {"n": len(ids), "n_scored": {}, "months": dict(sorted(collections.Counter(month_of).items())), "arms": {name: {} for name in arms}, "pairs": {}}
    names = list(arms)
    for t in TASKS:
        el = eligible(gold, t)
        res["n_scored"][t] = len(el)
        rng = random.Random(SEED)
        months, by_m, boot_idx = month_boot(el, month_of, rng, B)
        for name in names:
            v = correct[name][t]
            entry = {
                "accuracy": sum(v[k] for k in el) / len(el),
                "by_month": {m: sum(v[k] for k in by_m[m]) / len(by_m[m]) for m in months},
                "missing_or_invalid": sum(1 for k in el if preds[name].get(ids[k], {}).get(t) is None),
            }
            if t in SINGLE:
                g = [gold[k]["gold"][t][0] for k in el]
                p = [preds[name].get(ids[k], {}).get(t) for k in el]
                entry["macro_f1"], entry["macro_f1_classes"] = macro_f1(g, p, MIN_CLASS_ROWS)
            res["arms"][name][t] = entry
        for i, x in enumerate(names):
            for y in names[i + 1:]:
                d = {k: correct[x][t][k] - correct[y][t][k] for k in el}
                diff = sum(d.values()) / len(el)
                boots = sorted(sum(d[k] for k in s) / len(s) for s in boot_idx)
                b10 = sum(1 for v in d.values() if v == 1)
                b01 = sum(1 for v in d.values() if v == -1)
                res["pairs"].setdefault(f"{x} - {y}", {})[t] = {
                    "diff_acc": diff,
                    "ci95": [boots[int(0.025 * B)], boots[int(0.975 * B) - 1]],
                    "one_sided_lb95": boots[int(0.05 * B)],
                    "mcnemar_p": binom_two_sided(b10, b10 + b01),
                    "discordant": [b10, b01],
                    "gap_by_month": {m: sum(d[k] for k in by_m[m]) / len(by_m[m]) for m in months},
                }
    json.dump(res, open(out_p, "w"), indent=1)
    print("n_scored", res["n_scored"])
    for name in names:
        print(name, {t: round(res["arms"][name][t]["accuracy"], 4) for t in TASKS})
    for k, v in res["pairs"].items():
        print(k, {t: (round(v[t]["diff_acc"], 4), [round(z, 4) for z in v[t]["ci95"]]) for t in TASKS})


if __name__ == "__main__":
    main()
