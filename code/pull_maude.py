"""Pull a seeded sample of FDA MAUDE device adverse-event reports from openFDA ($0, public API, CC0).

  python3 -I pull_maude.py <out_dir> <YYYY-MM> <pages> [<YYYY-MM> <pages> ...]

For each month: one count request gives reports per day (initial submissions with an event
narrative); then <pages> pages of 100 records are drawn at seeded random (day, skip) positions.
Keeps only the fields the study needs; manufacturer contact names/addresses are never stored.
Writes <out_dir>/raw_<YYYY-MM>.jsonl and appends every request URL to <out_dir>/queries.log.
"""
import json
import pathlib
import random
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.fda.gov/device/event.json"
SEED = 20261213
PAGE = 50
MAX_SKIP = 25000
BASE_FILTER = 'mdr_text.text_type_code:"Description of Event or Problem" AND type_of_report.exact:"Initial submission"'
UA = "gridline-case-study/1.0"


def get(params, log):
    url = API + "?" + urllib.parse.urlencode(params, safe=":[]\"+")
    log.write(url + "\n")
    log.flush()
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"results": []}
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("request failed: " + url)


def keep(r):
    texts = [t for t in r.get("mdr_text", []) if t.get("text_type_code") == "Description of Event or Problem"]
    if not texts:
        return None
    dev = (r.get("device") or [{}])[0]
    ofda = dev.get("openfda") or {}
    pprob = []
    for p in r.get("patient") or []:
        for x in p.get("patient_problems") or []:
            if x not in pprob:
                pprob.append(x)
    return {
        "mdr_report_key": r.get("mdr_report_key"),
        "report_number": r.get("report_number"),
        "date_received": r.get("date_received"),
        "event_type": r.get("event_type"),
        "product_problems": r.get("product_problems") or [],
        "patient_problems": pprob,
        "product_code": dev.get("device_report_product_code"),
        "specialty": ofda.get("medical_specialty_description"),
        "device_class": ofda.get("device_class"),
        "manufacturer": r.get("manufacturer_name") or dev.get("manufacturer_d_name"),
        "source_type": r.get("source_type"),
        "text": "\n".join(t.get("text", "") for t in texts),
    }


def month_days(ym, log):
    y, m = ym.split("-")
    nxt = f"{int(y) + (m == '12')}{(int(m) % 12) + 1:02d}"
    q = f"date_received:[{y}{m}01 TO {nxt}01] AND {BASE_FILTER}"
    d = get({"search": q, "count": "date_received"}, log)
    return {x["time"]: x["count"] for x in d.get("results", []) if x["time"].startswith(y + m)}


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    args = sys.argv[2:]
    plan = [(args[i], int(args[i + 1])) for i in range(0, len(args), 2)]
    log = open(out / "queries.log", "a")
    for ym, pages in plan:
        rng = random.Random(f"{SEED}-{ym}")
        days = month_days(ym, log)
        tot = sum(days.values())
        if not tot:
            print(ym, "no data")
            continue
        keys = sorted(days)
        weights = [days[k] for k in keys]
        seen = set()
        rows = []
        for _ in range(pages):
            day = rng.choices(keys, weights)[0]
            n = days[day]
            skip = rng.randrange(0, max(1, min(n, MAX_SKIP) - PAGE + 1))
            q = f"date_received:[{day} TO {day}] AND {BASE_FILTER}"
            d = get({"search": q, "limit": PAGE, "skip": skip}, log)
            for r in d.get("results", []):
                k = keep(r)
                if k and k["mdr_report_key"] not in seen:
                    seen.add(k["mdr_report_key"])
                    rows.append(k)
            time.sleep(0.4)
        with open(out / f"raw_{ym}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(ym, "month_total", tot, "pages", pages, "rows", len(rows), flush=True)


if __name__ == "__main__":
    main()
