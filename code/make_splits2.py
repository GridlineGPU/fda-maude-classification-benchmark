"""Build case study 2 splits (FDA MAUDE device-complaint coding) from the raw openFDA pull.

  python3 -I make_splits2.py <raw_dir> <out_data_dir> <out_meta_dir>

Design (pre-registration section 3):
  TEST-FRESH  2026-07, 2026-08, 2026-09: 600 rows per month (1,800)
  PROBE-OLD   2025-Q1..2026-Q1: 150 rows per quarter (750), held out of TRAIN
  DEV         2026-06: 200 rows (format check only)
  TRAIN       2025-01..2026-05 minus PROBE-OLD rows: 10,000 rows (TRAIN-10K)
Every split caps any single FDA product code at 5% of the split (per month for TEST-FRESH,
per quarter for PROBE-OLD). Text = "Description of Event or Problem", whitespace-collapsed,
cut to 4,000 chars; rows under 40 chars dropped. Exact duplicates (normalised text hash) are
removed; eval splits take priority and TRAIN drops any text whose hash is in an eval split.
Label lists come from TRAIN only: top 60 device problems, top 40 patient problems, every
TRAIN specialty; anything else maps to an "Other ..." label. openFDA gives no specialty for
some product codes ("Unknown"); such rows get an empty specialty gold list and are left out of
the specialty task only (the SFT target for them is "Unknown").
"""
import collections
import hashlib
import json
import pathlib
import random
import re
import sys

SEED = 20261213
MAX_CHARS = 4000
MIN_CHARS = 40
CAP = 0.05
FRESH = {"2026-07": 600, "2026-08": 600, "2026-09": 600}
DEV = {"2026-06": 200}
PROBE_Q = {"2025-Q1": 150, "2025-Q2": 150, "2025-Q3": 150, "2025-Q4": 150, "2026-Q1": 150}
TRAIN_MONTHS = [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 6)]
TRAIN_N = 10000
K_DEV_PROB = 60
K_PAT_PROB = 40
EVENT_TYPES = ["Death", "Injury", "Malfunction", "Other"]
OTHER_DEV = "Other device problem"
OTHER_PAT = "Other patient problem"
UNKNOWN_SPEC = "Unknown"


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def h(t):
    return hashlib.sha256(norm(t).lower().encode()).hexdigest()


def quarter(m):
    y, mm = m.split("-")
    return f"{y}-Q{(int(mm) - 1) // 3 + 1}"


def load(raw_dir):
    rows = []
    for p in sorted(pathlib.Path(raw_dir).glob("raw_*.jsonl")):
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            t = norm(r.get("text"))
            if len(t) < MIN_CHARS:
                continue
            d = r.get("date_received") or ""
            if len(d) != 8:
                continue
            et = r.get("event_type") if r.get("event_type") in ("Death", "Injury", "Malfunction") else "Other"
            rows.append({
                "id": str(r["mdr_report_key"]),
                "date_received": f"{d[:4]}-{d[4:6]}-{d[6:]}",
                "month": f"{d[:4]}-{d[4:6]}",
                "text": t[:MAX_CHARS],
                "cut": len(t) > MAX_CHARS,
                "hash": h(t),
                "event_type": et,
                "product_problems": r.get("product_problems") or [],
                "patient_problems": r.get("patient_problems") or [],
                "specialty": r.get("specialty") or UNKNOWN_SPEC,
                "product_code": r.get("product_code") or "?",
            })
    return rows


def take(pool, n, used_hash, rng):
    pool = pool[:]
    rng.shuffle(pool)
    cap = max(1, int(CAP * n))
    per = collections.Counter()
    out = []
    for r in pool:
        if len(out) >= n:
            break
        if r["hash"] in used_hash or per[r["product_code"]] >= cap:
            continue
        per[r["product_code"]] += 1
        used_hash.add(r["hash"])
        out.append(r)
    return out


