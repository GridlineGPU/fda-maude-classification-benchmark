import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SPLITS = pathlib.Path("data/cs2/splits")
LABELS = HERE.parent / "meta" / "labels.json"
TASKS = ["event_type", "device_problem", "patient_problem", "specialty"]


def main():
    labels = json.loads(LABELS.read_text())
    tmp = pathlib.Path(tempfile.mkdtemp(dir=sys.argv[1] if len(sys.argv) > 1 else None))
    out = {}
    for split in ("test_fresh", "probe_old"):
        gold = [json.loads(l) for l in open(SPLITS / f"{split}.jsonl", encoding="utf-8")]
        with open(tmp / f"oracle_{split}.jsonl", "w") as f:
            for r in gold:
                f.write(json.dumps({"complaint_id": r["complaint_id"], **{t: (r["gold"][t][-1] if r["gold"][t] else "Unknown") for t in TASKS}}) + "\n")
        with open(tmp / f"first_{split}.jsonl", "w") as f:
            for r in gold:
                f.write(json.dumps({"complaint_id": r["complaint_id"], **{t: labels[t][0] for t in TASKS}}) + "\n")
        with open(tmp / f"half_{split}.jsonl", "w") as f:
            for k, r in enumerate(gold):
                if k % 2:
                    f.write(json.dumps({"complaint_id": r["complaint_id"], **{t: (r["gold"][t][0] if r["gold"][t] else "Unknown") for t in TASKS}}) + "\n")
                else:
                    f.write(json.dumps({"complaint_id": r["complaint_id"], "event_type": "not a label"}) + "\n")
        res = tmp / f"res_{split}.json"
        subprocess.run([sys.executable, "-I", str(HERE / "score2.py"), str(SPLITS / f"{split}.jsonl"), str(LABELS), str(res),
                        f"oracle={tmp / f'oracle_{split}.jsonl'}", f"first={tmp / f'first_{split}.jsonl'}", f"half={tmp / f'half_{split}.jsonl'}"],
                       check=True, capture_output=True)
        out[split] = json.loads(res.read_text())
    ok = True
    for split, r in out.items():
        for t in TASKS:
            if r["arms"]["oracle"][t]["accuracy"] != 1.0:
                ok = False
                print("FAIL oracle", split, t, r["arms"]["oracle"][t]["accuracy"])
            h = r["arms"]["half"][t]["accuracy"]
            if not 0.45 <= h <= 0.55:
                ok = False
                print("FAIL half", split, t, h)
        print(split, "first-label accuracy", {t: round(r["arms"]["first"][t]["accuracy"], 3) for t in TASKS})
        print(split, "oracle - first CI", {t: [round(x, 3) for x in r["pairs"]["oracle - first"][t]["ci95"]] for t in TASKS})
    g = subprocess.run([sys.executable, "-I", str(HERE / "gap_slope_test2.py"), str(LABELS), str(SPLITS / "probe_old.jsonl"), str(SPLITS / "test_fresh.jsonl"),
                        str(tmp / "gap.json"), str(tmp / "gap.md"), "first", f"{tmp / 'first_probe_old.jsonl'},{tmp / 'first_test_fresh.jsonl'}",
                        f"oracle={tmp / 'oracle_probe_old.jsonl'},{tmp / 'oracle_test_fresh.jsonl'}"], capture_output=True, text=True)
    print("gap_slope_test2 rc", g.returncode, g.stderr[-300:])
    print("\n".join(g.stdout.splitlines()[:14]))
    print("SELFTEST", "PASS" if ok and g.returncode == 0 else "FAIL")


if __name__ == "__main__":
    main()
