"""Case study 2 v3 re-gate decision (pre-registration cs2 v3, section 4). $0.

  python3 -I v3_score.py <v1_preds.jsonl> <v2_preds.jsonl>

Runs the frozen score2.py twice on GATE-v3: v2 first (v2 - v1) and v1 first (v1 - v2).
UB95(v2 - v1) = -LB95(v1 - v2). Promote v2 iff mean(v2) >= mean(v1) over the four tasks AND every task's
UB95 >= 0; a task scored on fewer than 200 rows is flagged for a hand decision. Also the old higher-mean rule.
Writes v3/results/gate-v3-{v2first,v1first,decision}.json.
"""
import json
import pathlib
import subprocess
import sys

CS2 = pathlib.Path(__file__).resolve().parent.parent
GOLD = pathlib.Path("data") / "cs2-v2" / "splits" / "gate_v3.jsonl"
TASKS = ["event_type", "device_problem", "patient_problem", "specialty"]


def run(order, preds, out):
    args = [sys.executable, "-I", str(CS2 / "code" / "score2.py"), str(GOLD), str(CS2 / "meta" / "labels.json"), str(out)]
    args += [f"{a}={preds[a]}" for a in order]
    subprocess.run(args, check=True, capture_output=True, text=True)
    return json.loads(out.read_text())


def main(v1p, v2p):
    res = CS2 / "v3" / "results"
    res.mkdir(parents=True, exist_ok=True)
    preds = {"v1": v1p, "v2": v2p}
    a = run(["v2", "v1"], preds, res / "gate-v3-v2first.json")
    b = run(["v1", "v2"], preds, res / "gate-v3-v1first.json")
    acc = {arm: {t: a["arms"][arm][t]["accuracy"] for t in TASKS} for arm in preds}
    mean = {arm: sum(acc[arm].values()) / 4 for arm in preds}
    n_scored = a.get("n_scored", {})
    tasks = {}
    for t in TASKS:
        p, q = a["pairs"]["v2 - v1"][t], b["pairs"]["v1 - v2"][t]
        n_t = n_scored.get(t, a["n"]) if isinstance(n_scored, dict) else a["n"]
        tasks[t] = {"v1": acc["v1"][t], "v2": acc["v2"][t], "n": n_t, "v2_minus_v1": p["diff_acc"], "ci95": p["ci95"],
                    "lb95": p["one_sided_lb95"], "ub95": -q["one_sided_lb95"], "below_floor": n_t < 200}
    cond_a = mean["v2"] >= mean["v1"]
    cond_b = all(tasks[t]["ub95"] >= 0 for t in TASKS)
    dec = {"n": a["n"], "n_scored": n_scored, "mean": mean, "tasks": tasks, "a_mean_ge_live": cond_a,
           "b_no_task_confidently_worse": cond_b, "any_task_below_floor": any(tasks[t]["below_floor"] for t in TASKS),
           "rule_promote_v2": bool(cond_a and cond_b), "old_rule_promote_v2": mean["v2"] > mean["v1"]}
    (res / "gate-v3-decision.json").write_text(json.dumps(dec, indent=1))
    print(json.dumps(dec, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
