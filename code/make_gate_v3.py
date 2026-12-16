"""Case study 2 v3 re-gate split (pre-registration cs2 v3). $0.

  python3 -I make_gate_v3.py

GATE-v3: up to 1,000 reports received 2026-10..11 (the v2 raw pull) that are in no v1 or v2 split, with
v1's length filters, exact-duplicate removal against every v1 and v2 split, and the 5% per-product-code
cap (make_splits2.take, cap = 5% of 1,000). Seed 20261214. Gold mapping is v2's (labels.json unchanged).
Writes data/cs2-v2/splits/gate_v3.jsonl, upload/ft_gate_v3.template.jsonl and
cs2/v3/meta/{gate_v3.ids, gate_v3_manifest.json}.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import random

CODE = pathlib.Path(__file__).resolve().parent
CS2 = CODE.parent
DATA1 = pathlib.Path("data") / "cs2"
DATA2 = pathlib.Path("data") / "cs2-v2"
SEED = 20261214
N = 1000


def mod(name):
    spec = importlib.util.spec_from_file_location(name, CODE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ms = mod("make_splits2")
bf = mod("build_files2")


def uniq(rows):
    seen, out = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


def main():
    labels = json.loads((CS2 / "meta" / "labels.json").read_text(encoding="utf-8"))
    dev_l, pat_l, spec_l = set(labels["device_problem"]), set(labels["patient_problem"]), set(labels["specialty"])

    def gold(r):
        dp = [p if p in dev_l else ms.OTHER_DEV for p in r["product_problems"]] or [ms.OTHER_DEV]
        pp = [p if p in pat_l else ms.OTHER_PAT for p in r["patient_problems"]] or [ms.OTHER_PAT]
        sp = r["specialty"] if r["specialty"] in spec_l else ms.UNKNOWN_SPEC
        return {"event_type": [r["event_type"]], "device_problem": list(dict.fromkeys(dp)),
                "patient_problem": list(dict.fromkeys(pp)), "specialty": [] if sp == ms.UNKNOWN_SPEC else [sp]}

    old = uniq(ms.load(DATA1))
    new = uniq(ms.load(DATA2))
    ids_used = set()
    for s in ("train", "test_fresh", "probe_old", "dev"):
        ids_used |= set((CS2 / "meta" / f"{s}.ids").read_text().split())
    for s in ("test_v2", "dev_v2", "train_recent"):
        ids_used |= set((CS2 / "v2" / "meta" / f"{s}.ids").read_text().split())
    used = {r["hash"] for r in old + new if r["id"] in ids_used}
    pool = [r for r in new if r["id"] not in ids_used]
    rows = ms.take(pool, N, used, random.Random(SEED))
    rows.sort(key=lambda r: (r["date_received"], r["id"]))
    recs = [{"complaint_id": r["id"], "date_received": r["date_received"], "narrative": r["text"],
             "product_code": r["product_code"], "gold": gold(r)} for r in rows]
    sp_dir, up, meta = DATA2 / "splits", DATA2 / "upload", CS2 / "v3" / "meta"
    meta.mkdir(parents=True, exist_ok=True)
    with open(sp_dir / "gate_v3.jsonl", "w", encoding="utf-8") as f:
        for x in recs:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(up / "ft_gate_v3.template.jsonl", "w", encoding="utf-8") as w:
        for x in recs:
            body = {"model": "__FT_MODEL__", "messages": [{"role": "user", "content": x["narrative"]}], "max_tokens": bf.FT_MAX_TOKENS}
            w.write(json.dumps({"custom_id": x["complaint_id"], "method": "POST", "url": "/v1/chat/completions", "body": body}, ensure_ascii=False) + "\n")
    ids = sorted(r["id"] for r in rows)
    (meta / "gate_v3.ids").write_text("\n".join(ids) + "\n")
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (sp_dir / "gate_v3.jsonl", up / "ft_gate_v3.template.jsonl")}
    man = {"seed": SEED, "cap": ms.CAP, "n_target": N, "n": len(rows), "pool_not_in_any_split": len(pool),
           "ids_sha256": hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest(),
           "months": dict(sorted(collections.Counter(r["month"] for r in rows).items())),
           "specialty_scored": sum(1 for x in recs if x["gold"]["specialty"]),
           "event_type": dict(collections.Counter(r["event_type"] for r in rows)),
           "top_product_codes": collections.Counter(r["product_code"] for r in rows).most_common(5),
           "files": files}
    (meta / "gate_v3_manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