def main():
    raw_dir, data_out, meta_out = sys.argv[1:4]
    data_out, meta_out = pathlib.Path(data_out), pathlib.Path(meta_out)
    data_out.mkdir(parents=True, exist_ok=True)
    meta_out.mkdir(parents=True, exist_ok=True)
    rows = load(raw_dir)
    seen_id = set()
    uniq = []
    for r in rows:
        if r["id"] not in seen_id:
            seen_id.add(r["id"])
            uniq.append(r)
    by_month = collections.defaultdict(list)
    for r in uniq:
        by_month[r["month"]].append(r)
    rng = random.Random(SEED)
    used = set()
    splits = {"test_fresh": [], "probe_old": [], "dev": [], "train": []}
    short = {}
    for m, n in FRESH.items():
        got = take(by_month[m], n, used, rng)
        short[m] = n - len(got)
        splits["test_fresh"] += got
    for m, n in DEV.items():
        got = take(by_month[m], n, used, rng)
        short[m] = n - len(got)
        splits["dev"] += got
    by_q = collections.defaultdict(list)
    for m in TRAIN_MONTHS:
        by_q[quarter(m)] += by_month[m]
    for q, n in PROBE_Q.items():
        got = take(by_q[q], n, used, rng)
        short[q] = n - len(got)
        splits["probe_old"] += got
    probe_ids = {r["id"] for r in splits["probe_old"]}
    train_pool = [r for m in TRAIN_MONTHS for r in by_month[m] if r["id"] not in probe_ids]
    splits["train"] = take(train_pool, TRAIN_N, used, rng)
    short["train"] = TRAIN_N - len(splits["train"])

    dev_c = collections.Counter(p for r in splits["train"] for p in r["product_problems"])
    pat_c = collections.Counter(p for r in splits["train"] for p in r["patient_problems"])
    spec = sorted({r["specialty"] for r in splits["train"]} | {UNKNOWN_SPEC})
    dev_labels = [p for p, _ in dev_c.most_common(K_DEV_PROB)] + [OTHER_DEV]
    pat_labels = [p for p, _ in pat_c.most_common(K_PAT_PROB)] + [OTHER_PAT]
    labels = {"event_type": EVENT_TYPES, "device_problem": dev_labels, "patient_problem": pat_labels, "specialty": spec}

    def gold(r):
        dp = [p if p in dev_labels else OTHER_DEV for p in r["product_problems"]] or [OTHER_DEV]
        pp = [p if p in pat_labels else OTHER_PAT for p in r["patient_problems"]] or [OTHER_PAT]
        sp = r["specialty"] if r["specialty"] in spec else UNKNOWN_SPEC
        return {"event_type": [r["event_type"]], "device_problem": list(dict.fromkeys(dp)), "patient_problem": list(dict.fromkeys(pp)), "specialty": [] if sp == UNKNOWN_SPEC else [sp]}

    manifest = {"seed": SEED, "cap": CAP, "max_chars": MAX_CHARS, "shortfall": short, "splits": {}}
    for s, rs in splits.items():
        rs.sort(key=lambda r: (r["date_received"], r["id"]))
        with open(data_out / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps({"complaint_id": r["id"], "date_received": r["date_received"], "narrative": r["text"], "product_code": r["product_code"], "gold": gold(r)}, ensure_ascii=False) + "\n")
        ids = sorted(r["id"] for r in rs)
        (meta_out / f"{s}.ids").write_text("\n".join(ids) + "\n")
        manifest["splits"][s] = {
            "n": len(rs),
            "ids_sha256": hashlib.sha256(("\n".join(ids) + "\n").encode()).hexdigest(),
            "months": dict(sorted(collections.Counter(r["month"] for r in rs).items())),
            "cut_rows": sum(r["cut"] for r in rs),
            "top_product_codes": collections.Counter(r["product_code"] for r in rs).most_common(5),
            "event_type": dict(collections.Counter(r["event_type"] for r in rs)),
            "dev_other_share": sum(gold(r)["device_problem"] == [OTHER_DEV] for r in rs) / max(1, len(rs)),
            "pat_other_share": sum(gold(r)["patient_problem"] == [OTHER_PAT] for r in rs) / max(1, len(rs)),
        }
    manifest["raw_rows"] = len(rows)
    manifest["raw_unique_ids"] = len(uniq)
    manifest["raw_by_month"] = {m: len(v) for m, v in sorted(by_month.items())}
    (meta_out / "labels.json").write_text(json.dumps(labels, indent=1, ensure_ascii=False) + "\n")
    (meta_out / "splits_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: {kk: v[kk] for kk in ("n", "dev_other_share", "pat_other_share", "event_type")} for k, v in manifest["splits"].items()}, indent=1))
    print("shortfall", short)
    print("labels", {k: len(v) for k, v in labels.items()})


if __name__ == "__main__":
    main()
