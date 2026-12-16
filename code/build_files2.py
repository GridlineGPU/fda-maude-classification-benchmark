"""Build the upload files for every case study 2 arm from the frozen splits.

Usage: python3 -I build_files2.py <splits_dir> <prompt_dir> <out_dir>

Writes:
  train_chat.jsonl            fine-tuning file: user = narrative, assistant = label JSON
                              (first listed code of each field, as mapped onto the label list)
  base_qwen3.5-4b_<split>.jsonl  Gridline batch, zero-shot base, shared prompt + json_schema
  ft_<split>.template.jsonl   Gridline batch for the tuned student; model is __FT_MODEL__
  claude_<split>.jsonl        rows for the Anthropic batch builder (custom_id, narrative)
"""
import json
import pathlib
import sys

TASKS = ["event_type", "device_problem", "patient_problem", "specialty"]
BASES = ["qwen3.5-4b"]
EVAL_SPLITS = ["dev", "test_fresh", "probe_old"]
BASE_MAX_TOKENS = 1024
FT_MAX_TOKENS = 128


def rows(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def pick(vals):
    if not vals:
        return "Unknown"
    named = [v for v in vals if not v.startswith("Other ")]
    return named[0] if named else vals[0]


def answer(r):
    return json.dumps({t: pick(r["gold"][t]) for t in TASKS}, ensure_ascii=False)


def main():
    sp, pp, out = (pathlib.Path(a) for a in sys.argv[1:4])
    out.mkdir(parents=True, exist_ok=True)
    system = (pp / "prompt_system.txt").read_text(encoding="utf-8")
    schema = json.loads((pp / "output_schema.json").read_text(encoding="utf-8"))
    rf = {"type": "json_schema", "json_schema": {"name": "device_report_coding", "strict": True, "schema": schema}}
    with open(out / "train_chat.jsonl", "w", encoding="utf-8") as w:
        for r in rows(sp / "train.jsonl"):
            msg = [{"role": "user", "content": r["narrative"]}, {"role": "assistant", "content": answer(r)}]
            w.write(json.dumps({"messages": msg}, ensure_ascii=False) + "\n")
    for s in EVAL_SPLITS:
        data = rows(sp / f"{s}.jsonl")
        for m in BASES:
            with open(out / f"base_{m}_{s}.jsonl", "w", encoding="utf-8") as w:
                for r in data:
                    body = {"model": m, "messages": [{"role": "system", "content": system}, {"role": "user", "content": r["narrative"]}],
                            "response_format": rf, "max_tokens": BASE_MAX_TOKENS}
                    w.write(json.dumps({"custom_id": str(r["complaint_id"]), "method": "POST", "url": "/v1/chat/completions", "body": body}, ensure_ascii=False) + "\n")
        with open(out / f"ft_{s}.template.jsonl", "w", encoding="utf-8") as w:
            for r in data:
                body = {"model": "__FT_MODEL__", "messages": [{"role": "user", "content": r["narrative"]}], "max_tokens": FT_MAX_TOKENS}
                w.write(json.dumps({"custom_id": str(r["complaint_id"]), "method": "POST", "url": "/v1/chat/completions", "body": body}, ensure_ascii=False) + "\n")
        with open(out / f"claude_{s}.jsonl", "w", encoding="utf-8") as w:
            for r in data:
                w.write(json.dumps({"custom_id": str(r["complaint_id"]), "narrative": r["narrative"]}, ensure_ascii=False) + "\n")
    for p in sorted(out.glob("*.jsonl")):
        print(p.name, sum(1 for _ in open(p, encoding="utf-8")), p.stat().st_size)


if __name__ == "__main__":
    main()
