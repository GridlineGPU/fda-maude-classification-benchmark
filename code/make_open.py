"""CS2 amendment A5: zero-shot open-model request files, the base-model arm's exact request with the model swapped.

  python3 -I make_open.py <model> <test_fresh|test_v2> [noschema]

TEST-FRESH rows come from the frozen base-arm file (base_qwen3.5-4b_test_fresh.jsonl). TEST-v2 rows reuse that
file's system prompt, response_format and max_tokens, with TEST-v2 narratives in the same order as claude_test_v2.
"temperature": 0 is set by the batch helper. Prints the output path and its sha256.
"""
import hashlib
import json
import pathlib
import sys

UP = pathlib.Path("data/cs2/upload")
OUT = pathlib.Path("data/cs2/open")


def main(model, split, mode=""):
    OUT.mkdir(exist_ok=True)
    base = [json.loads(x) for x in (UP / "base_qwen3.5-4b_test_fresh.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    if split == "test_fresh":
        rows = base
    else:
        t = base[0]
        rows = []
        for x in (UP / "claude_test_v2.jsonl").read_text(encoding="utf-8").splitlines():
            if not x.strip():
                continue
            c = json.loads(x)
            r = json.loads(json.dumps(t))
            r["custom_id"] = c["custom_id"]
            r["body"]["messages"] = [t["body"]["messages"][0], {"role": "user", "content": c["narrative"]}]
            rows.append(r)
    for r in rows:
        r["body"]["model"] = model
        if mode == "noschema":
            r["body"].pop("response_format", None)
    p = OUT / (f"{model}_{split}_noschema.jsonl" if mode == "noschema" else f"{model}_{split}.jsonl")
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(p, len(rows), hashlib.sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    main(*sys.argv[1:])
