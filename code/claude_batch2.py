"""Anthropic Message Batches runner for case study 2 (FDA MAUDE) (stdlib only, key never printed).

  python3 -I claude_batch.py build  <name> <split> <model> <effort> <max_tokens> [limit]
  python3 -I claude_batch.py submit <name>
  python3 -I claude_batch.py status <name>
  python3 -I claude_batch.py fetch  <name>

<name> state lives in runs/claude-<name>.json; requests and raw results in
data/claude/<name>.*; predictions in preds/<name>.jsonl.
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ENV = pathlib.Path(".env")
ROOT = pathlib.Path(".")
UPLOAD = pathlib.Path("data/cs2/upload")
RAW = pathlib.Path("data/cs2/claude")
RUNS = ROOT / "runs"
PREDS = ROOT / "preds"
PRICE = {"claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0), "claude-haiku-5-5": (0.10, 0.50)}


def key():
    for line in ENV.read_text().splitlines():
        if line.startswith("ANTHROPIC_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("no key line")


def call(method, path, body=None, raw=False):
    req = urllib.request.Request(
        "https://api.anthropic.com" + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"x-api-key": key(), "anthropic-version": "2023-06-01", "content-type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
            return r.status, (data if raw else json.loads(data))
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        try:
            err = json.loads(txt).get("error", {})
        except Exception:
            err = {"raw": txt[:300]}
        return e.code, {"error": {"type": err.get("type"), "message": str(err.get("message"))[:500]}}


def state_path(name):
    return RUNS / f"claude-{name}.json"


def load_state(name):
    return json.loads(state_path(name).read_text())


def save_state(name, st):
    state_path(name).write_text(json.dumps(st, indent=1))


def build(name, split, model, effort, max_tokens, limit=None):
    system = (ROOT / "prompt" / "prompt_system.txt").read_text()
    schema = json.loads((ROOT / "prompt" / "output_schema.json").read_text())
    rows = [json.loads(l) for l in (UPLOAD / f"claude_{split}.jsonl").open(encoding="utf-8")]
    if limit and str(limit).startswith("ids="):
        keep = set(pathlib.Path(limit[4:]).read_text().split())
        rows = [r for r in rows if r["custom_id"] in keep]
    elif limit and str(limit).startswith("slice="):
        a, b = limit[6:].split(":")
        rows = rows[int(a): int(b)]
    elif limit:
        rows = rows[: int(limit)]
    RAW.mkdir(exist_ok=True)
    reqs = []
    for r in rows:
        reqs.append({
            "custom_id": r["custom_id"],
            "params": {
                "model": model,
                "max_tokens": int(max_tokens),
                "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
                "messages": [{"role": "user", "content": r["narrative"]}],
            },
        })
    p = RAW / f"{name}.requests.json"
    p.write_text(json.dumps(reqs))
    save_state(name, {"name": name, "split": split, "model": model, "effort": effort, "max_tokens": int(max_tokens),
                      "n": len(reqs), "requests": str(p), "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    print(f"built {name}: {len(reqs)} requests, {p.stat().st_size} bytes")


def submit(name):
    st = load_state(name)
    if st.get("batch_id"):
        sys.exit(f"already submitted: {st['batch_id']}")
    reqs = json.loads(pathlib.Path(st["requests"]).read_text())
    s, b = call("POST", "/v1/messages/batches", {"requests": reqs})
    if s != 200:
        print(json.dumps(b))
        sys.exit(f"submit failed http {s}")
    st["batch_id"] = b["id"]
    st["submitted_at"] = b.get("created_at")
    st["submit_epoch"] = time.time()
    save_state(name, st)
    print(f"submitted {name}: {b['id']} status {b.get('processing_status')}")


def status(name):
    st = load_state(name)
    s, b = call("GET", f"/v1/messages/batches/{st['batch_id']}")
    if s != 200:
        print(json.dumps(b))
        sys.exit(f"status failed http {s}")
    st["processing_status"] = b.get("processing_status")
    st["request_counts"] = b.get("request_counts")
    st["ended_at"] = b.get("ended_at")
    st["results_url"] = b.get("results_url")
    save_state(name, st)
    print(json.dumps({"name": name, "status": b.get("processing_status"), "counts": b.get("request_counts"), "ended_at": b.get("ended_at")}))
    return b.get("processing_status")


def fetch(name):
    st = load_state(name)
    if status(name) != "ended":
        sys.exit("not ended")
    s, data = call("GET", f"/v1/messages/batches/{st['batch_id']}/results", raw=True)
    if s != 200:
        sys.exit(f"results failed http {s}")
    rawp = RAW / f"{name}.results.jsonl"
    rawp.write_bytes(data)
    PREDS.mkdir(exist_ok=True)
    tot = {"input": 0, "cache_read": 0, "cache_write": 0, "output": 0}
    ok = bad = 0
    stops = {}
    with (PREDS / f"{name}.jsonl").open("w", encoding="utf-8") as w:
        for line in data.decode().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            res = r.get("result", {})
            pred = {"complaint_id": r["custom_id"], "event_type": None, "device_problem": None, "patient_problem": None, "specialty": None}
            if res.get("type") == "succeeded":
                m = res["message"]
                u = m.get("usage", {})
                tot["input"] += u.get("input_tokens", 0)
                tot["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
                tot["cache_write"] += u.get("cache_creation_input_tokens", 0) or 0
                tot["output"] += u.get("output_tokens", 0)
                stops[m.get("stop_reason")] = stops.get(m.get("stop_reason"), 0) + 1
                text = "".join(c.get("text", "") for c in m.get("content", []) if c.get("type") == "text")
                try:
                    j = json.loads(text)
                    pred.update({k: j.get(k) for k in ("event_type", "device_problem", "patient_problem", "specialty")})
                    ok += 1
                except Exception:
                    bad += 1
            else:
                bad += 1
                stops[res.get("type")] = stops.get(res.get("type"), 0) + 1
            w.write(json.dumps(pred, ensure_ascii=False) + "\n")
    pin, pout = PRICE[st["model"]]
    std = (tot["input"] * pin + tot["cache_read"] * pin * 0.05 + tot["cache_write"] * pin * 1.25 + tot["output"] * pout) / 1e6
    n = max(ok + bad, 1)
    st.update({"parsed_ok": ok, "failed": bad, "stop_reasons": stops, "tokens": tot,
               "cost_standard_usd": round(std, 4), "cost_batch_usd": round(std / 2, 4),
               "per_row": {k: round(v / n, 1) for k, v in tot.items()},
               "wall_seconds": None})
    save_state(name, st)
    print(json.dumps({k: st[k] for k in ("parsed_ok", "failed", "stop_reasons", "tokens", "per_row", "cost_batch_usd")}, indent=1))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    {"build": build, "submit": submit, "status": status, "fetch": fetch}[cmd](*args)
