"""Case study 2 v2 splits and upload files (pre-registration v2, section 3). $0.

  python3 -I make_splits_v2.py

Reuses v1's own code (make_splits2.load/take/h and its constants; build_files2.answer) and v1's label
lists (meta/labels.json) unchanged. Seed 20261219.
  TEST-v2: 600 rows from 2026-10 and 600 from 2026-11 (raw pull in data/cs2-v2).
  DEV-v2:  300 rows from 2026-10, disjoint from TEST-v2.
  RECENT-5K: 5,000 rows from the v1 raw months 2026-06..09 whose ids are in no v1 split.
Every v1 split's text hashes are reserved first, then the eval rows, then RECENT-5K, so no text repeats
across any v1 or v2 split. The per-product-code cap (5% of each split) and length filters are v1's.
Writes data/cs2-v2/{splits,upload}/ and cs2/v2/meta/ (ids, manifest).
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


def mod(name):
    spec = importlib.util.spec_from_file_location(name, CODE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ms = mod("make_splits2")
bf = mod("build_files2")
SEED = 20261219
TEST = {"2026-10": 600, "2026-11": 600}
DEV = {"2026-10": 300}
RECENT_MONTHS = ["2026-06", "2026-07", "2026-08", "2026-09"]
RECENT_N = 5000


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
    v1_ids = set()
    for s in ("train", "test_fresh", "probe_old", "dev"):
        v1_ids |= set((CS2 / "meta" / f"{s}.ids").read_text().split())
    used = {r["hash"] for r in old if r["id"] in v1_ids}
    rng = random.Random(SEED)
    by_month = collections.defaultdict(list)
    for r in new:
        by_month[r["month"]].append(r)
    splits = {"test_v2": [], "dev_v2": [], "train_recent": []}
    short = {}
    for m, n in TEST.items():
        got = ms.take(by_month[m], n, used, rng)
        short[f"test {m}"] = n - len(got)
        splits["test_v2"] += got
    test_ids = {r["id"] for r in splits["test_v2"]}
    for m, n in DEV.items():
        got = ms.take([r for r in by_month[m] if r["id"] not in test_ids], n, used, rng)
        short[f"dev {m}"] = n - len(got)
        splits["dev_v2"] += got
    pool = [r for r in old if r["month"] in RECENT_MONTHS and r["id"] not in v1_ids]
    splits["train_recent"] = ms.take(pool, RECENT_N, used, rng)
    short["train_recent"] = RECENT_N - len(splits["train_recent"])

    sp_dir, up, meta = DATA2 / "splits", DATA2 / "upload", CS2 / "v2" / "meta"
    for d in (sp_dir, up, meta):
        d.mkdir(parents=True, exist_ok=True)
    manifest = {"seed": SEED, "cap": ms.CAP, "labels_sha256": hashlib.sha256((CS2 / "meta" / "labels.json").read_bytes()).hexdigest(),
                "shortfall": short, "pool_recent": len(pool), "raw_new_unique": len(new), "splits": {}}
    for s, rs in splits.items():
        rs.sort(key=lambda r: (r["date_received"], r["id"]))
        recs = [{"complaint_id": r["id"], "date_received": r["date_received"], "narrative": r["text"],
                 "product_code": r["product_code"], "gold": gold(r)} for r in rs]
        with open(sp_dir / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for x in recs:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        ids = sorted(r["id"] for r in rs)
        (meta / f"{s}.ids").write_text("\n".join(ids) + "\n")
        manifest["splits"][s] = {
            "n": len(rs), "ids_sha256": hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest(),
            "months": dict(sorted(collections.Counter(r["month"] for r in rs).items())),
            "top_product_codes": collections.Counter(r["product_code"] for r in rs).most_common(5),
            "event_type": dict(collections.Counter(r["event_type"] for r in rs)),
            "specialty_scored": sum(1 for x in recs if x["gold"]["specialty"]),
        }
        if s == "train_recent":
            continue
        with open(up / f"ft_{s}.template.jsonl", "w", encoding="utf-8") as w:
            for x in recs:
                body = {"model": "__FT_MODEL__", "messages": [{"role": "user", "content": x["narrative"]}], "max_tokens": bf.FT_MAX_TOKENS}
                w.write(json.dumps({"custom_id": x["complaint_id"], "method": "POST", "url": "/v1/chat/completions", "body": body}, ensure_ascii=False) + "\n")
        with open(up / f"claude_{s}.jsonl", "w", encoding="utf-8") as w:
            for x in recs:
                w.write(json.dumps({"custom_id": x["complaint_id"], "narrative": x["narrative"]}, ensure_ascii=False) + "\n")
    v1_chat = (DATA1 / "upload" / "train_chat.jsonl").read_text(encoding="utf-8").splitlines()
    recent_chat = []
    for line in open(sp_dir / "train_recent.jsonl", encoding="utf-8"):
        x = json.loads(line)
        msg = [{"role": "user", "content": x["narrative"]}, {"role": "assistant", "content": bf.answer(x)}]
        recent_chat.append(json.dumps({"messages": msg}, ensure_ascii=False))
    (up / "train_chat_v2.jsonl").write_text("\n".join(v1_chat + recent_chat) + "\n", encoding="utf-8")
    for p in sorted(up.glob("*.jsonl")):
        manifest.setdefault("files", {})[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (meta / "splits_manifest_v2.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: {kk: v[kk] for kk in ("n", "months", "specialty_scored")} for k, v in manifest["splits"].items()}, indent=1))
    print("shortfall", short, "pool_recent", len(pool), "train_chat_v2 rows", len(v1_chat) + len(recent_chat))


if __name__ == "__main__":
    main()
