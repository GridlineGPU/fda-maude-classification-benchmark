"""Case study 2 v2, drift (pre-registration v2 section 6): v1 on TEST-FRESH-v1 (2026-07..09) vs TEST-v2 (2026-10..11).

  python3 -I drift_v2.py <out.json>

Per task: accuracy in each window, difference (new - old), unpaired bootstrap 95% CI
(each window resampled within month, B = 10,000, seed 7). Uses score2's correctness rule.
Descriptive only.
"""
import importlib.util
import json
import pathlib
import random
import sys

CS2 = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("score2", CS2 / "code" / "score2.py")
s2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s2)
HOME = pathlib.Path("data")
OLD = (HOME / "cs2" / "splits" / "test_fresh.jsonl", CS2 / "preds" / "ours-tf.jsonl")
NEW = (HOME / "cs2-v2" / "splits" / "test_v2.jsonl", CS2 / "v2" / "preds" / "v1_testv2.jsonl")


def vectors(gold_p, pred_p, labels):
    gold = s2.load_jsonl(gold_p)
    pr = {r["complaint_id"]: r for r in s2.load_jsonl(pred_p)}
    out = {}
    for t in s2.TASKS:
        rows = []
        for g in gold:
            c = s2.is_correct(g, s2.pred_keys(pr.get(g["complaint_id"], {}), labels), t)
            if c is not None:
                rows.append((g["date_received"][:7], c))
        out[t] = rows
    return out


def boot_mean(rows, rng):
    by = {}
    for m, c in rows:
        by.setdefault(m, []).append(c)
    tot = n = 0
    for v in by.values():
        tot += sum(v[rng.randrange(len(v))] for _ in v)
        n += len(v)
    return tot / n


def main(out):
    labels = json.loads((CS2 / "meta" / "labels.json").read_text())
    old, new = vectors(*OLD, labels), vectors(*NEW, labels)
    rng = random.Random(s2.SEED)
    res = {}
    for t in s2.TASKS:
        a = sum(c for _, c in old[t]) / len(old[t])
        b = sum(c for _, c in new[t]) / len(new[t])
        ds = sorted(boot_mean(new[t], rng) - boot_mean(old[t], rng) for _ in range(s2.B))
        res[t] = {"old_acc": a, "new_acc": b, "n_old": len(old[t]), "n_new": len(new[t]), "diff": b - a,
                  "ci95": [ds[int(0.025 * s2.B)], ds[int(0.975 * s2.B) - 1]]}
        print(t, round(100 * a, 1), "->", round(100 * b, 1), "diff", round(100 * (b - a), 1),
              "CI", [round(100 * x, 1) for x in res[t]["ci95"]], flush=True)
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
